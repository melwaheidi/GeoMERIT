# Using GeoMERIT

GeoMERIT can be used from Python or from the command line. In both cases it
reads its knowledge base from CSV files that can be edited in any spreadsheet
program.

## Command line

After `pip install .` the command `geomerit` is available (or run
`python -m geomerit.cli` with `src` on the Python path).

```
geomerit --target groundwater --depth 40 --conductivity conductive \
    --noise rural --budget moderate --time moderate --resolution 0.7 \
    --frequency 2000 --out report.csv
```

The output lists every method with its rank, composite score, gap to the
top-ranked method and the weighted contribution of each criterion. Methods
whose contrast for the target is below 0.30 are marked with `*`, and methods
whose maximum depth is shallower than the target with `+`. With
`--frequency N` it also reports how often each method is ranked first, and
within the top three, over N perturbed draws. Other options:

| Option | Meaning |
|---|---|
| `--weights NAME` | weight profile: `physics_led` (default), `budget_limited`, `time_limited`, `equal`, or any profile added to `weight_profiles.csv` |
| `--override METHOD:key=value` | survey-specific change, repeatable, e.g. `ERT:depth_max_m=400`, `GPR:cond_sensitivity=10` |
| `--depth-floor X` | lower limit of the depth factor beyond a method's maximum depth (default 0.2; 0 gives such methods no credit for contrast or data quality) |
| `--kb FOLDER` | use an edited copy of the knowledge base |
| `--out FILE` | write the score breakdown to CSV |

## Python

```python
from geomerit import GeophysicalMethodSelector

sel = GeophysicalMethodSelector()                 # default knowledge base
# GeophysicalMethodSelector(kb_dir="my_kb", weights="budget_limited")
scenario = dict(target="groundwater", target_depth=40, conductivity=100,
                noise_level=20, budget=5000, time_constraint=3,
                required_resolution=0.7)

sel.rank_methods(scenario)        # [(method, score), ...] best first
sel.score_breakdown(scenario)     # ranked table with contributions and flags
sel.rank_frequency(scenario)      # freq_rank1 and freq_top3 for each method
sel.with_weights({"physical_contrast": 0.5, "data_quality": 0.3,
                  "cost": 0.1, "effort": 0.1}).rank_methods(scenario)
```

## Inputs

| Input | Unit or scale | Qualitative levels accepted |
|---|---|---|
| `target` | target class defined in `kb_target_contrast.csv` (defaults: `groundwater`, `void`, `archaeology`) | |
| `target_depth` | m | |
| `conductivity` | ground conductivity, mS/m | `resistive`/`low` 20, `moderate` 50, `conductive`/`high`/`saline` 100 |
| `noise_level` | noise index, 0 (quiet) to 100 (severe) | `low`/`rural` 20, `moderate`/`suburban` 40, `high`/`urban`/`industrial` 60 |
| `budget` | USD per km of survey line | `low` 3000, `moderate` 5000, `high` 10000 |
| `time_constraint` | days per km of survey line | `tight` 2, `moderate` 3, `relaxed` 5 |
| `required_resolution` | resolution index, 0-1 (default 0.6) | `moderate` 0.6, `high` 0.8 |

`noise_index` and `conductivity_mS_per_m` are accepted as aliases.

**Noise index.** Noise is measured in different units by different methods,
so GeoMERIT uses a single relative index. Each method's sensitivity to it is
set by `noise_sensitivity` in `kb_methods.csv`.

**Resolution index.** The typical ability of a method, in its default
configuration, to resolve the spatial dimensions of a near-surface target. It
is a relative index, not a length.

**Composite score.** A relative index for comparing methods within one
scenario. It has no pass mark. Use the rank, the gap to the top method and the
criterion breakdown.

## Method names

Methods are stored under keys (`ERT`, `Induced_Polarization`,
`Self_Potential`, `GPR`, `TEM`, `Seismic_Refraction`, `Magnetometry`,
`Gravity`, `Radiometric`) and shown with display names (ERT, IP, SP, GPR,
TDEM, ...). Overrides accept either, case-insensitively, so `TDEM` and `TEM`
are equivalent.

## Survey-specific overrides

The default capability values describe a typical configuration of each method
(stated in the `basis` column of `kb_methods.csv`). When a survey design
differs, override the relevant values for that run only:

```python
sel.rank_methods(scenario, overrides={"ERT": {"depth_max_m": 400},
                                      "GPR": {"cond_sensitivity": 10}})
```

