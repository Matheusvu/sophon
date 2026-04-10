"""Compare two evaluation runs side by side.

Shows approval rate delta, per-file status changes, and latency comparison.

Usage:
    python -m eval.compare eval/results/debt_structure_v1.csv eval/results/debt_structure_v2.csv
"""

from __future__ import annotations

import argparse
import sys

import pandas as pd


def compare_runs(csv_a: str, csv_b: str) -> pd.DataFrame:
    """Compare two eval result CSVs and print analysis.

    Returns the merged DataFrame for further inspection.
    """
    a = pd.read_csv(csv_a)
    b = pd.read_csv(csv_b)

    # Merge on input_file
    merged = a.merge(b, on="input_file", suffixes=("_v1", "_v2"))

    if len(merged) == 0:
        print("✗ No matching files between the two runs.", file=sys.stderr)
        print(f"  v1 files: {list(a['input_file'])}", file=sys.stderr)
        print(f"  v2 files: {list(b['input_file'])}", file=sys.stderr)
        sys.exit(1)

    total = len(merged)
    app_v1 = (merged["critic_verdict_v1"] == "APPROVED").sum()
    app_v2 = (merged["critic_verdict_v2"] == "APPROVED").sum()
    delta = app_v2 - app_v1

    if delta > 0:
        direction = "▲ IMPROVED"
    elif delta < 0:
        direction = "▼ REGRESSED"
    else:
        direction = "= UNCHANGED"

    print(f"\n{'='*60}")
    print(f"  COMPARISON")
    print(f"  v1: {csv_a}")
    print(f"  v2: {csv_b}")
    print(f"{'='*60}")
    print(f"  Matched files:    {total}")
    print(f"  Approval v1:      {app_v1}/{total} ({app_v1/total*100:.0f}%)")
    print(f"  Approval v2:      {app_v2}/{total} ({app_v2/total*100:.0f}%)")
    print(f"  Delta:            {delta:+d} {direction}")

    # Per-file changes
    changed = merged[merged["critic_verdict_v1"] != merged["critic_verdict_v2"]]
    if len(changed) > 0:
        print(f"\n  STATUS CHANGES ({len(changed)}):")
        for _, row in changed.iterrows():
            v1 = row["critic_verdict_v1"]
            v2 = row["critic_verdict_v2"]
            icon = "▲" if v2 == "APPROVED" else "▼"
            print(f"    {icon} {row['input_file']}: {v1} → {v2}")

    # Files only in one run
    only_v1 = set(a["input_file"]) - set(b["input_file"])
    only_v2 = set(b["input_file"]) - set(a["input_file"])
    if only_v1:
        print(f"\n  Only in v1: {', '.join(sorted(only_v1))}")
    if only_v2:
        print(f"\n  Only in v2: {', '.join(sorted(only_v2))}")

    # Latency
    if "elapsed_seconds_v1" in merged.columns:
        avg_v1 = merged["elapsed_seconds_v1"].mean()
        avg_v2 = merged["elapsed_seconds_v2"].mean()
        print(f"\n  Avg latency:      {avg_v1:.1f}s → {avg_v2:.1f}s")

    # Completeness
    if "completeness_score_v1" in merged.columns:
        comp_v1 = merged["completeness_score_v1"].mean()
        comp_v2 = merged["completeness_score_v2"].mean()
        print(f"  Avg completeness: {comp_v1:.2f} → {comp_v2:.2f}")

    print(f"{'='*60}\n")
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two Sophon eval runs.")
    parser.add_argument("csv_a", help="Path to first (older) results CSV")
    parser.add_argument("csv_b", help="Path to second (newer) results CSV")
    args = parser.parse_args()

    compare_runs(args.csv_a, args.csv_b)


if __name__ == "__main__":
    main()
