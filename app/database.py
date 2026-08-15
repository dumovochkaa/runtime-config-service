import os

import psycopg


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://runtime_user:runtime_password@localhost:5432/runtime_config",
)


def get_connection():
    return psycopg.connect(DATABASE_URL)

