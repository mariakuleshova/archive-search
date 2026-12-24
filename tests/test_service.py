import pytest
from psycopg.errors import UniqueViolation

from src.database import connect
from src.service import ArchiveService


@pytest.fixture
def service():
    with connect() as conn:
        conn.execute(
            """
            CREATE TEMP TABLE archives (
                LIKE public.archives INCLUDING ALL
            )
            """
        )

        yield ArchiveService(conn)


def make_archive(archive_id, *entries):
    return {
        "id": archive_id,
        "files": [
            {"path": path, "md5": marker * 32}
            for path, marker in entries
        ],
    }


def test_first_archive(service):
    archive = make_archive(
        "A",
        ("file.bin", "a"),
    )

    assert service.add_archive(archive) == []


def test_nested_archive(service):
    inner = make_archive(
        "A",
        ("file.bin", "a"),
    )

    outer = make_archive(
        "B",
        ("container/renamed.txt", "a"),
        ("other.bin", "b"),
    )

    assert service.add_archive(inner) == []
    assert service.add_archive(outer) == ["A"]


def test_recursive_nesting(service):
    first = make_archive(
        "A",
        ("file.bin", "a"),
    )

    second = make_archive(
        "B",
        ("d1/file.bin", "a"),
        ("extra.bin", "b"),
    )

    third = make_archive(
        "C",
        ("outer/inner/renamed.txt", "a"),
        ("outer/new.bin", "b"),
        ("another.bin", "c"),
    )

    assert service.add_archive(first) == []
    assert service.add_archive(second) == ["A"]
    assert service.add_archive(third) == ["A", "B"]


def test_reverse_direction(service):
    outer = make_archive(
        "B",
        ("container/file.bin", "a"),
        ("extra.bin", "b"),
    )

    inner = make_archive(
        "A",
        ("file.bin", "a"),
    )

    assert service.add_archive(outer) == []
    assert service.add_archive(inner) == []


def test_multiple_matching_archives(service):
    first = make_archive(
        "A",
        ("file.bin", "a"),
    )

    second = make_archive(
        "B",
        ("renamed.txt", "a"),
    )

    third = make_archive(
        "C",
        ("d1/file.bin", "a"),
        ("d2/file.bin", "a"),
    )

    assert service.add_archive(first) == []
    assert service.add_archive(second) == ["A"]
    assert service.add_archive(third) == ["A", "B"]


def test_structure_mismatch(service):
    first = make_archive(
        "A",
        ("d1/f1.bin", "a"),
        ("d1/f2.bin", "b"),
    )

    second = make_archive(
        "B",
        ("d1/f1.bin", "a"),
        ("d2/f2.bin", "b"),
    )

    assert service.add_archive(first) == []
    assert service.add_archive(second) == []


def test_duplicate_archive_id(service):
    first = make_archive(
        "A",
        ("file.bin", "a"),
    )

    duplicate = make_archive(
        "A",
        ("different.bin", "b"),
    )

    assert service.add_archive(first) == []

    with pytest.raises(UniqueViolation):
        service.add_archive(duplicate)

    outer = make_archive(
        "B",
        ("container/file.bin", "a"),
    )

    assert service.add_archive(outer) == ["A"]


def test_demo_fixture(service):
    from pathlib import Path
    from main import read_archives

    path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "demo.json"
    )

    expected = [
        [],
        [],
        ["demo_01"],
        ["demo_01", "demo_02", "demo_03"],
        [],
        ["demo_01"],
        ["demo_01"],
        [],
        [],
        [],
    ]

    archives = list(read_archives(path))

    assert len(archives) == 10

    for archive, matches in zip(
        archives, expected, strict=True
    ):
        assert service.add_archive(archive) == matches, archive["id"]