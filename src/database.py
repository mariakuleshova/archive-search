from pathlib import Path

import psycopg
from dotenv import load_dotenv


def connect() -> psycopg.Connection:
    env_path = Path(__file__).resolve().parents[1] / ".env"

    load_dotenv(env_path)

    return psycopg.connect(autocommit=True)