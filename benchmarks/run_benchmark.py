import argparse
import json
import math
from pathlib import Path
from statistics import fmean
from time import perf_counter, perf_counter_ns

from src.database import connect
from src.service import ArchiveService


def percentile(values: list[float], p: float) -> float:
    """Рассчитать процентиль методом nearest rank"""
    ordered = sorted(values)

    index = math.ceil(p / 100 * len(ordered)) - 1

    return ordered[max(0, index)]


def run_benchmark(
    dataset_dir: Path,
    report_path: Path,
    reset: bool = False,
) -> dict:
    archives_path = dataset_dir / "archives.jsonl"
    expected_path = dataset_dir / "expected.jsonl"

    if not archives_path.is_file():
        raise FileNotFoundError(archives_path)

    if not expected_path.is_file():
        raise FileNotFoundError(expected_path)

    latencies = []
    mismatch_examples = []

    processed = 0
    total_files = 0
    nested_archives = 0
    mismatches = 0

    tp = 0
    fp = 0
    fn = 0

    with connect() as conn:

        conn.execute(
            "CREATE SCHEMA IF NOT EXISTS archive_benchmark"
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS
                archive_benchmark.archives (
                    LIKE public.archives INCLUDING ALL
                )
            """
        )

        conn.execute(
            "SET search_path TO archive_benchmark, public"
        )

        if reset:
            conn.execute(
                "TRUNCATE TABLE archive_benchmark.archives"
            )

        initial_count = conn.execute(
            "SELECT COUNT(*) FROM archive_benchmark.archives"
        ).fetchone()[0]

        if initial_count:
            raise RuntimeError(
                "Benchmark-таблица не пуста. "
                "Для повторного запуска используй --reset."
            )

        service = ArchiveService(conn)

        started = perf_counter()

        with (
            archives_path.open(encoding="utf-8") as archives_file,
            expected_path.open(encoding="utf-8") as expected_file,
        ):
            for archive_line, expected_line in zip(
                archives_file,
                expected_file,
                strict=True,
            ):
                archive = json.loads(archive_line)
                expected_record = json.loads(expected_line)

                if archive["id"] != expected_record["id"]:
                    raise ValueError(
                        "Несовпадение ID в файлах данных"
                    )

                expected = expected_record["expected"]

                operation_started = perf_counter_ns()

                actual = service.add_archive(archive)

                latency_ms = (
                    perf_counter_ns() - operation_started
                ) / 1_000_000

                latencies.append(latency_ms)

                processed += 1
                total_files += len(archive["files"])
                nested_archives += bool(expected)

                expected_set = set(expected)
                actual_set = set(actual)

                tp += len(expected_set & actual_set)
                fp += len(actual_set - expected_set)
                fn += len(expected_set - actual_set)

                if actual != expected:
                    mismatches += 1

                    if len(mismatch_examples) < 10:
                        mismatch_examples.append({
                            "id": archive["id"],
                            "expected": expected,
                            "actual": actual,
                        })

                if processed % 1000 == 0:
                    elapsed = perf_counter() - started

                    print(
                        f"Processed: {processed:,} | "
                        f"Throughput: {processed / elapsed:.2f} "
                        f"archives/sec | "
                        f"Mismatches: {mismatches}"
                    )

        elapsed = perf_counter() - started

        if processed == 0:
            raise ValueError("Набор данных пуст")

        conn.execute(
            "ANALYZE archive_benchmark.archives"
        )

        stored_count = conn.execute(
            "SELECT COUNT(*) FROM archive_benchmark.archives"
        ).fetchone()[0]

        if stored_count != processed:
            raise RuntimeError(
                "Число сохранённых архивов не совпадает "
                "с числом обработанных"
            )

        storage = conn.execute(
            """
            SELECT
                pg_total_relation_size(
                    'archive_benchmark.archives'
                ),
                pg_indexes_size(
                    'archive_benchmark.archives'
                )
            """
        ).fetchone()

    report = {
        "dataset": str(dataset_dir),
        "archives_processed": processed,
        "archives_stored": stored_count,
        "files_processed": total_files,
        "nested_archives": nested_archives,

        "total_time_sec": round(elapsed, 3),
        "throughput_archives_sec": round(
            processed / elapsed, 2
        ),

        "latency_ms": {
            "mean": round(fmean(latencies), 3),
            "min": round(min(latencies), 3),
            "p50": round(percentile(latencies, 50), 3),
            "p95": round(percentile(latencies, 95), 3),
            "p99": round(percentile(latencies, 99), 3),
            "max": round(max(latencies), 3),
        },

        "quality": {
            "exact_match_rate_pct": round(
                (processed - mismatches) / processed * 100,
                4,
            ),
            "mismatches": mismatches,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": round(tp / (tp + fp), 6)
            if tp + fp else None,
            "recall": round(tp / (tp + fn), 6)
            if tp + fn else None,
            "mismatch_examples": mismatch_examples,
        },

        "storage": {
            "total_bytes": storage[0],
            "indexes_bytes": storage[1],
            "total_mib": round(storage[0] / 1024**2, 2),
            "indexes_mib": round(storage[1] / 1024**2, 2),
        },
    }

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nBENCHMARK RESULTS")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nReport saved: {report_path}")

    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark archive search"
    )

    parser.add_argument(
        "--dataset-dir",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--report",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear only the benchmark table before running",
    )

    args = parser.parse_args()

    report = run_benchmark(
        dataset_dir=args.dataset_dir,
        report_path=args.report,
        reset=args.reset,
    )

    if report["quality"]["mismatches"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()