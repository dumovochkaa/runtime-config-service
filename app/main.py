from fastapi import FastAPI, HTTPException
from psycopg import errors
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.database import get_connection
from app.schemas import (
    ConfigCreate,
    ConfigResponse,
    ServiceCreate,
    ServiceResponse,
)


app = FastAPI(
    title="Runtime Config Service",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/database")
def database_health_check() -> dict[str, str]:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_database(), current_user;"
            )
            database_name, user_name = cursor.fetchone()

    return {
        "status": "ok",
        "database": database_name,
        "user": user_name,
    }


@app.post(
    "/services",
    response_model=ServiceResponse,
    status_code=201,
)
def create_service(service: ServiceCreate):
    try:
        with get_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO services (name)
                    VALUES (%s)
                    RETURNING id, name, created_at;
                    """,
                    (service.name,),
                )
                created_service = cursor.fetchone()
    except errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Service with this name already exists",
        ) from None

    return created_service


@app.post(
    "/services/{service_id}/configs",
    response_model=ConfigResponse,
    status_code=201,
)
def create_config(service_id: int, config: ConfigCreate):
    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id
                FROM services
                WHERE id = %s
                FOR UPDATE;
                """,
                (service_id,),
            )

            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=404,
                    detail="Service not found",
                )

            cursor.execute(
                """
                SELECT
                    COALESCE(MAX(version_number), 0) + 1
                    AS next_version
                FROM config_versions
                WHERE service_id = %s;
                """,
                (service_id,),
            )
            next_version = cursor.fetchone()["next_version"]

            cursor.execute(
                """
                INSERT INTO config_versions (
                    service_id,
                    version_number,
                    payload
                )
                VALUES (%s, %s, %s)
                RETURNING
                    id,
                    service_id,
                    version_number,
                    payload,
                    status,
                    created_at,
                    published_at;
                """,
                (
                    service_id,
                    next_version,
                    Jsonb(config.payload),
                ),
            )
            created_config = cursor.fetchone()

    return created_config


@app.post(
    "/services/{service_id}/configs/{version_number}/publish",
    response_model=ConfigResponse,
)
def publish_config(service_id: int, version_number: int):
    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id
                FROM services
                WHERE id = %s
                FOR UPDATE;
                """,
                (service_id,),
            )

            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=404,
                    detail="Service not found",
                )

            cursor.execute(
                """
                SELECT id
                FROM config_versions
                WHERE service_id = %s
                  AND version_number = %s;
                """,
                (service_id, version_number),
            )

            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=404,
                    detail="Config version not found",
                )

            cursor.execute(
                """
                UPDATE config_versions
                SET status = 'archived'
                WHERE service_id = %s
                  AND status = 'published'
                  AND version_number <> %s;
                """,
                (service_id, version_number),
            )

            cursor.execute(
                """
                UPDATE config_versions
                SET
                    status = 'published',
                    published_at = CURRENT_TIMESTAMP
                WHERE service_id = %s
                  AND version_number = %s
                RETURNING
                    id,
                    service_id,
                    version_number,
                    payload,
                    status,
                    created_at,
                    published_at;
                """,
                (service_id, version_number),
            )
            published_config = cursor.fetchone()

    return published_config


@app.get(
    "/runtime/configs/{service_name}",
    response_model=ConfigResponse,
)
def get_published_config(service_name: str):
    with get_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    config_versions.id,
                    config_versions.service_id,
                    config_versions.version_number,
                    config_versions.payload,
                    config_versions.status,
                    config_versions.created_at,
                    config_versions.published_at
                FROM config_versions
                INNER JOIN services
                    ON services.id = config_versions.service_id
                WHERE services.name = %s
                  AND config_versions.status = 'published';
                """,
                (service_name,),
            )
            published_config = cursor.fetchone()

    if published_config is None:
        raise HTTPException(
            status_code=404,
            detail="Published config not found",
        )

    return published_config

