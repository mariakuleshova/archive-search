from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(slots=True)
class File:
    md5: str


@dataclass(slots=True)
class Directory:
    children: dict[str, File | Directory] = field(
        default_factory=dict
    )


def build_tree(files: list[dict[str, str]]) -> Directory:
    """Построить дерево каталогов из списка файлов"""
    root = Directory()

    for item in files:
        path = item["path"]
        md5 = item["md5"]

        parts = path.split("/")

        if "\\" in path or any(
            part in ("", ".", "..") for part in parts
        ):
            raise ValueError(f"Некорректный путь: {path}")

        if not re.fullmatch(r"[0-9a-fA-F]{32}", md5):
            raise ValueError(f"Некорректный MD5: {md5}")

        current = root

        for dirname in parts[:-1]:
            if dirname not in current.children:
                current.children[dirname] = Directory()

            child = current.children[dirname]

            if not isinstance(child, Directory):
                raise ValueError(
                    f"Конфликт файла и каталога: {path}"
                )

            current = child

        filename = parts[-1]

        if filename in current.children:
            raise ValueError(f"Конфликт путей: {path}")

        current.children[filename] = File(
            md5=md5.lower()
        )

    return root