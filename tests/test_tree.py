import pytest

from src.tree import Directory, File, build_tree


def test_single_file():
    root = build_tree([
        {"path": "f1.bin", "md5": "a" * 32}
    ])

    assert isinstance(root.children["f1.bin"], File)
    assert root.children["f1.bin"].md5 == "a" * 32


def test_nested_directories():
    root = build_tree([
        {"path": "d1/d2/f1.bin", "md5": "a" * 32},
        {"path": "d1/f2.bin", "md5": "b" * 32},
    ])

    d1 = root.children["d1"]
    assert isinstance(d1, Directory)

    d2 = d1.children["d2"]
    assert isinstance(d2, Directory)

    assert d2.children["f1.bin"].md5 == "a" * 32
    assert d1.children["f2.bin"].md5 == "b" * 32


def test_empty_archive():
    root = build_tree([])

    assert root.children == {}


def test_duplicate_path():
    files = [
        {"path": "f1.bin", "md5": "a" * 32},
        {"path": "f1.bin", "md5": "b" * 32},
    ]

    with pytest.raises(ValueError):
        build_tree(files)


def test_invalid_md5():
    with pytest.raises(ValueError):
        build_tree([
            {"path": "f1.bin", "md5": "invalid"}
        ])


def test_file_directory_conflict():
    files = [
        {"path": "d1", "md5": "a" * 32},
        {"path": "d1/f1.bin", "md5": "b" * 32},
    ]

    with pytest.raises(ValueError):
        build_tree(files)