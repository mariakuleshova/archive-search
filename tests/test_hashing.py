from src.hashing import hash_tree
from src.tree import build_tree


def fingerprint(files):
    return hash_tree(build_tree(files))


def test_ignore_names_and_order():
    first = fingerprint([
        {"path": "d1/f1.bin", "md5": "a" * 32},
        {"path": "d1/f2.bin", "md5": "b" * 32},
    ])

    second = fingerprint([
        {"path": "folder/test.txt", "md5": "b" * 32},
        {"path": "folder/data.exe", "md5": "a" * 32},
    ])

    assert first.root_hash == second.root_hash


def test_different_structure():
    first = fingerprint([
        {"path": "d1/f1.bin", "md5": "a" * 32},
        {"path": "d1/f2.bin", "md5": "b" * 32},
    ])

    second = fingerprint([
        {"path": "d1/f1.bin", "md5": "a" * 32},
        {"path": "d2/f2.bin", "md5": "b" * 32},
    ])

    assert first.root_hash != second.root_hash


def test_different_content():
    first = fingerprint([
        {"path": "f1.bin", "md5": "a" * 32},
    ])

    second = fingerprint([
        {"path": "f1.bin", "md5": "b" * 32},
    ])

    assert first.root_hash != second.root_hash


def test_duplicate_md5_multiplicity():
    first = fingerprint([
        {"path": "f1.bin", "md5": "a" * 32},
    ])

    second = fingerprint([
        {"path": "f1.bin", "md5": "a" * 32},
        {"path": "f2.bin", "md5": "a" * 32},
    ])

    assert first.root_hash != second.root_hash


def test_nested_archive():
    inner = fingerprint([
        {"path": "f1.bin", "md5": "a" * 32},
    ])

    outer = fingerprint([
        {"path": "d1/d2/renamed.txt", "md5": "a" * 32},
        {"path": "another.bin", "md5": "b" * 32},
    ])

    assert inner.root_hash in outer.directory_hashes


def test_extra_file_prevents_match():
    first = fingerprint([
        {"path": "f1.bin", "md5": "a" * 32},
    ])

    second = fingerprint([
        {"path": "d1/f1.bin", "md5": "a" * 32},
        {"path": "d1/f2.bin", "md5": "b" * 32},
    ])

    assert first.root_hash not in second.directory_hashes


def test_root_hash_in_directory_hashes():
    result = fingerprint([
        {"path": "file.bin", "md5": "a" * 32},
    ])

    assert result.root_hash in result.directory_hashes
    assert len(result.root_hash) == 32


def test_deep_nesting():
    path = "/".join(["folder"] * 1100 + ["file.bin"])

    result = fingerprint([
        {"path": path, "md5": "a" * 32},
    ])

    assert len(result.directory_hashes) == 1101