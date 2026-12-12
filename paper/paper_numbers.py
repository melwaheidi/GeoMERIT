"""
paper_numbers.py
================
Prints the numbers quoted in the software paper for the illustrative examples
(rankings, gaps, rank frequencies, weight profiles and run time), so that each
can be checked against the code.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from geomerit import GeophysicalMethodSelector

from make_paper_figures import EXAMPLE_1, EXAMPLE_2, LONG_ERT

sel = GeophysicalMethodSelector()


def show(title, p, ov=None, s=sel):
    rows = s.score_breakdown(p, overrides=ov)
    print(f"\n{title}")
    for r in rows[:5]:
        print(f"  {r['rank']} {r['display_name']:20s} {r['score']:6.1f}  gap {r['gap_to_top']:5.1f}  "
              f"P {r['w_physical_contrast']:5.1f} Q {r['w_data_quality']:5.1f} "
              f"C {r['w_cost']:5.1f} T {r['w_effort']:5.1f}")
    return rows


def freq(p, ov=None):
    for r in sel.rank_frequency(p, overrides=ov)[:4]:
        print(f"    {r['display_name']:20s} rank 1 {r['freq_rank1']:.2f}  top 3 {r['freq_top3']:.2f}")


r1 = show("Example 1", EXAMPLE_1)
freq(EXAMPLE_1)
for lab, p in (("resolution 0.6", dict(EXAMPLE_1, required_resolution=0.6)),
               ("high budget", dict(EXAMPLE_1, budget="high")),
               ("resolution 0.6, high budget, relaxed time",
                dict(EXAMPLE_1, required_resolution=0.6, budget="high", time_constraint="relaxed"))):
    rows = sel.score_breakdown(p)
    print(f"  gap first-second with {lab}: {rows[0]['display_name']} - {rows[1]['display_name']} "
          f"= {rows[1]['gap_to_top']:.1f}")
show("Example 2", EXAMPLE_2)
freq(EXAMPLE_2)
show("Example 2 with long ERT array", EXAMPLE_2, LONG_ERT)
freq(EXAMPLE_2, LONG_ERT)
for prof in ("budget_limited", "time_limited", "equal"):
    show(f"Example 1, profile {prof}", EXAMPLE_1, s=sel.with_weights(prof))

t0 = time.perf_counter()
for _ in range(2000):
    sel.rank_methods(EXAMPLE_1)
t1 = time.perf_counter()
sel.rank_frequency(EXAMPLE_1, n=2000)
t2 = time.perf_counter()
print(f"\nOne ranking: {1000*(t1-t0)/2000:.3f} ms; rank_frequency with 2000 draws: {t2-t1:.2f} s")
