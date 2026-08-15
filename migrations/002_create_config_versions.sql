CREATE TABLE IF NOT EXISTS config_versions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    service_id BIGINT NOT NULL
        REFERENCES services(id)
        ON DELETE CASCADE,

    version_number INTEGER NOT NULL,
    payload JSONB NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    published_at TIMESTAMPTZ,

    CONSTRAINT chk_version_number
        CHECK (version_number > 0),

    CONSTRAINT chk_payload_is_object
        CHECK (jsonb_typeof(payload) = 'object'),

    CONSTRAINT chk_config_status
        CHECK (status IN ('draft', 'published', 'archived')),

    CONSTRAINT uq_service_version
        UNIQUE (service_id, version_number)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_one_published_version_per_service
    ON config_versions(service_id)
    WHERE status = 'published';
