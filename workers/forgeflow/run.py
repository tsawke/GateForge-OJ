from __future__ import annotations

import argparse
import json
from pathlib import Path

from workers.forgeflow.pipeline import PipelineOptions, run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the GateForge Stage 0 worker pipeline")
    parser.add_argument("--submission", required=True, type=Path, help="Student zip submission")
    parser.add_argument("--problem", required=True, type=Path, help="Problem directory")
    parser.add_argument("--board", required=True, type=Path, help="Board profile directory")
    parser.add_argument("--mode", required=True, choices=["dry-run", "real"], help="Execution mode")
    parser.add_argument("--storage-root", default=Path("storage/submissions"), type=Path)
    parser.add_argument("--submission-id", default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = run_pipeline(
        PipelineOptions(
            submission=args.submission,
            problem_dir=args.problem,
            board_dir=args.board,
            mode=args.mode,
            storage_root=args.storage_root,
            submission_id=args.submission_id,
        )
    )
    print(
        json.dumps(
            {
                "submission_id": result.submission_id,
                "verdict": result.verdict,
                "run_root": str(result.run_root),
                "failed_stage": result.failed_stage,
                "message": result.message,
            },
            indent=2,
            ensure_ascii=True,
        )
    )
    return 0 if result.verdict == "ACCEPTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
