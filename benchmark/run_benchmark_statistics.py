"""
run_benchmark_statistics.py
===========================
Uncertainty and chance correction for the benchmark agreement.

  Hit rates          top-1 and top-3 hit rates with 95 % percentile bootstrap
                     confidence intervals (cases resampled with replacement).
  Cohen's kappa      top-1 only: the first-ranked method and the deployed
                     method are treated as two categorical ratings of each
                     case. kappa = (po - pe) / (1 - pe), with po the observed
                     agreement and pe = sum_k (n_pred,k n_dep,k) / n^2 from the
                     marginal totals of the confusion matrix. Bootstrap CI as
                     above. The confusion matrix is written to
                     benchmark_confusion_top1.csv.
  Chance-adjusted    (h - h0) / (1 - h0), with h0 the hit rate of a uniform
  hit rate           random choice among the nine methods (1/9 for top-1,
                     3/9 for top-3). This is a simple reference, not kappa.

Classifier metrics (ROC, F1) are not used: GeoMERIT returns a ranking, and
the deployed method is not a labelled correct answer.

Deterministic under a fixed seed. Outputs: benchmark_statistics.csv,
benchmark_confusion_top1.csv
"""
import csv
from collections import Counter

import numpy as np

SEED = 20260701
N_BOOT = 10000
N_METHODS = 9


def b(x):
    return str(x).strip().lower() == 'true'


def cohens_kappa(a, b_):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b_)) / n
    ca, cb = Counter(a), Counter(b_)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return float('nan') if pe == 1 else (po - pe) / (1 - pe)


def chance_adjusted(h, h0):
    return (h - h0) / (1 - h0)


def main():
    rows = list(csv.DictReader(open('benchmark_results.csv', newline='', encoding='utf-8')))
    n = len(rows)
    rng = np.random.default_rng(SEED)
    pred = [r['top1'] for r in rows]
    dep = [r['deployed'] for r in rows]
    series = {
        'top1': np.array([b(r['top1_match']) for r in rows], float),
        'top3': np.array([b(r['top3_match']) for r in rows], float),
        'any_acquired_top1': np.array([b(r['any_acquired_top1']) for r in rows], float),
        'any_acquired_top3': np.array([b(r['any_acquired_top3']) for r in rows], float),
        'baseline_top1': np.array([b(r['top1_match_baseline']) for r in rows], float),
        'baseline_top3': np.array([b(r['top3_match_baseline']) for r in rows], float),
    }
    boots = {k: [] for k in series}
    kappas = []
    for _ in range(N_BOOT):
        idx = rng.integers(0, n, n)
        for k, v in series.items():
            boots[k].append(v[idx].mean())
        kappas.append(cohens_kappa([pred[i] for i in idx], [dep[i] for i in idx]))

    out = []
    print(f"N = {n} cases, {N_BOOT} bootstrap draws, seed {SEED}\n")
    for k, v in series.items():
        h = v.mean()
        lo, hi = np.percentile(boots[k], [2.5, 97.5])
        h0 = (3 if k.endswith('top3') else 1) / N_METHODS
        ca = chance_adjusted(h, h0)
        out.append([k, int(v.sum()), round(100 * h, 1), round(100 * lo, 1), round(100 * hi, 1),
                     round(ca, 3)])
        print(f"{k:20s} {int(v.sum()):2d}/{n}  {100*h:5.1f} %  95 % CI [{100*lo:5.1f}, {100*hi:5.1f}]"
              f"  chance-adjusted {ca:.3f}")
    cats = sorted(set(pred) | set(dep) | {'ERT', 'GPR', 'TEM', 'Induced_Polarization', 'Self_Potential',
                                          'Seismic_Refraction', 'Magnetometry', 'Gravity', 'Radiometric'})
    with open('benchmark_confusion_top1.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['first_ranked \\ deployed'] + cats + ['total'])
        for a in cats:
            row = [sum(1 for x, y in zip(pred, dep) if x == a and y == b) for b in cats]
            w.writerow([a] + row + [sum(row)])
        w.writerow(['total'] + [dep.count(b) for b in cats] + [n])
    po = sum(x == y for x, y in zip(pred, dep)) / n
    pe = sum(pred.count(k) * dep.count(k) for k in cats) / n ** 2
    print(f"\nObserved agreement po = {po:.3f}; expected agreement pe = {pe:.3f}")
    k1 = cohens_kappa(pred, dep)
    klo, khi = np.nanpercentile(kappas, [2.5, 97.5])
    print(f"\nCohen's kappa, top-1: {k1:.3f}  95 % CI [{klo:.3f}, {khi:.3f}]")

    with open('benchmark_statistics.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['metric', 'hits', 'rate_pct', 'ci_low_pct', 'ci_high_pct',
                    'chance_adjusted_hit_rate'])
        w.writerows(out)
        w.writerow(['cohens_kappa_top1', '', round(k1, 3), round(klo, 3), round(khi, 3), ''])
    print("\nwrote benchmark_statistics.csv")


if __name__ == '__main__':
    main()
