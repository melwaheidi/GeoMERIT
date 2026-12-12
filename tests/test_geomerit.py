"""
test_geomerit.py
================
Basic tests for GeoMERIT: determinism, output completeness, physical sanity,
and score-range validity. Run from the repository root with:  python -m pytest tests
or simply:  python tests/test_geomerit.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from geomerit import GeophysicalMethodSelector

def _scenario(**kw):
    base = dict(target='groundwater', target_depth=40, conductivity=100,
                noise_level=20, budget=5000, time_constraint=3,
                required_resolution=0.7)
    base.update(kw)
    return base

def test_returns_all_nine_methods():
    sel = GeophysicalMethodSelector()
    ranked = sel.rank_methods(_scenario())
    assert len(ranked) == 9
    assert len({m for m, s in ranked}) == 9

def test_deterministic():
    sel = GeophysicalMethodSelector()
    r1 = sel.rank_methods(_scenario())
    r2 = sel.rank_methods(_scenario())
    assert r1 == r2

def test_scores_sorted_descending():
    sel = GeophysicalMethodSelector()
    scores = [s for m, s in sel.rank_methods(_scenario())]
    assert scores == sorted(scores, reverse=True)

def test_ert_leads_conductive_groundwater():
    # For a saline (conductive) groundwater target, an electrical/EM method
    # should lead and GPR should not, on physical grounds.
    sel = GeophysicalMethodSelector()
    order = [m for m, s in sel.rank_methods(_scenario())]
    assert order[0] in ('ERT', 'TEM', 'Induced_Polarization')
    assert order[0] != 'GPR'

def test_gpr_leads_shallow_archaeology():
    sel = GeophysicalMethodSelector()
    order = [m for m, s in sel.rank_methods(
        _scenario(target='archaeology', target_depth=2, conductivity=20,
                  required_resolution=0.9))]
    assert order[0] in ('GPR', 'Magnetometry')

def test_unknown_target_raises():
    sel = GeophysicalMethodSelector()
    try:
        sel.rank_methods(_scenario(target='not_a_target'))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown target")

def test_depth_factor_penalises_beyond_reach_more_than_overcapable():
    sel = GeophysicalMethodSelector()
    # GPR max reach 15 m: a 60 m target is beyond reach (strong penalty),
    # a 0.2 m target is over-capable (mild penalty).
    beyond = sel.depth_factor('GPR', 60)
    over = sel.depth_factor('GPR', 0.2)
    assert beyond < over

def test_conductivity_diagnostic_not_penalised():
    sel = GeophysicalMethodSelector()
    # ERT conductivity is diagnostic -> factor 1.0 regardless of conductivity
    assert sel.conductivity_factor('ERT', 500) == 1.0
    # GPR is attenuated -> factor < 1.0 in conductive ground
    assert sel.conductivity_factor('GPR', 500) < 1.0

# ---------------------------------------------------------------------------
# Knowledge base, transparency and configuration features
# ---------------------------------------------------------------------------
import csv
import os
import shutil
import tempfile

from geomerit import DEFAULT_KB_DIR, KnowledgeBaseError, PERTURBATION

KB_FILES = ("kb_methods.csv", "kb_target_contrast.csv", "kb_weights.csv", "weight_profiles.csv")


def _copy_kb():
    d = tempfile.mkdtemp()
    for f in KB_FILES:
        shutil.copy(os.path.join(DEFAULT_KB_DIR, f), d)
    return d


def test_default_kb_reproduces_benchmark_agreement():
    """Default knowledge base gives 10/22 top-1 and 18/22 top-3 agreement."""
    sel = GeophysicalMethodSelector()
    rows = list(csv.DictReader(open(os.path.join(ROOT, "benchmark", "benchmark_cases.csv"))))
    t1 = t3 = 0
    for r in rows:
        order = [m for m, _ in sel.rank_methods(dict(
            target=r["target_class"], target_depth=float(r["target_depth_m"]),
            conductivity=float(r["conductivity_mS_per_m"]),
            noise_level=float(r["noise_index"]), budget=float(r["budget_usd"]),
            time_constraint=float(r["time_constraint_d"]),
            required_resolution=float(r["required_resolution"])))]
        t1 += order[0] == r["deployed_method"]
        t3 += r["deployed_method"] in order[:3]
    assert (len(rows), t1, t3) == (22, 10, 18)


def test_breakdown_contributions_sum_to_score():
    sel = GeophysicalMethodSelector()
    for r in sel.score_breakdown(_scenario()):
        parts = r["w_physical_contrast"] + r["w_data_quality"] + r["w_cost"] + r["w_effort"]
        assert abs(parts - r["score"]) < 1e-9


def test_breakdown_order_matches_ranking():
    sel = GeophysicalMethodSelector()
    a = [m for m, _ in sel.rank_methods(_scenario())]
    b = [r["method"] for r in sel.score_breakdown(_scenario())]
    assert a == b


def test_override_extends_depth_for_long_arrays():
    """A deep target penalises ERT by default; a long-array override removes it."""
    sel = GeophysicalMethodSelector()
    p = _scenario(target_depth=300)
    assert sel.depth_factor("ERT", 300) < 1.0
    ov = {"ERT": {"depth_max_m": 500}}
    assert sel.depth_factor("ERT", 300, sel._normalise_overrides(ov)) == 1.0
    before = dict(sel.rank_methods(p))["ERT"]
    after = dict(sel.rank_methods(p, overrides=ov))["ERT"]
    assert after > before


def test_custom_target_class_from_files():
    """A new target class can be added by editing the contrast file only."""
    d = _copy_kb()
    with open(os.path.join(d, "kb_target_contrast.csv"), "a", newline="") as f:
        w = csv.writer(f)
        for m in GeophysicalMethodSelector().methods:
            x = 0.9 if m == "ERT" else 0.3
            w.writerow(["contaminant_plume", m, x, max(0, x - 0.1), min(1, x + 0.1), "test"])
    sel = GeophysicalMethodSelector(kb_dir=d)
    assert "contaminant_plume" in sel.targets
    assert sel.rank_methods(_scenario(target="contaminant_plume"))[0][0] == "ERT"


def test_invalid_weights_rejected():
    d = _copy_kb()
    with open(os.path.join(d, "kb_weights.csv"), "w", newline="") as f:
        csv.writer(f).writerows([["criterion", "weight", "description"],
                                 ["physical_contrast", 0.5, ""], ["data_quality", 0.3, ""],
                                 ["cost", 0.2, ""], ["effort", 0.1, ""]])
    try:
        GeophysicalMethodSelector(kb_dir=d)
    except KnowledgeBaseError:
        return
    raise AssertionError("weights summing to 1.1 should be rejected")


def test_missing_contrast_value_rejected():
    d = _copy_kb()
    path = os.path.join(d, "kb_target_contrast.csv")
    rows = list(csv.reader(open(path)))
    rows = [r for r in rows if not (r[0] == "void" and r[1] == "GPR")]
    csv.writer(open(path, "w", newline="")).writerows(rows)
    try:
        GeophysicalMethodSelector(kb_dir=d)
    except KnowledgeBaseError:
        return
    raise AssertionError("a missing contrast value should be rejected")


def test_qualitative_inputs_match_numbers():
    sel = GeophysicalMethodSelector()
    a = sel.rank_methods(_scenario(conductivity="conductive", noise_level="rural",
                                   budget="moderate"))
    b = sel.rank_methods(_scenario(conductivity=100, noise_level=20, budget=5000))
    assert a == b


def test_out_of_range_input_rejected():
    sel = GeophysicalMethodSelector()
    try:
        sel.rank_methods(_scenario(noise_level=150))
    except ValueError:
        return
    raise AssertionError("noise index above 100 should be rejected")


def test_rank_frequency_is_consistent_and_seeded():
    sel = GeophysicalMethodSelector()
    r1 = sel.rank_frequency(_scenario(), n=300, seed=1)
    r2 = sel.rank_frequency(_scenario(), n=300, seed=1)
    assert r1 == r2
    assert abs(sum(r["freq_rank1"] for r in r1) - 1.0) < 1e-9
    assert abs(sum(r["freq_top3"] for r in r1) - 3.0) < 1e-9


def test_rank_frequency_rejects_bad_n_and_bands():
    sel = GeophysicalMethodSelector()
    for n in (0, -5):
        try:
            sel.rank_frequency(_scenario(), n=n)
        except ValueError:
            continue
        raise AssertionError("n < 1 should be rejected")
    try:
        sel.rank_frequency(_scenario(), n=10, bands={"not_an_input": ("scale", 0.5, 2)})
    except ValueError:
        return
    raise AssertionError("an unknown perturbation key should be rejected")


def test_rank_frequency_custom_bands_without_variation():
    """With empty bands and no contrast variation every draw equals the base ranking."""
    sel = GeophysicalMethodSelector()
    top = sel.rank_methods(_scenario())[0][0]
    r = sel.rank_frequency(_scenario(), n=50, bands={}, vary_contrast=False)
    assert r[0]["method"] == top and r[0]["freq_rank1"] == 1.0
    assert "required_resolution" in PERTURBATION


def test_contrast_enters_score_once():
    """Data quality does not depend on the contrast value."""
    sel = GeophysicalMethodSelector()
    q = sel.resolve_scenario(_scenario())
    ov = sel._normalise_overrides(None)
    base = sel._criteria(q, "GPR", ov)
    other = dict(sel.target_contrast["groundwater"], GPR=0.99)
    alt = sel._criteria(q, "GPR", ov, other)
    assert base["criteria"]["data_quality"] == alt["criteria"]["data_quality"]
    assert alt["criteria"]["physical_contrast"] > base["criteria"]["physical_contrast"]


def test_depth_beyond_reach_lowers_data_quality():
    sel = GeophysicalMethodSelector()
    shallow = {r["method"]: r for r in sel.score_breakdown(_scenario(target_depth=5))}
    deep = {r["method"]: r for r in sel.score_breakdown(_scenario(target_depth=200))}
    assert deep["GPR"]["w_data_quality"] < shallow["GPR"]["w_data_quality"]


def test_extreme_conductivity():
    sel = GeophysicalMethodSelector()
    assert sel.conductivity_factor("GPR", 0) == 1.0
    assert sel.conductivity_factor("GPR", 1e6) == 0.0
    ov = sel._normalise_overrides({"GPR": {"cond_sensitivity": 10}})
    assert sel.conductivity_factor("GPR", 100, ov) == 0.0
    order = [m for m, _ in sel.rank_methods(_scenario(target="void", target_depth=3,
                                                      conductivity=5000))]
    assert order[0] != "GPR"
    for _, s in sel.rank_methods(_scenario(conductivity=5000)):
        assert s >= 0


def test_extreme_depth():
    sel = GeophysicalMethodSelector()
    assert sel.depth_factor("GPR", 1e5) == 0.20
    ranked = sel.rank_methods(_scenario(target_depth=1e5))
    assert len(ranked) == 9 and all(s >= 0 for _, s in ranked)
    ranked = sel.rank_methods(_scenario(target_depth=0.01))
    assert len(ranked) == 9


def test_extreme_budget_and_time():
    sel = GeophysicalMethodSelector()
    tiny = sel.score_breakdown(_scenario(budget=1, time_constraint=0.01))
    assert all(r["w_cost"] == 0 and r["w_effort"] == 0 for r in tiny)
    huge = sel.score_breakdown(_scenario(budget=1e9, time_constraint=1e6))
    assert all(r["w_cost"] > 0.199 and r["w_effort"] > 0.099 for r in huge)


def test_scores_bounded_0_100():
    sel = GeophysicalMethodSelector()
    for t in sel.targets:
        for d in (0.5, 5, 50, 500):
            for c in (1, 50, 500):
                for _, s in sel.rank_methods(_scenario(target=t, target_depth=d, conductivity=c)):
                    assert 0 <= s <= 100


def test_invalid_overrides_rejected():
    sel = GeophysicalMethodSelector()
    bad = [{"NotAMethod": {"depth_max_m": 10}},
           {"ERT": {"depth_maximum": 10}},
           {"ERT": {"depth_max_m": 0.5, "depth_min_m": 1}},
           {"ERT": {"resolution_index": 1.5}},
           {"GPR": {"cond_response": "magic"}},
           {"GPR": {"cond_sensitivity": -1}}]
    for ov in bad:
        try:
            sel.rank_methods(_scenario(), overrides=ov)
        except ValueError:
            continue
        raise AssertionError(f"override {ov} should be rejected")


def test_display_name_accepted_in_overrides():
    sel = GeophysicalMethodSelector()
    a = sel.rank_methods(_scenario(target_depth=300), overrides={"TDEM": {"depth_max_m": 800}})
    b = sel.rank_methods(_scenario(target_depth=300), overrides={"TEM": {"depth_max_m": 800}})
    assert a == b


def test_weight_profiles():
    sel = GeophysicalMethodSelector()
    assert {"physics_led", "budget_limited", "time_limited", "equal"} <= set(sel.weight_profiles)
    assert sel.weight_profiles["physics_led"] == sel.weights
    for name in sel.weight_profiles:
        s2 = GeophysicalMethodSelector(weights=name)
        assert abs(sum(s2.weights.values()) - 1) < 1e-9
    try:
        GeophysicalMethodSelector(weights="nonexistent")
    except KnowledgeBaseError:
        pass
    else:
        raise AssertionError("unknown profile should be rejected")
    try:
        GeophysicalMethodSelector(weights=dict(physical_contrast=0.9, data_quality=0.9,
                                               cost=0.1, effort=0.1))
    except KnowledgeBaseError:
        return
    raise AssertionError("weights not summing to 1 should be rejected")


def test_low_contrast_flag():
    from geomerit import LOW_CONTRAST
    sel = GeophysicalMethodSelector()
    for r in sel.score_breakdown(_scenario()):
        assert r["low_contrast"] == (r["contrast"] < LOW_CONTRAST)
    flagged = {r["method"] for r in sel.score_breakdown(_scenario()) if r["low_contrast"]}
    assert "Magnetometry" in flagged and "ERT" not in flagged


def test_depth_floor_and_flag():
    from geomerit import DEPTH_FLOOR
    sel = GeophysicalMethodSelector()
    assert sel.depth_factor("GPR", 1e5) == DEPTH_FLOOR
    hard = GeophysicalMethodSelector(depth_floor=0)
    assert hard.depth_factor("GPR", 1e5) == 0.0
    rows = {r["method"]: r for r in hard.score_breakdown(_scenario(target_depth=300))}
    assert rows["GPR"]["beyond_depth"] and rows["GPR"]["w_physical_contrast"] == 0
    assert rows["GPR"]["w_data_quality"] == 0
    assert not rows["TEM"]["beyond_depth"]
    try:
        GeophysicalMethodSelector(depth_floor=1.5)
    except ValueError:
        return
    raise AssertionError("depth_floor outside [0, 1] should be rejected")


def test_depth_floor_does_not_change_benchmark():
    import csv
    rows = list(csv.DictReader(open(os.path.join(ROOT, "benchmark", "benchmark_cases.csv"))))
    for floor in (0.0, 0.2):
        sel = GeophysicalMethodSelector(depth_floor=floor)
        t1 = t3 = 0
        for r in rows:
            p = dict(target=r["target_class"], target_depth=float(r["target_depth_m"]),
                     conductivity=float(r["conductivity_mS_per_m"]), noise_level=float(r["noise_index"]),
                     budget=float(r["budget_usd"]), time_constraint=float(r["time_constraint_d"]),
                     required_resolution=float(r["required_resolution"]))
            order = [m for m, _ in sel.rank_methods(p)]
            t1 += order[0] == r["deployed_method"]
            t3 += r["deployed_method"] in order[:3]
        assert (t1, t3) == (10, 18)


def test_cohens_kappa_from_marginals():
    """Kappa for the benchmark, computed from the marginal totals."""
    import csv
    from collections import Counter
    rows = list(csv.DictReader(open(os.path.join(ROOT, "benchmark", "benchmark_cases.csv"))))
    sel = GeophysicalMethodSelector()
    pred, dep = [], []
    for r in rows:
        p = dict(target=r["target_class"], target_depth=float(r["target_depth_m"]),
                 conductivity=float(r["conductivity_mS_per_m"]), noise_level=float(r["noise_index"]),
                 budget=float(r["budget_usd"]), time_constraint=float(r["time_constraint_d"]),
                 required_resolution=float(r["required_resolution"]))
        pred.append(sel.rank_methods(p)[0][0])
        dep.append(r["deployed_method"])
    n = len(rows)
    po = sum(a == b for a, b in zip(pred, dep)) / n
    cp, cd = Counter(pred), Counter(dep)
    pe = sum(cp[k] * cd[k] for k in set(cp) | set(cd)) / n ** 2
    assert abs(po - 10 / 22) < 1e-12
    assert abs((po - pe) / (1 - pe) - 0.3053) < 1e-3


def test_cli_runs():
    from geomerit.cli import main
    main(["--target", "groundwater", "--depth", "40", "--conductivity", "conductive",
          "--noise", "rural", "--budget", "moderate", "--time", "moderate",
          "--weights", "budget_limited", "--override", "TDEM:depth_max_m=600",
          "--frequency", "20", "--depth-floor", "0"])


if __name__ == '__main__':
    fns = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    passed = 0
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
        passed += 1
    print(f"\n{passed}/{len(fns)} tests passed")
