CREATE SCHEMA IF NOT EXISTS etl;

ALTER TYPE metodo_pago ADD VALUE IF NOT EXISTS 'efectivo';

ALTER TABLE profesor
    ADD COLUMN IF NOT EXISTS nombre_completo VARCHAR(150);
ALTER TABLE profesor
    ALTER COLUMN usuario_id DROP NOT NULL;
UPDATE profesor AS p
SET nombre_completo = NULLIF(
    BTRIM(CONCAT_WS(' ', u.nombre, u.apellido_paterno, u.apellido_materno)),
    ''
)
FROM usuario AS u
WHERE p.institucion_id = u.institucion_id
  AND p.usuario_id = u.id
  AND p.nombre_completo IS NULL;

ALTER TABLE alumno
    ADD COLUMN IF NOT EXISTS nombre_completo VARCHAR(160);
ALTER TABLE alumno
    ADD COLUMN IF NOT EXISTS email VARCHAR(150);
ALTER TABLE alumno
    ALTER COLUMN usuario_id DROP NOT NULL;
UPDATE alumno AS a
SET nombre_completo = NULLIF(
        BTRIM(CONCAT_WS(' ', u.nombre, u.apellido_paterno, u.apellido_materno)),
        ''
    ),
    email = u.email
FROM usuario AS u
WHERE a.institucion_id = u.institucion_id
  AND a.usuario_id = u.id
  AND (a.nombre_completo IS NULL OR a.email IS NULL);

ALTER TABLE periodo
    ALTER COLUMN fecha_inicio DROP NOT NULL;
ALTER TABLE periodo
    ALTER COLUMN fecha_fin DROP NOT NULL;

ALTER TABLE inscripcion_grupo
    ADD COLUMN IF NOT EXISTS resultado VARCHAR(30);

CREATE TABLE IF NOT EXISTS etl.import_manifest (
    sha256 CHAR(64) PRIMARY KEY,
    row_count BIGINT NOT NULL CHECK (row_count >= 0),
    imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE etl.import_manifest
    ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'staged';
ALTER TABLE etl.import_manifest
    ADD COLUMN IF NOT EXISTS loaded_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS etl.raw_inscription (
    sha256 CHAR(64) NOT NULL
        REFERENCES etl.import_manifest (sha256) ON DELETE CASCADE,
    source_row BIGINT NOT NULL CHECK (source_row >= 2),
    payload JSONB NOT NULL,
    PRIMARY KEY (sha256, source_row)
);
