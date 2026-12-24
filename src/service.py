from typing import TypedDict

import psycopg
from psycopg.types.json import Jsonb

from src.hashing import hash_tree
from src.tree import build_tree


class Archive(TypedDict):
    id: str
    files: list[dict[str, str]]


class ArchiveService:

    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def add_archive(self, archive: Archive) -> list[str]:
        """
        Сохранить архив и вернуть идентификаторы ранее
        добавленных архивов, содержащихся в нем
        """
        archive_id = archive["id"]
        files = archive["files"]

        if not isinstance(archive_id, str) or not archive_id.strip():
            raise ValueError("Некорректный идентификатор архива")

        if not isinstance(files, list):
            raise ValueError("files должен быть списком")

        tree = build_tree(files)
        hashes = hash_tree(tree)

        rows = self._conn.execute(
            """
            WITH inserted AS (
                INSERT INTO archives (
                    archive_id,
                    root_hash,
                    files
                )
                VALUES (%s, %s, %s)
                RETURNING archive_id
            )
            SELECT archive_id
            FROM archives
            WHERE root_hash = ANY(%s::bytea[])
            ORDER BY archive_id
            """,
            (
                archive_id,
                hashes.root_hash,
                Jsonb(files),
                list(hashes.directory_hashes),
            ),
        ).fetchall()

        return [row[0] for row in rows]