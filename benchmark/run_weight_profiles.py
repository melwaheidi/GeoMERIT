"""
run_weight_profiles.py
======================
Benchmark agreement under each named weight profile in weight_profiles.csv.
The profiles other than the default are illustrative; they show how a
different priority changes the ranking, not a recommended setting.

Output: weight_profiles_results.csv
"""
import csv
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from geomerit import GeophysicalMethodSelector
from run_benchmark import load_cases, scenario


def main():
    base = GeophysicalMethodSelector()
    cases = load_cases()
    rows = []
    for name, w in base.weight_profiles.items():
        sel = base.with_weights(name)
        t1 = t3 = 0
        firsts = {}
        for row in cases:
            order = [m for m, _ in sel.rank_methods(scenario(row))]
            t1 += order[0] == row['deployed_method']
            t3 += row['deployed_method'] in order[:3]
            firsts[order[0]] = firsts.get(order[0], 0) + 1
        rows.append(dict(profile=name, **{f"w_{k}": v for k, v in w.items()},
                         top1=t1, top3=t3, n=len(cases),
                         first_ranked=";".join(f"{m}:{k}" for m, k in
                                               sorted(firsts.items(), key=lambda kv: -kv[1]))))
        print(f"{name:15s} top-1 {t1}/{len(cases)}  top-3 {t3}/{len(cases)}  {rows[-1]['first_ranked']}")
    with open('weight_profiles_results.csv', 'w', newline='', encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)


if __name__ == '__main__':
    main()
