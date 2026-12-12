# Changelog

## 2.0.0 (2026-12-12)

### Changed
- Scoring: the contrast value now enters the score once, through the
  physical-property-contrast criterion. The data-quality criterion is
  100 f_depth f_cond f_noise f_res, so depth reach and ground conductivity
  affect both detection and data quality.
- Package layout: the engine is the `geomerit` package under `src/`, with the
  knowledge base in `src/geomerit/kb/`, tests in `tests/`, benchmark material
  in `benchmark/`, paper figures in `paper/` and the notebook in `examples/`.
  The command `geomerit` replaces `geomerit_cli.py`.
- `rank_probability` is replaced by `rank_frequency`, which returns
  `freq_rank1` and `freq_top3`. The perturbation bands are published in
  `geomerit.PERTURBATION`, include the required resolution, and can be
  replaced with `bands=`. CLI option `--probability` is now `--frequency`.
- `cond_sensitivity` may exceed 1, so the GPR screening penalty can be made
  steeper for a given antenna.
- Benchmark statistics: Cohen's kappa is computed from the two rating
  distributions (top 1 only), with a bootstrap interval; top-3 agreement is
  reported as a chance-adjusted hit rate. The resolution-only baseline
  replaces the former target-blind label.
- Benchmark sensitivity check now also varies the required resolution.
- Corrected DOI of Soueid Ahmed et al. (2019), title of Maurya et al. (2017)
  and edition and year of Milsom and Eriksen (2011).

### Added
- Configurable depth floor (`depth_floor=`, CLI `--depth-floor`) and a
  `beyond_depth` flag in `score_breakdown`.
- Top-1 confusion matrix written by `run_benchmark_statistics.py`
  (`benchmark_confusion_top1.csv`); test of kappa from marginal totals.
- `value_type` column in the knowledge-base files.
- Named weight profiles (`weight_profiles.csv`; `weights=` argument,
  `with_weights()`, CLI `--weights`).
- Low-contrast flag in `score_breakdown` and in the CLI output.
- Validation of override method names and keys, with display names (e.g.
  TDEM) accepted.
- Provenance columns in `benchmark_cases.csv` (depth status, status of other
  inputs, methods acquired, other techniques, basis of the encoded method,
  type of evidence) and agreement with any acquired method.
- Edge-case tests (extreme conductivity, depth, budget and time; invalid
  overrides; invalid sample sizes); 34 tests in total.
- Supplementary conductivity-sensitivity figure and `paper/paper_numbers.py`.

## 1.0.0
- First public release.
