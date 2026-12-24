from __future__ import annotations

import argparse
import json
import random
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.service import Archive


MAX_DEPTH = 3


def archive_id(index: int) -> str:
    """Сформировать идентификатор архива"""
    return f"arch_{index + 1:06d}"


def generate_base_files(
    index: int,
    seed: int,
) -> list[dict[str, str]]:
    """Сгенерировать собственные файлы архива"""
    rng = random.Random(f"{seed}:{index}")

    file_count = rng.randint(101, 120)
    files = []

    for file_index in range(file_count):
        depth = rng.randint(0, 3)

        directories = [
            f"d{rng.randint(0, 9):02d}"
            for _ in range(depth)
        ]

        filename = f"f{file_index:04d}.bin"
        path = "/".join(directories + [filename])

        md5 = f"{rng.getrandbits(128):032x}"

        files.append({
            "path": path,
            "md5": md5,
        })

    return files


def generate_archive_files(
    index: int,
    seed: int,
    parents: dict[int, int],
) -> list[dict[str, str]]:
    """Сгенерировать архив с учетом вложений"""
    files = generate_base_files(index, seed)

    if index in parents:
        parent_index = parents[index]

        embedded_files = generate_archive_files(
            parent_index,
            seed,
            parents,
        )

        for file in embedded_files:
            renamed_path = "/".join(
                f"r_{part}"
                for part in file["path"].split("/")
            )

            files.append({
                "path": f"embedded/{renamed_path}",
                "md5": file["md5"],
            })

    rng = random.Random(f"shuffle:{seed}:{index}")
    rng.shuffle(files)

    return files


def get_expected_matches(
    index: int,
    parents: dict[int, int],
) -> list[str]:
    """Получить ожидаемые ID вложенных архивов"""
    matches = []

    while index in parents:
        index = parents[index]
        matches.append(archive_id(index))

    return sorted(matches)


def generate_archives(
    count: int = 100_000,
    seed: int = 42,
) -> Iterator[tuple[Archive, list[str]]]:
    """Последовательно генерировать архивы"""
    if count < 1:
        raise ValueError("count должен быть положительным")

    rng = random.Random(seed)

    nested_count = count * 5 // 100

    nested_indices = set(
        rng.sample(range(1, count), k=nested_count)
    )

    parents: dict[int, int] = {}
    depths: dict[int, int] = {}

    regular_indices: list[int] = []
    eligible_nested: list[int] = []

    nested_seen = 0

    for index in range(count):
        if index in nested_indices:
            nested_seen += 1

            if eligible_nested and nested_seen % 4 == 0:
                source = rng.choice(eligible_nested)
            else:
                source = rng.choice(regular_indices)

            parents[index] = source

            depth = depths.get(source, 0) + 1
            depths[index] = depth

            if depth < MAX_DEPTH:
                eligible_nested.append(index)

        else:
            regular_indices.append(index)

        archive = {
            "id": archive_id(index),
            "files": generate_archive_files(
                index,
                seed,
                parents,
            ),
        }

        expected = get_expected_matches(index, parents)

        yield archive, expected


def write_dataset(
    output_dir: Path,
    count: int,
    seed: int,
) -> None:
    """Записать архивы и ожидаемые ответы в JSONL"""
    if count < 1:
        raise ValueError("count должен быть положительным")

    output_dir.mkdir(parents=True, exist_ok=True)

    archives_path = output_dir / "archives.jsonl"
    expected_path = output_dir / "expected.jsonl"

    nested_count = 0
    total_files = 0

    with (
        archives_path.open("w", encoding="utf-8") as archives_file,
        expected_path.open("w", encoding="utf-8") as expected_file,
    ):
        for position, (archive, expected) in enumerate(
            generate_archives(count, seed),
            start=1,
        ):
            archives_file.write(
                json.dumps(archive, separators=(",", ":")) + "\n"
            )

            expected_file.write(
                json.dumps({
                    "id": archive["id"],
                    "expected": expected,
                }) + "\n"
            )

            total_files += len(archive["files"])
            nested_count += bool(expected)

            if position % 10_000 == 0:
                print(f"Generated: {position:,}/{count:,}")

    print("\nGeneration completed")
    print(f"Archives: {count:,}")
    print(f"Nested archives: {nested_count:,}")
    print(f"Total files: {total_files:,}")
    print(f"Output directory: {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic archive datasets"
    )

    parser.add_argument("--count", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=42)

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/generated"),
    )

    args = parser.parse_args()

    write_dataset(
        output_dir=args.output_dir,
        count=args.count,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()