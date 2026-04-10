"""Batch evaluation harness for Sophon agents.

Runs an agent on ALL files in a dataset directory, collects results,
runs evaluators, and outputs a structured CSV report.

Usage:
    python -m eval.harness --agent debt_structure --workers 3
    python -m eval.harness --agent debt_structure --no-critic
    python -m eval.harness --all
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import pandas as pd

from eval.evaluators import run_completeness_check, run_critic_eval
from eval.runner import run_agent_isolated


def evaluate_agent(
    agent_name: str,
    dataset_dir: str | None = None,
    output_dir: str = "eval/results",
    max_workers: int = 3,
    run_critic: bool = True,
) -> pd.DataFrame:
    """Run agent on all files in dataset_dir. Returns results DataFrame.

    Args:
        agent_name: Agent to evaluate.
        dataset_dir: Path to dataset. Defaults to eval/datasets/{agent_name}/
        output_dir: Where to save result CSVs.
        max_workers: Parallel execution threads (mind API rate limits).
        run_critic: Whether to run LLM-as-judge. Set False for faster error-only checks.
    """
    if dataset_dir is None:
        dataset_dir = f"eval/datasets/{agent_name}"

    dataset_path = Path(dataset_dir)
    if not dataset_path.exists():
        print(f"✗ Dataset directory not found: {dataset_dir}", file=sys.stderr)
        print(f"  Create it and add 10+ test files.", file=sys.stderr)
        sys.exit(1)

    files = sorted(
        f for f in dataset_path.iterdir() if f.is_file() and f.name != "README.md"
    )

    if len(files) == 0:
        print(f"✗ No test files in {dataset_dir}", file=sys.stderr)
        sys.exit(1)
    if len(files) < 10:
        print(f"⚠ Only {len(files)} test files. Recommended minimum: 10.")

    results: list[dict] = []

    def process_one(file_path: Path) -> dict:
        start = time.time()
        try:
            output = run_agent_isolated(agent_name, str(file_path))
            elapsed = time.time() - start

            critic_result = None
            completeness = None
            if run_critic:
                critic_result = run_critic_eval(output, agent_name)
                completeness = run_completeness_check(output, agent_name)

            return {
                "input_file": file_path.name,
                "status": "success",
                "output_preview": json.dumps(output, default=str)[:500],
                "output_full": json.dumps(output, default=str, ensure_ascii=False),
                "critic_verdict": critic_result["verdict"] if critic_result else None,
                "critic_feedback": critic_result["feedback"] if critic_result else None,
                "completeness_score": completeness,
                "elapsed_seconds": round(elapsed, 1),
                "error": None,
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            return {
                "input_file": file_path.name,
                "status": "error",
                "output_preview": None,
                "output_full": None,
                "critic_verdict": "ERROR",
                "critic_feedback": None,
                "completeness_score": 0.0,
                "elapsed_seconds": round(time.time() - start, 1),
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
            }

    # Run in parallel
    mode = "with critic" if run_critic else "errors only"
    print(f"\nRunning {agent_name} on {len(files)} files ({max_workers} workers, {mode})...\n")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_one, f): f for f in files}
        for i, future in enumerate(as_completed(futures), 1):
            r = future.result()
            icon = "✓" if r["status"] == "success" else "✗"
            verdict = f" [{r['critic_verdict']}]" if r.get("critic_verdict") else ""
            print(f"  [{i}/{len(files)}] {icon} {r['input_file']} ({r['elapsed_seconds']}s){verdict}")
            results.append(r)

    # Build DataFrame
    df = pd.DataFrame(results)

    # Save
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    output_path = Path(output_dir) / f"{agent_name}_{timestamp}.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    # Print summary
    _print_summary(df, agent_name, output_path)
    return df


def _print_summary(df: pd.DataFrame, agent_name: str, output_path: Path) -> None:
    total = len(df)
    success = len(df[df["status"] == "success"])
    errors = len(df[df["status"] == "error"])
    approved = len(df[df["critic_verdict"] == "APPROVED"])
    avg_time = df["elapsed_seconds"].mean()

    print(f"\n{'='*60}")
    print(f"  EVAL: {agent_name}")
    print(f"{'='*60}")
    print(f"  Files tested:     {total}")
    print(f"  Successful runs:  {success}")
    print(f"  Errors:           {errors}")

    if success > 0:
        pct = approved / success * 100
        bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
        print(f"  Critic APPROVED:  {approved}/{success} ({pct:.0f}%) [{bar}]")

    print(f"  Avg latency:      {avg_time:.1f}s")
    print(f"  Saved to:         {output_path}")

    # Show errors
    if errors > 0:
        print(f"\n  ERRORS ({errors}):")
        for _, row in df[df["status"] == "error"].iterrows():
            print(f"    ✗ {row['input_file']}: {str(row['error'])[:120]}")

    # Show critic rejections
    failures = df[(df["status"] == "success") & (df["critic_verdict"] != "APPROVED")]
    if len(failures) > 0:
        print(f"\n  REJECTIONS ({len(failures)}):")
        for _, row in failures.iterrows():
            fb = str(row.get("critic_feedback") or "")[:120]
            print(f"    ✗ {row['input_file']}: {fb}")

    print(f"{'='*60}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch evaluate Sophon agents.")
    parser.add_argument("--agent", help="Agent name (e.g., debt_structure)")
    parser.add_argument("--dataset", help="Dataset directory (default: eval/datasets/{agent}/)")
    parser.add_argument("--workers", type=int, default=3, help="Parallel workers (default: 3)")
    parser.add_argument("--no-critic", action="store_true", help="Skip LLM-as-judge (faster)")
    parser.add_argument("--all", action="store_true", help="Run all agents")
    parser.add_argument("--output", default="eval/results", help="Output directory")
    args = parser.parse_args()

    if args.all:
        from sophon.agents import AGENT_REGISTRY

        for name in AGENT_REGISTRY:
            dataset = f"eval/datasets/{name}"
            if Path(dataset).exists():
                evaluate_agent(name, dataset, args.output, args.workers, not args.no_critic)
            else:
                print(f"⚠ Skipping {name}: no dataset at {dataset}")
    elif args.agent:
        evaluate_agent(args.agent, args.dataset, args.output, args.workers, not args.no_critic)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