Accepted keys: `depth_min_m`, `depth_max_m`, `resolution_index`,
`cost_per_km_usd`, `time_per_km_days`, `noise_sensitivity`,
`cond_sensitivity`, `cond_response`. Unknown methods or keys, and values out
of range, raise an error.

**GPR in conductive ground.** The conductivity factor is
`max(0, 1 - cond_sensitivity * sigma / 1000)` with sigma in mS/m. The default
GPR value (0.95) reaches zero only near 1050 mS/m, which is lenient. It is a
simplified screening penalty, not a model of radar attenuation. The default
is a convention that places the zero near 1000 mS/m; it is not calibrated.
To set it for an antenna, decide the conductivity sigma_limit above which GPR
is no longer useful for the target depth in question and use
`cond_sensitivity = 1000 / sigma_limit` (5 gives zero at 200 mS/m, 10 at
100 mS/m).

## Depth beyond reach

When the target is deeper than a method's maximum depth, the depth factor
decreases with the excess depth down to `depth_floor` (default 0.2). The soft
floor keeps a ranking defined when depth limits are uncertain and depend on
the survey layout. `GeophysicalMethodSelector(depth_floor=0)` (or
`--depth-floor 0`) gives such methods no credit for contrast or data quality;
on the 22 benchmark cases this does not change any result. The breakdown flags
these methods (`beyond_depth`).

## Weight profiles

`weight_profiles.csv` holds named profiles. `physics_led` equals the default
in `kb_weights.csv`; the others are illustrative.

| Profile | Contrast | Quality | Cost | Time |
|---|---|---|---|---|
| physics_led | 0.40 | 0.30 | 0.20 | 0.10 |
| budget_limited | 0.30 | 0.20 | 0.40 | 0.10 |
| time_limited | 0.30 | 0.20 | 0.10 | 0.40 |
| equal | 0.25 | 0.25 | 0.25 | 0.25 |

The weighted sum is compensatory: under cost- or time-led profiles a cheap or
fast method with a low contrast can rise in the ranking. `score_breakdown`
flags such methods (`low_contrast`, contrast below `LOW_CONTRAST = 0.30`).

## Rank frequencies

`rank_frequency(scenario, n=2000, seed=20260701, vary_inputs=True,
vary_contrast=True, overrides=None, bands=None)` re-ranks the scenario `n`
times. The default bands (`geomerit.PERTURBATION`) are:

| Input | Perturbation |
|---|---|
| `target_depth` | multiplied by U(0.6, 1.4) |
| `conductivity` | drawn within its level: 20 -> U(5, 35), 30 -> U(15, 45), 50 -> U(30, 80), 100 -> U(70, 160); other values multiplied by U(0.6, 1.4) |
| `noise_level` | plus U(-15, 15), clipped to [0, 95] |
| `budget`, `time_constraint` | multiplied by U(0.7, 1.6) |
| `required_resolution` | plus U(-0.1, 0.1), clipped to [0.05, 1] |

Contrast values are drawn uniformly within their low-high range. The bands are
a stated convention; pass `bands={...}` with entries of the form
`("scale", lo, hi)`, `("shift", lo, hi, min, max)` or `("band", {level: (lo, hi)})`
to use others, or `bands={}` to vary nothing but the contrast values.

## Editing the knowledge base

Copy the files in `src/geomerit/kb/` to a folder, edit them and pass the
folder with `kb_dir=` (Python) or `--kb` (command line).

| File | Contents |
|---|---|
| `kb_methods.csv` | one row per method: depth range, resolution index, cost and time per km, noise sensitivity, conductivity response (`diagnostic`, `attenuated` or `neutral`), conductivity sensitivity, and the basis of the defaults |
| `kb_target_contrast.csv` | one row per target and method: contrast value (0-1), a low-high range, and the physical basis |

Both files have a `value_type` column. All defaults are `expert-assigned`
(ordinal judgements informed by standard textbooks); mark values you replace
with measured or literature figures accordingly.
| `kb_weights.csv` | the four default criterion weights (must sum to 1) |
| `weight_profiles.csv` | optional named weight profiles |

A method is added by adding one row to `kb_methods.csv` and one row per target
to `kb_target_contrast.csv`. A target class is added, or a broad class split
(for example air-filled and water-filled voids), by adding one row per method
to `kb_target_contrast.csv`. The files are checked when loaded, and missing
values, out-of-range values or weights that do not sum to 1 are reported as
errors.

## Reproducing the published results

`python reproduce.py` runs the tests and regenerates every result table and
figure from `benchmark/benchmark_cases.csv` and the default knowledge base.
