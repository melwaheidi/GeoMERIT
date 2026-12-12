"""
reproduce.py
============
Regenerates every result table and figure for GeoMERIT from the default
knowledge base (src/geomerit/kb) and the published benchmark cases
(benchmark/benchmark_cases.csv). Stochastic steps use fixed seeds.

Run from the repository root:  python reproduce.py
"""
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ("Unit tests",                                   "tests/test_geomerit.py"),
    ("Benchmark and resolution-only baseline",       "benchmark/run_benchmark.py"),
    ("Sensitivity to the encoded inputs (seeded)",   "benchmark/run_benchmark_robustness.py"),
    ("Bootstrap intervals, kappa and chance adjustment", "benchmark/run_benchmark_statistics.py"),
    ("Weight sensitivity (seeded)",                  "benchmark/run_weight_sensitivity.py"),
    ("Entropy weight comparison",                    "benchmark/run_weight_derivation.py"),
    ("Named weight profiles",                        "benchmark/run_weight_profiles.py"),
    ("Classification of stable disagreements",       "benchmark/failure_analysis.py"),
    ("Benchmark figures",                            "benchmark/make_figures.py"),
    ("Weight sensitivity figure",                    "benchmark/make_weight_figure.py"),
    ("Disagreement classification figure",           "benchmark/make_extra_figures.py"),
    ("Paper figures",                                "paper/make_paper_figures.py"),
    ("Numbers quoted for the illustrative examples", "paper/paper_numbers.py"),
]


def main():
    for title, script in STEPS:
        print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)
        path = os.path.join(ROOT, script)
        os.chdir(os.path.dirname(path))
        sys.path.insert(0, os.path.dirname(path))
        sys.argv = [path]
        runpy.run_path(path, run_name="__main__")
        sys.path.pop(0)
    os.chdir(ROOT)
    print("\nAll results, tables and figures regenerated.")


if __name__ == "__main__":
    main()
