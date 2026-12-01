"""CLI entrypoint for MOOL (मूल) pipeline commands."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from mool_pipeline.alerts.detector import detect_cluster_alerts
from mool_pipeline.bench.runner import run_benchmark
from mool_pipeline.digest.generator import DigestIssue, render_weekly_digest
from mool_pipeline.eval.harness import run_evaluation
from mool_pipeline.ingest.loader import ingest_file
from mool_pipeline.layer1.repeats import Layer1Record, detect_repeats, load_asset_rules
from mool_pipeline.layer2.clustering import cluster_department_records
from mool_pipeline.layer2.embeddings import get_embedder
from mool_pipeline.layer3.engine import score_cluster_hypotheses
from mool_pipeline.privacy.redactor import PiiRedactor
from mool_pipeline.synthetic.generator import generate_synthetic_dataset
from mool_pipeline.tune.proposer import FeedbackStats, propose_threshold_diff


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for mool-pipeline."""
    parser = argparse.ArgumentParser(
        prog="mool-pipeline",
        description="MOOL analytics pipeline CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    seed_parser = subparsers.add_parser("seed", help="Generate synthetic grievance dataset")
    seed_parser.add_argument("--rows", type=int, default=30000)
    seed_parser.add_argument("--seed", type=int, default=42)

    subparsers.add_parser("nightly", help="Run incremental nightly pipeline")

    eval_parser = subparsers.add_parser("eval", help="Run evaluation harness")
    eval_parser.add_argument("--out", type=str, default="../docs/eval-report.md")

    bench_parser = subparsers.add_parser("bench", help="Run performance benchmark")
    bench_parser.add_argument("--rows", type=int, default=100000)
    bench_parser.add_argument("--out", type=str, default="../docs/perf-report.md")

    subparsers.add_parser("tune", help="Propose human-approved threshold diff")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Dispatch mool-pipeline subcommands."""
    parser = build_parser()
    args = parser.parse_args(argv)
    root = _repo_root()

    if args.command == "seed":
        data_path, gt_path = generate_synthetic_dataset(
            root / "data", rows=args.rows, seed=args.seed
        )
        print(f"Generated synthetic dataset: {data_path} (ground truth: {gt_path})")
        return 0

    if args.command == "nightly":
        data_path = root / "data" / "synthetic_grievances.parquet"
        if not data_path.exists():
            data_path, _ = generate_synthetic_dataset(root / "data", rows=3000, seed=42)
        salt = os.environ.get("MOOL_PII_SALT", "local-dev-salt")
        records, dq = ingest_file(
            data_path,
            root / "config" / "column_mapping.yaml",
            root / "config" / "thresholds.yaml",
            pii_salt=salt,
            redactor=PiiRedactor(),
        )
        rules = load_asset_rules(root / "config" / "asset_patterns.yaml")
        l1 = detect_repeats(records, rules)
        backend = os.environ.get("MOOL_EMBEDDER_BACKEND", "hashing")
        embedder = get_embedder(backend=backend)
        by_dept: dict[str, list[Layer1Record]] = {}
        for rec in l1:
            by_dept.setdefault(rec.grievance.department, []).append(rec)

        ref_now = datetime(2026, 12, 1, tzinfo=UTC)
        for dept, dept_recs in by_dept.items():
            embs = embedder.encode([r.grievance.description_redacted for r in dept_recs])
            clusters = cluster_department_records(dept, dept_recs, embs, min_cluster_size=10)
            rec_map = {r.grievance.complaint_id: r for r in dept_recs}
            digest_items: list[DigestIssue] = []
            for clu in clusters[:5]:
                members = [rec_map[c] for c in clu.member_ids if c in rec_map]
                hyps = score_cluster_hypotheses(
                    clu,
                    members,
                    root / "config" / "taxonomy.yaml",
                    root / "config" / "playbooks.yaml",
                    reference_now=ref_now,
                )
                detect_cluster_alerts(clu, members)
                if hyps:
                    top = hyps[0]
                    digest_items.append(
                        DigestIssue(
                            cluster_id=clu.cluster_id,
                            title_en=clu.label_en,
                            title_hi=clu.label_hi,
                            district=clu.district,
                            complaint_count=clu.complaint_count,
                            repeat_pct=round(clu.repeat_rate * 100.0, 1),
                            hypothesis_en=top.label_en,
                            hypothesis_hi=top.label_hi,
                            action_en=top.recommended_action_en,
                            action_hi=top.recommended_action_hi,
                            cited_ids=top.cited_complaint_ids[:3],
                        )
                    )
            for lang in ("en", "hi"):
                render_weekly_digest(dept, digest_items, root / "out" / "digests", lang=lang)
        print(f"Nightly complete: {dq.valid_rows} valid rows processed, digests in out/digests/")
        return 0

    if args.command == "eval":
        metrics = run_evaluation(
            repo_root=root,
            work_dir=root / "data",
            out_report=Path(args.out).resolve(),
            rows=3000,
            use_hashing_embedder=True,
        )
        print(
            f"Eval complete: macro_f1={metrics.taxonomy_macro_f1}, "
            f"recall={metrics.planted_pattern_recall}"
        )
        return 0

    if args.command == "bench":
        res = run_benchmark(repo_root=root, out_report=Path(args.out).resolve(), rows=args.rows)
        print(f"Bench complete: {res.total_nightly_sec}s for {res.rows} rows")
        return 0

    if args.command == "tune":
        diff = propose_threshold_diff(
            root / "config" / "thresholds.yaml",
            FeedbackStats(accepted=4, rejected=6, edited=0),
        )
        print(diff or "No threshold changes proposed.")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
