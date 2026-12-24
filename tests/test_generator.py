import json

from src.generator import generate_archives, write_dataset
from src.hashing import hash_tree
from src.tree import build_tree


def test_generator_properties():
    records = list(generate_archives(count=100, seed=42))

    assert len(records) == 100

    assert len({
        archive["id"]
        for archive, _ in records
    }) == 100

    assert all(
        len(archive["files"]) > 100
        for archive, _ in records
    )

    nested = [
        expected
        for _, expected in records
        if expected
    ]

    assert len(nested) == 5

    assert any(
        len(expected) > 1
        for expected in nested
    )


def test_reproducibility():
    first = list(generate_archives(count=100, seed=42))
    second = list(generate_archives(count=100, seed=42))

    assert first == second


def test_expected_matches():
    known_roots: dict[bytes, list[str]] = {}

    for archive, expected in generate_archives(
        count=200,
        seed=42,
    ):
        hashes = hash_tree(
            build_tree(archive["files"])
        )

        actual = sorted({
            matched_id
            for digest in hashes.directory_hashes
            for matched_id in known_roots.get(digest, [])
        })

        assert actual == expected, archive["id"]

        known_roots.setdefault(
            hashes.root_hash,
            [],
        ).append(archive["id"])


def test_jsonl_output(tmp_path):
    write_dataset(
        output_dir=tmp_path,
        count=40,
        seed=42,
    )

    archives = [
        json.loads(line)
        for line in (tmp_path / "archives.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]

    expected = [
        json.loads(line)
        for line in (tmp_path / "expected.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]

    assert len(archives) == 40
    assert len(expected) == 40

    assert [
        item["id"] for item in archives
    ] == [
        item["id"] for item in expected
    ]