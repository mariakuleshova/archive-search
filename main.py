import argparse
import json
from collections.abc import Iterator
from pathlib import Path

from src.database import connect
from src.service import Archive, ArchiveService


def read_archives(path: Path) -> Iterator[Archive]:
    """Прочитать архивы из JSON или JSONL"""
    with path.open(encoding="utf-8-sig") as file:
        if path.suffix.lower() == ".jsonl":
            for line in file:
                if line.strip():
                    yield json.loads(line)
        else:
            payload = json.load(file)

            if isinstance(payload, dict):
                yield payload
            elif isinstance(payload, list):
                yield from payload
            else:
                raise ValueError("Некорректный формат JSON")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Nested archive search"
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Path to JSON or JSONL input file",
    )

    args = parser.parse_args()

    with connect() as conn:
        service = ArchiveService(conn)

        for archive in read_archives(args.input):
            matches = service.add_archive(archive)

            print(json.dumps({
                "id": archive["id"],
                "matches": matches,
            }, ensure_ascii=False))


if __name__ == "__main__":
    main()