# GeoMERIT

**Geophysical Method Evaluation and Ranking by Investigation Target**

GeoMERIT is an open-source Python tool that ranks near-surface geophysical
methods for a stated investigation target. It records the reasoning behind a
method choice as an explicit, editable knowledge base and combines four
criteria (physical-property contrast, data quality at the target, cost, and
time) with a transparent weighted sum. It is intended mainly for teaching
environmental geophysics and for documenting the rationale of survey-planning
decisions. It does not replace expert judgement or the modelling of a specific
survey design.

- Author: Mahmoud M. Elwaheidi, Department of Geology and Geophysics, College
  of Science, King Saud University, Riyadh, Saudi Arabia
  (melwaheidi@ksu.edu.sa; ORCID 0000-0003-4863-3184)
- Licence: MIT (see `LICENSE.txt`)
- Archived version (v2.0.0): https://doi.org/10.5281/zenodo.25125953

## What it does

For a scenario (target class, depth, ground conductivity, noise, budget,
schedule and required resolution) GeoMERIT

- ranks the methods in the knowledge base (nine by default: ERT, IP, SP, GPR,
  TDEM, seismic refraction, magnetometry, gravity and radiometric surveying);
- shows the weighted contribution of each criterion to every score, so each
  number can be traced to an input or a knowledge-base entry, and flags
  methods whose contrast for the target is low or whose maximum depth is
  shallower than the target;
- accepts survey-specific overrides of the default capabilities (for example a
  long ERT array or a low-frequency GPR antenna) for a single run;
- accepts named weight profiles (physics-led default, budget-limited,
  time-limited, equal) or any custom weights;
- reports rank frequencies: how often each method is ranked first and within
  the top three when the inputs and contrast values are varied within stated,
  adjustable bands. These are frequencies under the stated bands, not
  probabilities of field success.

The composite score is relative to the scenario and has no pass mark.

## Scoring

    P = 100 X(m,t) f_depth f_cond              physical-property contrast
    Q = 100 f_depth f_cond f_noise f_res       data quality at the target
    C = max(0, 100 (1 - cost_m / budget))      cost
    T = max(0, 100 (1 - time_m / schedule))    time
    S = w_P P + w_Q Q + w_C C + w_T T

The contrast X enters the score once. Default weights 0.40/0.30/0.20/0.10
express a physics-led priority; they are a design choice, not an optimum.
The GPR conductivity factor `max(0, 1 - k sigma / 1000)` is a simplified
screening penalty, not a model of radar attenuation; with the default
`k = 0.95` it is lenient, so set `cond_sensitivity = 1000 / sigma_limit` for
your antenna when working in conductive ground. Beyond a method's maximum
depth the depth factor falls to a soft floor of 0.2; set `depth_floor=0` to
give such methods no credit. The contrast values are ordinal; adding them
assumes equal spacing between levels, which is a modelling simplification.

## Installation

```
pip install .                    # installs the geomerit package and command
pip install -r requirements.txt  # extra packages for the benchmark and figures
```

The core package needs only Python 3.8 or later and its standard library.

## Quick start

Command line:

```
geomerit --target groundwater --depth 40 --conductivity conductive \
    --noise rural --budget moderate --time moderate --resolution 0.7 \
    --frequency 2000
```

Python:

```python
from geomerit import GeophysicalMethodSelector
sel = GeophysicalMethodSelector()
site = dict(target="groundwater", target_depth=40, conductivity="conductive",
            noise_level="rural", budget="moderate", time_constraint="moderate",
            required_resolution=0.7)
sel.score_breakdown(site)
sel.rank_frequency(site, n=2000)
sel.with_weights("budget_limited").score_breakdown(site)
```

See `USAGE.md` for all inputs, units, qualitative levels, overrides, weight
profiles and perturbation bands, and `examples/GeoMERIT_demo.ipynb` for a
worked demonstration.

## Repository layout

| Path | Contents |
|---|---|
| `src/geomerit/` | the package: `selector.py` (decision engine), `cli.py` (command line) |
| `src/geomerit/kb/` | default knowledge base (CSV) |
| `tests/` | automated tests (`python -m pytest tests` or `python tests/test_geomerit.py`) |
| `benchmark/` | 22 published field cases, analysis scripts, result tables and supplementary figures |
| `paper/` | scripts for the paper figures and the numbers quoted in the examples |
| `examples/` | demonstration notebook |
| `reproduce.py` | regenerates every result and figure |

## Knowledge base

| File | Contents |
|---|---|
| `kb_methods.csv` | capabilities of each method and the configuration the defaults represent |
| `kb_target_contrast.csv` | contrast value (0-1) for each target and method, with a range and the physical basis |
| `kb_weights.csv` | the default criterion weights |
| `weight_profiles.csv` | named alternative weight profiles |

The default contrast values are ordinal judgements informed by standard
references (Telford et al., 1990; Reynolds, 2011; Milsom and Eriksen, 2011;
Everett, 2013; Binley et al., 2015; Parsekian et al., 2015). They are not
measured or fitted to any data, and they are meant to be examined, discussed
and changed. The default range of each value is a uniform +/-0.10, a
convention rather than an uncertainty estimate. Default depth ranges describe
a typical configuration of each method. Costs and times are illustrative
planning estimates for relative comparison, not quotations; replace them with
local figures.

## Reproducing the published results

```
python reproduce.py
```

`benchmark/benchmark_cases.csv` lists the 22 published field cases used for a
retrospective consistency check: the scenario inputs encoded from each source,
the encoded deployed method, all knowledge-base methods acquired, the basis of
the encoding, whether the depth was reported or estimated, the kind of
evidence behind the interpretation, and the full reference. Inputs other than
depth were not reported in any source and were assigned from the qualitative
levels. Third-party data and text are not redistributed.

| Script (in `benchmark/`) | Output |
|---|---|
| `run_benchmark.py` | agreement with the encoded and with any acquired method, and the resolution-only baseline (`benchmark_results.csv`) |
| `run_benchmark_robustness.py` | sensitivity of each case to the encoded inputs (`benchmark_robustness.csv`) |
| `run_benchmark_statistics.py` | bootstrap intervals, Cohen's kappa (top 1) and chance-adjusted hit rates (`benchmark_statistics.csv`) |
| `run_weight_sensitivity.py` | sensitivity of agreement to the weights (`weight_sensitivity_*.csv`) |
| `run_weight_derivation.py` | comparison with entropy-derived weights (`weight_derivation.csv`) |
| `run_weight_profiles.py` | agreement under each named profile (`weight_profiles_results.csv`) |
| `failure_analysis.py` | classification of stable disagreements (`failure_analysis.csv`) |

## Limitations

GeoMERIT ranks single methods; integrated surveys and the extraction of
several properties from one data set are not modelled, although a combined
acquisition can be entered as its own method. When two methods share an
acquisition (for example ERT and IP), read the shortlist as a combination.
The weighted sum is compensatory, so a cheap method with low contrast can rank
well under cost- or time-led weights; the low-contrast flag makes this
visible. Agreement with documented practice is a consistency check, not a
validation of predictive skill: published surveys report methods that worked,
most scenario inputs were assigned, the encodings were made by one reader and
the sample is small. ERT or GPR is ranked first in 20 of the 22 benchmark
cases, a consequence of the default contrast matrix; a resolution-only
baseline comes close to the full model on this sample. Rank frequencies show
sensitivity to the stated bands but cannot detect wrong inputs.

## Funding

Ongoing Research Funding program, (ORF-2026-1771), King Saud University,
Riyadh, Saudi Arabia.
