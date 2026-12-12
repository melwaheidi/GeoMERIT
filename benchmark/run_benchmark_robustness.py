"""
run_benchmark_robustness.py
===========================
Sensitivity of each benchmark result to the encoded scenario inputs.

Most inputs of the 22 cases were assigned from qualitative descriptions, so a
single top-1 result could depend on one arbitrary numerical choice. For each
case the scenario is re-ranked N_MC times with every input varied within the
default bands in geomerit.PERTURBATION (depth x0.6-1.4; conductivity within
its qualitative band; noise index +/-15; budget and time x0.7-1.6; required
resolution +/-0.1). Contrast values are held at their defaults here, so the
result isolates the encoding of the inputs. A second column also varies the
contrast values within their knowledge-base ranges.

Classification thresholds (a stated convention):
  stable match      deployed method first in the base ranking and in >= 80 %
                    of draws
  stable mismatch   deployed method not first in the base ranking and first
                    in <= 20 % of draws
  sensitive         all other cases

Output: benchmark_robustness.csv
"""

import csv
import statistics
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from geomerit import GeophysicalMethodSelector
from run_benchmark import load_cases, scenario

N_MC = 2000
SEED = 20260701
STABLE_MATCH = 0.80
STABLE_MISMATCH = 0.20


def main():
    sel = GeophysicalMethodSelector()
    per_case = []
    for i, row in enumerate(load_cases()):
        dep = row['deployed_method']
        p = scenario(row)
        base_top1 = sel.rank_methods(p)[0][0] == dep
        fi = {r['method']: r for r in sel.rank_frequency(p, n=N_MC, seed=SEED + i,
                                                          vary_contrast=False)}
        fa = {r['method']: r for r in sel.rank_frequency(p, n=N_MC, seed=SEED + i)}
        t1, t3 = fi[dep]['freq_rank1'], fi[dep]['freq_top3']
        if base_top1 and t1 >= STABLE_MATCH:
            cls = 'stable match'
        elif not base_top1 and t1 <= STABLE_MISMATCH:
            cls = 'stable mismatch'
        else:
            cls = 'sensitive'
        per_case.append(dict(case_id=row['case_id'], target_class=row['target_class'],
                             deployed=dep, base_top1=base_top1,
                             freq_top1_inputs=round(t1, 3), freq_top3_inputs=round(t3, 3),
                             freq_top1_inputs_contrast=round(fa[dep]['freq_rank1'], 3),
                             freq_top3_inputs_contrast=round(fa[dep]['freq_top3'], 3),
                             stability=cls))

    with open('benchmark_robustness.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(per_case[0].keys()))
        w.writeheader()
        w.writerows(per_case)

    print(f"N = {len(per_case)} cases, {N_MC} draws per case, seed {SEED} + case index\n")
    for k in ('freq_top1_inputs', 'freq_top3_inputs', 'freq_top1_inputs_contrast',
              'freq_top3_inputs_contrast'):
        print(f"mean {k:28s} {statistics.mean(r[k] for r in per_case):.3f}")
    print()
    for cls in ('stable match', 'stable mismatch', 'sensitive'):
        sub = [r for r in per_case if r['stability'] == cls]
        print(f"{cls:16s} {len(sub):2d}  [{', '.join(r['case_id'] for r in sub)}]")
    print()
    for r in per_case:
        print(f"{r['case_id']} {r['deployed']:22s} base_top1={str(r['base_top1']):5s} "
              f"top1 {r['freq_top1_inputs']:.3f} top3 {r['freq_top3_inputs']:.3f} | with contrast "
              f"{r['freq_top1_inputs_contrast']:.3f} {r['freq_top3_inputs_contrast']:.3f}  {r['stability']}")


if __name__ == '__main__':
    main()
