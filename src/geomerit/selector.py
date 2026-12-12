"""
GeoMERIT: Geophysical Method Evaluation and Ranking by Investigation Target
==========================================================================

A configurable weighted sum model that ranks near-surface geophysical methods
for a stated investigation target.

The knowledge base is held in three plain CSV files that a user can open and
edit in a spreadsheet, without changing any code:

    kb_methods.csv          capability parameters of each method
    kb_target_contrast.csv  method-by-target physical-property-contrast values
    kb_weights.csv          weights of the four criteria

A fourth file, weight_profiles.csv, holds named weight profiles that can be
selected instead of kb_weights.csv.

The files distributed with the software are documented defaults. The contrast
values are ordinal judgements on a 0-1 scale informed by standard references
(Telford et al. 1990; Reynolds 2011; Milsom and Eriksen 2011; Everett 2013;
Binley et al. 2015; Parsekian et al. 2015). They are not measured or fitted
quantities, and each value carries a stated physical basis and a plausible
range in the file. A user, a teaching group or an organization can replace any
of them, add methods or add target classes.

Criteria (for method m and target t)
    P = 100 * X(m,t) * f_depth * f_cond          physical-property contrast
    Q = 100 * f_depth * f_cond * f_noise * f_res data quality at the target
    C = max(0, 100 * (1 - cost_m / budget))      cost
    T = max(0, 100 * (1 - time_m / schedule))    time and effort
    S = w_P*P + w_Q*Q + w_C*C + w_T*T            composite score

Input scales
    target_depth         m
    conductivity         ground conductivity in mS/m
    noise_level          relative noise index, 0 (quiet) to 100 (severe). A
                         method-independent ordinal index, because noise is
                         measured in different units by different methods; each
                         method's sensitivity to it is set in kb_methods.csv.
    budget               available budget, USD per km of survey line
    time_constraint      available time, days per km of survey line
    required_resolution  resolution index, 0-1 (see below)

The resolution index of a method expresses its typical ability, in the default
configuration, to resolve the spatial dimensions of a near-surface target. It
is a relative index, not a length.

The contrast X enters the score once, through P. Q measures how well the
method can record usable data at the target depth in the stated ground and
noise conditions, whatever the contrast. Depth reach and conductivity
therefore act on both P and Q.

The cost and time values are illustrative planning estimates for comparing
methods; they are not quotations and should be replaced with local figures.

The composite score is a relative index for comparing methods within one
scenario. It has no absolute pass mark; use the rank, the gap to the top
method and the criterion breakdown.

Scoring is deterministic. No parameter is fitted to data.
"""

import csv
import os
import random
from typing import Dict, List, Optional, Tuple

DEFAULT_KB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb")
CRITERIA = ("physical_contrast", "data_quality", "cost", "effort")
COND_RESPONSES = ("diagnostic", "attenuated", "neutral")
SIGMA_MAX_MS_PER_M = 1000.0   # conductivity at which attenuation is total

# Documented mapping from qualitative descriptions to numbers.
QUALITATIVE = {
    "conductivity": {"resistive": 20, "low": 20, "moderate": 50,
                     "conductive": 100, "high": 100, "saline": 100},
    "noise_level": {"low": 20, "rural": 20, "moderate": 40, "suburban": 40,
                    "high": 60, "urban": 60, "industrial": 60},
    "budget": {"low": 3000, "moderate": 5000, "high": 10000},
    "time_constraint": {"tight": 2, "moderate": 3, "relaxed": 5},
    "required_resolution": {"moderate": 0.6, "high": 0.8},
}
ALIASES = {"noise_index": "noise_level", "conductivity_mS_per_m": "conductivity"}
DEFAULT_REQUIRED_RESOLUTION = 0.6

# Contrast below which score_breakdown flags a method as unlikely to detect
# the target. The weighted sum is compensatory, so a cheap or fast method can
# rank well on cost, time and data quality even when its contrast is low; the
# flag makes this visible. The value is a convention and can be changed.
LOW_CONTRAST = 0.30

