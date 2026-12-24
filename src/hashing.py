from dataclasses import dataclass
from hashlib import sha256

from src.tree import Directory, File


@dataclass(frozen=True, slots=True)
class TreeHashes:
    root_hash: bytes
    directory_hashes: frozenset[bytes]


def hash_file(file: File) -> bytes:
    """Вычислить хеш узла файла"""
    return sha256(
        b"F" + bytes.fromhex(file.md5)
    ).digest()


def hash_tree(root: Directory) -> TreeHashes:
    """Вычислить хеши всех каталогов дерева"""
    stack = [root]
    directories = []

    # Обход дерева сверху вниз
    while stack:
        directory = stack.pop()
        directories.append(directory)

        for child in directory.children.values():
            if isinstance(child, Directory):
                stack.append(child)

    hashes_by_id: dict[int, bytes] = {}
    directory_hashes: set[bytes] = set()

    # Вычисление хешей снизу вверх
    for directory in reversed(directories):
        child_hashes = []

        for child in directory.children.values():
            if isinstance(child, File):
                child_hashes.append(hash_file(child))
            else:
                child_hashes.append(
                    hashes_by_id[id(child)]
                )

        digest = sha256(
            b"D" + b"".join(sorted(child_hashes))
        ).digest()

        hashes_by_id[id(directory)] = digest
        directory_hashes.add(digest)

    return TreeHashes(
        root_hash=hashes_by_id[id(root)],
        directory_hashes=frozenset(directory_hashes),
    )