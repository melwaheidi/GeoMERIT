"""
geomerit.cli
============
Command-line interface to GeoMERIT. After installation run it as
"geomerit ..." or "python -m geomerit.cli ...".

Examples
--------
Rank methods for a saline coastal aquifer, using qualitative levels:

    geomerit --target groundwater --depth 40 \
        --conductivity conductive --noise rural --budget moderate \
        --time moderate --resolution high

Same scenario with a long ERT array that reaches 400 m, a rank-frequency check
and a CSV report:

    geomerit --target groundwater --depth 300 \
        --conductivity conductive --noise rural --budget moderate \
        --time moderate --override ERT:depth_max_m=400 \
        --frequency 2000 --out report.csv

Use --kb FOLDER to run with your own edited copy of the knowledge-base files.
"""
import argparse
import sys

from .selector import GeophysicalMethodSelector


def _num_or_text(v):
    try:
        return float(v)
    except ValueError:
        return v


def _parse_override(items):
    ov = {}
    for item in items or []:
        try:
            method, assign = item.split(":", 1)
            key, val = assign.split("=", 1)
            ov.setdefault(method, {})[key] = val if key == "cond_response" else float(val)
        except ValueError:
            sys.exit(f"Bad --override '{item}'. Use METHOD:key=value, e.g. ERT:depth_max_m=400")
    return ov


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rank near-surface geophysical methods for a target.")
    ap.add_argument("--target", required=True, help="target class, e.g. groundwater, void, archaeology")
    ap.add_argument("--depth", required=True, type=float, help="target depth (m)")
    ap.add_argument("--conductivity", required=True, help="mS/m, or resistive / moderate / conductive")
    ap.add_argument("--noise", required=True, help="noise index 0-100, or low / moderate / high")
    ap.add_argument("--budget", required=True, help="USD per km, or low / moderate / high")
    ap.add_argument("--time", required=True, help="days per km, or tight / moderate / relaxed")
    ap.add_argument("--resolution", default="0.6", help="resolution index 0-1, or moderate / high")
    ap.add_argument("--kb", default=None, help="folder with an edited knowledge base")
    ap.add_argument("--override", action="append", help="METHOD:key=value (repeatable)")
    ap.add_argument("--depth-floor", type=float, default=None,
                    help="lower limit of the depth factor beyond a method's maximum depth "
                         "(default 0.2; 0 gives no credit)")
    ap.add_argument("--weights", default=None,
                    help="weight profile name (e.g. physics_led, budget_limited, time_limited, equal)")
    ap.add_argument("--frequency", type=int, default=0,
                    help="number of perturbed draws for a rank-frequency check")
    ap.add_argument("--out", default=None, help="write the score breakdown to this CSV file")
    a = ap.parse_args(argv)

    try:
        kw = {} if a.depth_floor is None else {"depth_floor": a.depth_floor}
        sel = GeophysicalMethodSelector(kb_dir=a.kb, weights=a.weights, **kw)
    except ValueError as e:
        sys.exit(f"Error: {e}")
    p = dict(target=a.target, target_depth=a.depth,
             conductivity=_num_or_text(a.conductivity), noise_level=_num_or_text(a.noise),
             budget=_num_or_text(a.budget), time_constraint=_num_or_text(a.time),
             required_resolution=_num_or_text(a.resolution))
    ov = _parse_override(a.override)
    try:
        rows = sel.score_breakdown(p, overrides=ov)
    except ValueError as e:
        sys.exit(f"Error: {e}")

    print(f"\nGeoMERIT ranking for target '{a.target}' at {a.depth:g} m")
    print("Scores are relative within this scenario; there is no pass mark.\n")
    print(f"{'Rank':>4}  {'Method':<20} {'Score':>6} {'Gap':>6} | "
          f"{'Contrast':>8} {'Quality':>8} {'Cost':>6} {'Time':>6}")
    for r in rows:
        print(f"{r['rank']:>4}  {r['display_name']:<20} {r['score']:6.1f} {r['gap_to_top']:6.1f} | "
              f"{r['w_physical_contrast']:8.1f} {r['w_data_quality']:8.1f} "
              f"{r['w_cost']:6.1f} {r['w_effort']:6.1f}"
              + ("  *" if r["low_contrast"] else "") + ("  +" if r["beyond_depth"] else ""))
    if any(r["low_contrast"] for r in rows):
        print("  * contrast for this target is low; the method may not detect it")
    if any(r["beyond_depth"] for r in rows):
        print("  + target lies beyond the maximum depth of the method in its stated configuration")

    if a.frequency:
        freq = sel.rank_frequency(p, n=a.frequency, overrides=ov)
        print(f"\nRank frequencies over {a.frequency} draws under the stated perturbation bands:")
        for r in freq:
            if r["freq_top3"] > 0:
                print(f"  {r['display_name']:<20} rank 1: {r['freq_rank1']:.2f}   "
                      f"top 3: {r['freq_top3']:.2f}")

    if a.out:
        sel.write_report(rows, a.out)
        print(f"\nBreakdown written to {a.out}")


if __name__ == "__main__":
    main()