# Lower limit of the depth factor when the target lies beyond the maximum
# depth of a method. A soft penalty (0.2) keeps a ranking defined when depth
# limits are uncertain and configuration-dependent; set depth_floor=0 to give
# methods that cannot reach the target no credit for contrast or data quality.
DEPTH_FLOOR = 0.20

# Method parameters that can be overridden for one run.
OVERRIDE_KEYS = ("depth_min_m", "depth_max_m", "resolution_index", "cost_per_km_usd",
                 "time_per_km_days", "noise_sensitivity", "cond_sensitivity", "cond_response")

# Default perturbation bands for rank_frequency. Each entry is one of
#   ("scale", lo, hi)              value multiplied by U(lo, hi)
#   ("shift", lo, hi, min, max)    value plus U(lo, hi), clipped to [min, max]
#   ("band", {level: (lo, hi)})    value replaced by U(lo, hi) for a qualitative
#                                  level; other values scaled by U(0.6, 1.4)
# The bands are a stated convention, not measured uncertainties; pass
# bands={...} to rank_frequency to use different ones.
PERTURBATION = {
    "target_depth": ("scale", 0.6, 1.4),
    "conductivity": ("band", {20: (5, 35), 30: (15, 45), 50: (30, 80), 100: (70, 160)}),
    "noise_level": ("shift", -15, 15, 0.0, 95.0),
    "budget": ("scale", 0.7, 1.6),
    "time_constraint": ("scale", 0.7, 1.6),
    "required_resolution": ("shift", -0.1, 0.1, 0.05, 1.0),
}


class KnowledgeBaseError(ValueError):
    """Raised when a knowledge-base file is missing or inconsistent."""


