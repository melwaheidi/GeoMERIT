"""
run_benchmark.py
================
Retrospective consistency check of GeoMERIT against 22 published field cases.

For each case in benchmark_cases.csv the script ranks the nine methods and
records whether the method encoded as deployed in the source study is ranked
first (top-1) or within the first three (top-3). Because seven of the cases
acquired more than one knowledge-base method, it also records whether ANY
acquired method is ranked first or within the first three, which removes the
dependence on which single method was encoded as deployed.

The same scenarios are also ranked by a resolution-only baseline, in which the
target-specific contrast X(m,t) is replaced by each method's generic
resolution index. All other terms are unchanged. The baseline shows how much
of the agreement depends on the contrast matrix.

This is a check of consistency with documented practice, not a validation of
predictive skill: the deployed method is not proof that it was the best
choice, and most scenario inputs were assigned from qualitative descriptions
(see the provenance columns in benchmark_cases.csv).

Output: benchmark_results.csv
"""

import csv
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from geomerit import GeophysicalMethodSelector


def scenario(row):
    return dict(target=row['target_class'],
                target_depth=float(row['target_depth_m']),
                conductivity=float(row['conductivity_mS_per_m']),
                noise_level=float(row['noise_index']),
                budget=float(row['budget_usd']),
                time_constraint=float(row['time_constraint_d']),
                required_resolution=float(row['required_resolution']))


def rank_resolution_only(selector, p):
    """Rank with X(m,t) replaced by the generic resolution index of each method."""
    contrast = {m: selector.methods[m]['resolution'] for m in selector.methods}
    return selector.rank_methods(p, contrast=contrast)


def load_cases(path='benchmark_cases.csv'):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def main():
    selector = GeophysicalMethodSelector()
    cases = load_cases()
    results = []
    for row in cases:
        p = scenario(row)
        order = [m for m, _ in selector.rank_methods(p)]
        base = [m for m, _ in rank_resolution_only(selector, p)]
        dep = row['deployed_method']
        acquired = row['methods_acquired'].split(';')
        scores = dict(selector.rank_methods(p))
        results.append(dict(
            case_id=row['case_id'], target_class=row['target_class'], deployed=dep,
            methods_acquired=row['methods_acquired'],
            depth_status=row['depth_status'], ground_truth_type=row['ground_truth_type'],
            top1=order[0], second=order[1], third=order[2],
            top1_match=order[0] == dep, top3_match=dep in order[:3],
            rank_of_deployed=order.index(dep) + 1,
            any_acquired_top1=order[0] in acquired,
            any_acquired_top3=any(m in order[:3] for m in acquired),
            top1_baseline=base[0],
            top1_match_baseline=base[0] == dep, top3_match_baseline=dep in base[:3],
            score_top1=round(scores[order[0]], 2), score_deployed=round(scores[dep], 2),
        ))

    with open('benchmark_results.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    n = len(results)

    def count(key, sub=None):
        sub = results if sub is None else sub
        return sum(r[key] for r in sub)

    print(f"N = {n} benchmark cases\n")
    print(f"GeoMERIT, encoded deployed method:  top-1 {count('top1_match')}/{n}, "
          f"top-3 {count('top3_match')}/{n}")
    print(f"GeoMERIT, any acquired method:      top-1 {count('any_acquired_top1')}/{n}, "
          f"top-3 {count('any_acquired_top3')}/{n}")
    print(f"Resolution-only baseline:           top-1 {count('top1_match_baseline')}/{n}, "
          f"top-3 {count('top3_match_baseline')}/{n}")

    print("\nBy target class")
    for cls in ('groundwater', 'void', 'archaeology'):
        sub = [r for r in results if r['target_class'] == cls]
        print(f"  {cls:12s} n={len(sub):2d} top-1 {count('top1_match', sub)} "
              f"top-3 {count('top3_match', sub)}")
    print("\nBy depth status")
    for st in sorted({r['depth_status'] for r in results}):
        sub = [r for r in results if r['depth_status'] == st]
        print(f"  {st:45s} n={len(sub):2d} top-1 {count('top1_match', sub)} "
              f"top-3 {count('top3_match', sub)}")
    print("\nBy ground-truth type")
    for st in sorted({r['ground_truth_type'] for r in results}):
        sub = [r for r in results if r['ground_truth_type'] == st]
        print(f"  {st:45s} n={len(sub):2d} top-1 {count('top1_match', sub)} "
              f"top-3 {count('top3_match', sub)}")
    print("\nDistribution of first-ranked methods")
    from collections import Counter
    for m, k in Counter(r['top1'] for r in results).most_common():
        print(f"  {m:22s} {k}")
    print("\nCase by case")
    for r in results:
        flag = "match" if r['top1_match'] else f"deployed ranked {r['rank_of_deployed']}"
        print(f"  {r['case_id']} {r['target_class']:12s} deployed={r['deployed']:22s} "
              f"top1={r['top1']:22s} {flag}")


if __name__ == '__main__':
    main()