def _read_csv(path: str) -> List[Dict[str, str]]:
    if not os.path.exists(path):
        raise KnowledgeBaseError(f"Knowledge-base file not found: {path}")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class GeophysicalMethodSelector:
    """Rank geophysical methods for a target using an editable knowledge base.

    Parameters
    ----------
    kb_dir  : folder holding kb_methods.csv, kb_target_contrast.csv and
              kb_weights.csv (and optionally weight_profiles.csv). Defaults to
              the kb folder distributed with the package.
    weights : None (use kb_weights.csv), the name of a profile in
              weight_profiles.csv, or a dict of the four criterion weights.
    depth_floor : lower limit of the depth factor beyond a method's maximum
              depth (default DEPTH_FLOOR = 0.2; 0 removes all credit).
    """

    def __init__(self, kb_dir: Optional[str] = None, weights=None,
                 depth_floor: float = DEPTH_FLOOR):
        if not 0 <= float(depth_floor) <= 1:
            raise ValueError("depth_floor must be in [0, 1]")
        self.depth_floor = float(depth_floor)
        self.kb_dir = kb_dir or DEFAULT_KB_DIR
        self._load_methods(os.path.join(self.kb_dir, "kb_methods.csv"))
        self._load_contrast(os.path.join(self.kb_dir, "kb_target_contrast.csv"))
        self._load_weights(os.path.join(self.kb_dir, "kb_weights.csv"))
        self._load_profiles(os.path.join(self.kb_dir, "weight_profiles.csv"))
        if weights is not None:
            self.weights = self._resolve_weights(weights)
        self.validate()

    # ------------------------------------------------------------ loading
    def _load_methods(self, path):
        self.methods, self.display_names, self.method_basis = {}, {}, {}
        for r in _read_csv(path):
            m = r["method"].strip()
            self.methods[m] = dict(
                depth_range=(float(r["depth_min_m"]), float(r["depth_max_m"])),
                resolution=float(r["resolution_index"]),
                cost_per_km=float(r["cost_per_km_usd"]),
                time_per_km=float(r["time_per_km_days"]),
                noise_sensitivity=float(r["noise_sensitivity"]),
                cond_response=r["cond_response"].strip().lower(),
                cond_sensitivity=float(r["cond_sensitivity"]),
            )
            self.display_names[m] = (r.get("display_name") or m).strip()
            self.method_basis[m] = (r.get("basis") or "").strip()

    def _load_contrast(self, path):
        self.target_contrast, self.contrast_range, self.contrast_basis = {}, {}, {}
        for r in _read_csv(path):
            t, m = r["target"].strip().lower(), r["method"].strip()
            x = float(r["contrast"])
            lo = float(r["contrast_low"]) if r.get("contrast_low") else x
            hi = float(r["contrast_high"]) if r.get("contrast_high") else x
            self.target_contrast.setdefault(t, {})[m] = x
            self.contrast_range.setdefault(t, {})[m] = (lo, hi)
            self.contrast_basis.setdefault(t, {})[m] = (r.get("physical_basis") or "").strip()

    def _load_weights(self, path):
        self.weights = {r["criterion"].strip(): float(r["weight"]) for r in _read_csv(path)}

    def _load_profiles(self, path):
        self.weight_profiles = {}
        if os.path.exists(path):
            for r in _read_csv(path):
                self.weight_profiles[r["profile"].strip()] = {c: float(r[c]) for c in CRITERIA}

    def _resolve_weights(self, weights) -> Dict[str, float]:
        if isinstance(weights, str):
            if weights not in self.weight_profiles:
                raise KnowledgeBaseError(f"Unknown weight profile '{weights}'. "
                                         f"Known: {sorted(self.weight_profiles)}")
            return dict(self.weight_profiles[weights])
        return {k: float(v) for k, v in dict(weights).items()}

    def with_weights(self, weights) -> "GeophysicalMethodSelector":
        """Return a copy of this selector that uses other weights."""
        import copy
        s = copy.copy(self)
        s.weights = self._resolve_weights(weights)
        s.validate()
        return s

    def validate(self):
        """Check the knowledge base for errors; raise KnowledgeBaseError."""
        errs = []
        if set(self.weights) != set(CRITERIA):
            errs.append(f"kb_weights.csv must define exactly {CRITERIA}")
        elif abs(sum(self.weights.values()) - 1.0) > 1e-6:
            errs.append(f"weights must sum to 1 (sum = {sum(self.weights.values()):.4f})")
        if any(w < 0 for w in self.weights.values()):
            errs.append("weights must be non-negative")
        for m, p in self.methods.items():
            dmin, dmax = p["depth_range"]
            if not 0 <= dmin < dmax:
                errs.append(f"{m}: need 0 <= depth_min_m < depth_max_m")
            if not 0 < p["resolution"] <= 1:
                errs.append(f"{m}: resolution_index must be in (0, 1]")
            if p["cost_per_km"] <= 0 or p["time_per_km"] <= 0:
                errs.append(f"{m}: cost and time must be positive")
            if not 0 <= p["noise_sensitivity"] <= 1:
                errs.append(f"{m}: noise_sensitivity must be in [0, 1]")
            if p["cond_sensitivity"] < 0:
                errs.append(f"{m}: cond_sensitivity must be >= 0")
            if p["cond_response"] not in COND_RESPONSES:
                errs.append(f"{m}: cond_response must be one of {COND_RESPONSES}")
        for t, row in self.target_contrast.items():
            missing = set(self.methods) - set(row)
            if missing:
                errs.append(f"target '{t}' lacks contrast values for {sorted(missing)}")
            for m, x in row.items():
                if m not in self.methods:
                    errs.append(f"target '{t}' refers to unknown method '{m}'")
                lo, hi = self.contrast_range[t][m]
                if not 0 <= lo <= x <= hi <= 1:
                    errs.append(f"{t}/{m}: need 0 <= low <= contrast <= high <= 1")
        if errs:
            raise KnowledgeBaseError("; ".join(errs))

    def method_key(self, name: str) -> str:
        """Return the knowledge-base key for a method key or display name
        (case-insensitive), e.g. 'TDEM' -> 'TEM', 'ip' -> 'Induced_Polarization'."""
        for m in self.methods:
            if name.lower() in (m.lower(), self.display_names[m].lower()):
                return m
        return name

    @property
    def targets(self) -> List[str]:
        return list(self.target_contrast)

    # ------------------------------------------------------------ inputs
    def resolve_scenario(self, p: Dict) -> Dict:
        """Apply aliases and qualitative levels, fill defaults and check ranges."""
        q = {ALIASES.get(k, k): v for k, v in p.items()}
        for key, levels in QUALITATIVE.items():
            v = q.get(key)
            if isinstance(v, str):
                if v.lower() not in levels:
                    raise ValueError(f"{key}='{v}' not recognised; use one of {sorted(levels)} or a number")
                q[key] = levels[v.lower()]
        q.setdefault("required_resolution", DEFAULT_REQUIRED_RESOLUTION)
        q["target"] = str(q["target"]).lower()
        if q["target"] not in self.target_contrast:
            raise ValueError(f"Unknown target '{q['target']}'. Known: {self.targets}")
        checks = [("target_depth", q["target_depth"] > 0),
                  ("conductivity", q["conductivity"] >= 0),
                  ("noise_level", 0 <= q["noise_level"] <= 100),
                  ("budget", q["budget"] > 0),
                  ("time_constraint", q["time_constraint"] > 0),
                  ("required_resolution", 0 < q["required_resolution"] <= 1)]
        bad = [k for k, ok in checks if not ok]
        if bad:
            raise ValueError(f"Out-of-range input(s): {bad}")
        return q

    def _normalise_overrides(self, overrides: Optional[Dict]) -> Dict:
        """Check and convert per-method overrides (keys as in kb_methods.csv)."""
        out = {}
        for m, d in (overrides or {}).items():
            m = self.method_key(m)
            if m not in self.methods:
                raise ValueError(f"Override refers to unknown method '{m}'. Known: {list(self.methods)}")
            bad = set(d) - set(OVERRIDE_KEYS)
            if bad:
                raise ValueError(f"Unknown override key(s) {sorted(bad)} for {m}; use {OVERRIDE_KEYS}")
            o = dict(d)
            if "cond_response" in o:
                o["cond_response"] = str(o["cond_response"]).lower()
                if o["cond_response"] not in COND_RESPONSES:
                    raise ValueError(f"cond_response must be one of {COND_RESPONSES}")
            for k, v in o.items():
                if k != "cond_response":
                    o[k] = float(v)
            if "depth_min_m" in o or "depth_max_m" in o:
                o["_dmin"] = o.pop("depth_min_m", None)
                o["_dmax"] = o.pop("depth_max_m", None)
            for a, b in (("resolution_index", "resolution"), ("cost_per_km_usd", "cost_per_km"),
                         ("time_per_km_days", "time_per_km")):
                if a in o:
                    o[b] = o.pop(a)
            out[m] = o
            dmin, dmax = self._param(m, "depth_range", out)
            if not 0 <= dmin < dmax:
                raise ValueError(f"{m}: overridden depth range must satisfy 0 <= min < max")
            if not 0 < self._param(m, "resolution", out) <= 1:
                raise ValueError(f"{m}: overridden resolution_index must be in (0, 1]")
            if self._param(m, "cost_per_km", out) <= 0 or self._param(m, "time_per_km", out) <= 0:
                raise ValueError(f"{m}: overridden cost and time must be positive")
            if not 0 <= self._param(m, "noise_sensitivity", out) <= 1:
                raise ValueError(f"{m}: overridden noise_sensitivity must be in [0, 1]")
            if self._param(m, "cond_sensitivity", out) < 0:
                raise ValueError(f"{m}: overridden cond_sensitivity must be >= 0")
        return out

    def _param(self, m: str, key: str, ov: Optional[Dict] = None):
        base = self.methods[m][key]
        o = (ov or {}).get(m, {})
        if key == "depth_range" and ("_dmin" in o or "_dmax" in o):
            dmin = o["_dmin"] if o.get("_dmin") is not None else base[0]
            dmax = o["_dmax"] if o.get("_dmax") is not None else base[1]
            return (float(dmin), float(dmax))
        return o.get(key, base)

    # ------------------------------------------------------------ factors
    def depth_factor(self, method: str, target_depth: float, overrides=None) -> float:
        """1 within range; decreasing beyond the maximum depth down to
        depth_floor; 0.85 when the target is shallower than the minimum depth."""
        dmin, dmax = self._param(method, "depth_range", overrides)
        if dmin <= target_depth <= dmax:
            return 1.0
        if target_depth > dmax:
            return max(self.depth_floor, 1.0 - (target_depth - dmax) / dmax)
        return 0.85

    def noise_factor(self, method: str, noise_level: float, overrides=None) -> float:
        s = self._param(method, "noise_sensitivity", overrides)
        return max(0.0, 1.0 - s * (noise_level / 100.0) ** 2)

    def conductivity_factor(self, method: str, conductivity: float, overrides=None) -> float:
        """Simplified screening penalty for attenuating methods (GPR): linear in
        conductivity, reaching zero at SIGMA_MAX_MS_PER_M / cond_sensitivity
        (about 1050 mS/m for the default GPR value of 0.95; a value of 10
        gives zero at 100 mS/m). It is not a model of radar attenuation. For methods in which
        conductivity is the diagnostic property, or has little effect, the
        factor is 1."""
        if self._param(method, "cond_response", overrides) == "attenuated":
            s = self._param(method, "cond_sensitivity", overrides)
            return max(0.0, 1.0 - s * (conductivity / SIGMA_MAX_MS_PER_M))
        return 1.0

    def resolution_match(self, method: str, required_resolution: float, overrides=None) -> float:
        r = self._param(method, "resolution", overrides)
        return 1.0 if r >= required_resolution else r / required_resolution

    # ------------------------------------------------------------ scoring
    def _criteria(self, q: Dict, m: str, ov: Dict, contrast: Optional[Dict] = None) -> Dict:
        x = (contrast or self.target_contrast[q["target"]])[m]
        f = dict(depth=self.depth_factor(m, q["target_depth"], ov),
                 noise=self.noise_factor(m, q["noise_level"], ov),
                 cond=self.conductivity_factor(m, q["conductivity"], ov),
                 res=self.resolution_match(m, q["required_resolution"], ov))
        crit = dict(
            physical_contrast=x * 100 * f["depth"] * f["cond"],
            data_quality=100 * f["depth"] * f["cond"] * f["noise"] * f["res"],
            cost=max(0.0, 100 - (self._param(m, "cost_per_km", ov) / q["budget"]) * 100),
            effort=max(0.0, 100 - (self._param(m, "time_per_km", ov) / q["time_constraint"]) * 100),
        )
        return dict(contrast=x, factors=f, criteria=crit)

    def _score(self, crit: Dict) -> float:
        return sum(self.weights[c] * crit[c] for c in CRITERIA)

    def rank_methods(self, p: Dict, overrides: Optional[Dict] = None,
                     contrast: Optional[Dict] = None) -> List[Tuple[str, float]]:
        """Return [(method, composite score)] from best to worst."""
        q = self.resolve_scenario(p)
        ov = self._normalise_overrides(overrides)
        scores = {m: self._score(self._criteria(q, m, ov, contrast)["criteria"])
                  for m in self.methods}
        return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)

    def score_breakdown(self, p: Dict, overrides: Optional[Dict] = None) -> List[Dict]:
        """Ranked table showing how each method's score is built.

        For every method: rank, composite score, gap to the top method, the
        weighted contribution of each criterion (these sum to the score), the
        contrast value used, a flag when that contrast is below LOW_CONTRAST,
        a flag when the target lies beyond the maximum depth of the method,
        and the four adjustment factors.
        """
        q = self.resolve_scenario(p)
        ov = self._normalise_overrides(overrides)
        rows = []
        for m in self.methods:
            c = self._criteria(q, m, ov)
            contrib = {k: self.weights[k] * v for k, v in c["criteria"].items()}
            rows.append(dict(method=m, display_name=self.display_names[m],
                             score=sum(contrib.values()),
                             **{f"w_{k}": v for k, v in contrib.items()},
                             contrast=c["contrast"],
                             low_contrast=c["contrast"] < LOW_CONTRAST,
                             beyond_depth=q["target_depth"] > self._param(m, "depth_range", ov)[1],
                             **{f"f_{k}": v for k, v in c["factors"].items()}))
        rows.sort(key=lambda r: r["score"], reverse=True)
        top = rows[0]["score"]
        for i, r in enumerate(rows, 1):
            r["rank"], r["gap_to_top"] = i, top - r["score"]
        return rows

    @staticmethod
    def _perturb(q0: Dict, rng: random.Random, bands: Dict) -> Dict:
        q = dict(q0)
        for key, spec in bands.items():
            v = q0[key]
            if spec[0] == "scale":
                q[key] = v * rng.uniform(spec[1], spec[2])
            elif spec[0] == "shift":
                q[key] = min(spec[4], max(spec[3], v + rng.uniform(spec[1], spec[2])))
            elif spec[0] == "band":
                lo, hi = spec[1].get(int(v), (v * 0.6, v * 1.4)) if v == int(v) else (v * 0.6, v * 1.4)
                q[key] = rng.uniform(lo, hi)
            else:
                raise ValueError(f"Unknown perturbation kind '{spec[0]}' for {key}")
        return q

    def rank_frequency(self, p: Dict, n: int = 2000, seed: int = 20260701,
                       vary_inputs: bool = True, vary_contrast: bool = True,
                       overrides: Optional[Dict] = None,
                       bands: Optional[Dict] = None) -> List[Dict]:
        """Rank frequencies under stated perturbations.

        The scenario is re-ranked n times. In each draw the inputs are varied
        within the bands in PERTURBATION (or those passed in bands) and the
        contrast values are drawn uniformly within their low-high range from
        the knowledge base. For each method the function returns the fraction
        of draws in which it is ranked first (freq_rank1) and within the top
        three (freq_top3). These are frequencies under the stated bands, not
        probabilities that a method will succeed in the field.
        """
        n = int(n)
        if n < 1:
            raise ValueError("n must be at least 1")
        bands = PERTURBATION if bands is None else bands
        unknown = set(bands) - set(PERTURBATION)
        if unknown:
            raise ValueError(f"Unknown perturbation key(s) {sorted(unknown)}")
        q0 = self.resolve_scenario(p)
        self._normalise_overrides(overrides)
        rng = random.Random(seed)
        first = {m: 0 for m in self.methods}
        top3 = {m: 0 for m in self.methods}
        t = q0["target"]
        for _ in range(n):
            q = self._perturb(q0, rng, bands) if vary_inputs else dict(q0)
            contrast = None
            if vary_contrast:
                contrast = {m: rng.uniform(*self.contrast_range[t][m]) for m in self.methods}
            order = [m for m, _ in self.rank_methods(q, overrides, contrast)]
            first[order[0]] += 1
            for m in order[:3]:
                top3[m] += 1
        rows = [dict(method=m, display_name=self.display_names[m],
                     freq_rank1=first[m] / n, freq_top3=top3[m] / n) for m in self.methods]
        rows.sort(key=lambda r: (r["freq_rank1"], r["freq_top3"]), reverse=True)
        return rows

    # ------------------------------------------------------------ export
    @staticmethod
    def write_report(rows: List[Dict], path: str):
        """Write the output of score_breakdown or rank_frequency to CSV."""
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for r in rows:
                w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
