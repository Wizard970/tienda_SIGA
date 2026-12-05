import csv
import hashlib
import os
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from transform import NormalizedRow, SourceConsistency, normalize_row


EXPECTED_COLUMNS = (
    "inscripcion_id",
    "institucion",
    "institucion_slug",
    "alumno_matricula",
    "alumno_nombre",
    "alumno_email",
    "area",
    "curso_clave",
    "curso",
    "grupo_codigo",
    "periodo",
    "profesor",
    "ubicacion",
    "horario",
    "cupo_maximo",
    "cupo_ocupado_grupo",
    "precio_grupo",
    "estado_inscripcion",
    "resultado",
    "motivo_baja",
    "apartada_hasta",
    "fecha_inscripcion",
    "pago_id",
    "pasarela",
    "metodo",
    "pasarela_tx_id",
    "referencia_pago",
    "monto",
    "monto_reembolsado",
    "estado_pago",
    "fecha_vencimiento",
    "fecha_pago",
)

LOAD_COLUMNS = (
    "inscripcion_id, institucion, institucion_slug, alumno_matricula, "
    "alumno_nombre, alumno_email, area, curso_clave, curso, grupo_codigo, "
    "periodo, profesor, ubicacion, horario, cupo_maximo, cupo_ocupado_grupo, "
    "precio_grupo, estado_inscripcion, resultado, motivo_baja, apartada_hasta, "
    "fecha_inscripcion, pago_id, pasarela, metodo, pasarela_tx_id, "
    "referencia_pago, monto, monto_reembolsado, estado_pago, fecha_vencimiento, "
    "fecha_pago"
)


@dataclass(frozen=True)
class LoadSummary:
    created_open_groups: int
    apartada_mapped: int
    suspendida_mapped: int
    cash_payments: int
    groups_with_occupancy_difference: int


def calculate_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_header(path: Path) -> None:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        try:
            columns = next(reader)
        except StopIteration as exc:
            raise ValueError("El CSV está vacío y no contiene encabezado.") from exc

    if len(columns) != len(set(columns)):
        raise ValueError("El encabezado contiene columnas repetidas.")
    if set(columns) != set(EXPECTED_COLUMNS):
        raise ValueError(
            "El encabezado del CSV no coincide con las columnas esperadas."
        )


def iter_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames is None:
            raise ValueError("El CSV está vacío y no contiene encabezado.")

        for row_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(
                    f"Fila {row_number}: el número de campos no coincide "
                    "con el encabezado."
                )
            yield row_number, row


def connect_kwargs() -> dict[str, str | int]:
    required = ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise ValueError(
            "Faltan variables de conexión requeridas: " + ", ".join(missing)
        )

    return {
        "host": os.environ["PGHOST"],
        "port": int(os.environ.get("PGPORT", "5432")),
        "dbname": os.environ["PGDATABASE"],
        "user": os.environ["PGUSER"],
        "password": os.environ["PGPASSWORD"],
    }


def apply_migrations(migrations_dir: Path, kwargs: dict[str, Any]) -> None:
    if not migrations_dir.is_dir():
        raise ValueError("No se encontró el directorio de migraciones.")
    migrations = sorted(migrations_dir.glob("*.sql"))
    if not migrations:
        raise ValueError("No se encontraron migraciones SQL para aplicar.")

    with psycopg.connect(**kwargs) as connection:
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA IF NOT EXISTS etl")
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS etl.schema_migration (
                    version TEXT PRIMARY KEY,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
        connection.commit()

        for migration in migrations:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT 1 FROM etl.schema_migration WHERE version = %s",
                    (migration.name,),
                )
                if cursor.fetchone() is not None:
                    connection.commit()
                    continue

                sql = migration.read_text(encoding="utf-8")
                for statement in sql.split(";"):
                    if statement.strip():
                        cursor.execute(statement)
                cursor.execute(
                    "INSERT INTO etl.schema_migration (version) VALUES (%s)",
                    (migration.name,),
                )
            connection.commit()


def stage_csv(path: Path, checksum: str, kwargs: dict[str, Any]) -> tuple[bool, int]:
    with psycopg.connect(**kwargs) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                ("siga-etl-staging-v1",),
            )
            cursor.execute(
                "SELECT row_count FROM etl.import_manifest WHERE sha256 = %s",
                (checksum,),
            )
            existing = cursor.fetchone()
            if existing is not None:
                if calculate_sha256(path) != checksum:
                    raise ValueError(
                        "El CSV cambió durante la carga; no se confirmó la importación."
                    )
                return False, existing[0]

            cursor.execute(
                "INSERT INTO etl.import_manifest (sha256, row_count) "
                "VALUES (%s, 0)",
                (checksum,),
            )

            copied_rows = 0
            with cursor.copy(
                "COPY etl.raw_inscription (sha256, source_row, payload) "
                "FROM STDIN"
            ) as copy:
                for source_row, payload in iter_rows(path):
                    copy.write_row((checksum, source_row, Jsonb(payload)))
                    copied_rows += 1

            if calculate_sha256(path) != checksum:
                raise ValueError(
                    "El CSV cambió durante la carga; no se confirmó la importación."
                )
            if copied_rows == 0:
                raise ValueError("El CSV no contiene filas para cargar.")

            cursor.execute(
                "UPDATE etl.import_manifest SET row_count = %s WHERE sha256 = %s",
                (copied_rows, checksum),
            )
        return True, copied_rows


def _create_load_table(cursor: psycopg.Cursor) -> None:
    cursor.execute(
        """
        CREATE TEMP TABLE etl_load (
            inscripcion_id UUID,
            institucion TEXT,
            institucion_slug TEXT,
            alumno_matricula TEXT,
            alumno_nombre TEXT,
            alumno_email TEXT,
            area TEXT,
            curso_clave TEXT,
            curso TEXT,
            grupo_codigo TEXT,
            periodo TEXT,
            profesor TEXT,
            ubicacion TEXT,
            horario JSONB,
            cupo_maximo INTEGER,
            cupo_ocupado_grupo INTEGER,
            precio_grupo NUMERIC(10,2),
            estado_inscripcion TEXT,
            resultado TEXT,
            motivo_baja TEXT,
            apartada_hasta TIMESTAMPTZ,
            fecha_inscripcion TIMESTAMPTZ,
            pago_id UUID,
            pasarela TEXT,
            metodo TEXT,
            pasarela_tx_id TEXT,
            referencia_pago TEXT,
            monto NUMERIC(10,2),
            monto_reembolsado NUMERIC(10,2),
            estado_pago TEXT,
            fecha_vencimiento TIMESTAMPTZ,
            fecha_pago TIMESTAMPTZ
        ) ON COMMIT DROP
        """
    )


def _copy_normalized_rows(
    connection: psycopg.Connection,
    kwargs: dict[str, Any],
    checksum: str,
    expected_count: int,
) -> int:
    consistency = SourceConsistency()
    copied_rows = 0
    with psycopg.connect(**kwargs) as source_connection:
        with source_connection.cursor(name="staged_csv_rows") as reader:
            reader.execute(
                """
                SELECT source_row, payload
                FROM etl.raw_inscription
                WHERE sha256 = %s
                ORDER BY source_row
                """,
                (checksum,),
            )
            with connection.cursor() as writer:
                with writer.copy(
                    f"COPY etl_load ({LOAD_COLUMNS}) FROM STDIN"
                ) as copy:
                    for source_row, payload in reader:
                        normalized: NormalizedRow = normalize_row(
                            payload, source_row
                        )
                        consistency.add(normalized, source_row)
                        values = list(normalized.copy_values())
                        values[13] = Jsonb(values[13])
                        copy.write_row(values)
                        copied_rows += 1

    if copied_rows != expected_count:
        raise ValueError("El conteo de staging no coincide con el manifiesto.")
    if copied_rows == 0:
        raise ValueError("El CSV no contiene filas para cargar.")
    return copied_rows


def _fail_if_exists(
    cursor: psycopg.Cursor,
    query: str,
    message: str,
    params: tuple[Any, ...] = (),
) -> None:
    cursor.execute(query, params)
    if cursor.fetchone()[0]:
        raise ValueError(message)


def _insert_catalogs(cursor: psycopg.Cursor) -> int:
    cursor.execute(
        """
        INSERT INTO institucion (nombre, slug)
        SELECT DISTINCT institucion, institucion_slug
        FROM etl_load
        ON CONFLICT (slug) DO NOTHING
        """
    )
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM (SELECT DISTINCT institucion, institucion_slug FROM etl_load) src
            LEFT JOIN institucion i ON i.slug = src.institucion_slug
            WHERE i.id IS NULL OR i.nombre IS DISTINCT FROM src.institucion
        )
        """,
        "Una institución existente no coincide con el CSV; se canceló la carga.",
    )

    cursor.execute(
        """
        INSERT INTO area (institucion_id, nombre)
        SELECT DISTINCT i.id, l.area
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        ON CONFLICT (institucion_id, nombre) DO NOTHING
        """
    )
    cursor.execute(
        """
        INSERT INTO curso (institucion_id, area_id, clave, nombre)
        SELECT DISTINCT i.id, a.id, l.curso_clave, l.curso
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        JOIN area a ON a.institucion_id = i.id AND a.nombre = l.area
        ON CONFLICT (institucion_id, clave) DO NOTHING
        """
    )
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM (
                SELECT DISTINCT institucion_slug, area, curso_clave, curso
                FROM etl_load
            ) src
            JOIN institucion i ON i.slug = src.institucion_slug
            JOIN area a ON a.institucion_id = i.id AND a.nombre = src.area
            LEFT JOIN curso c
                ON c.institucion_id = i.id AND c.clave = src.curso_clave
            WHERE c.id IS NULL OR c.nombre IS DISTINCT FROM src.curso
               OR c.area_id IS DISTINCT FROM a.id
        )
        """,
        "Una clave de curso existente tiene datos distintos al CSV.",
    )

    cursor.execute(
        """
        INSERT INTO periodo (
            institucion_id, nombre, inscripcion_inicio, inscripcion_fin,
            fecha_inicio, fecha_fin
        )
        SELECT i.id, l.periodo, MIN(l.fecha_inscripcion), MAX(l.fecha_inscripcion),
               NULL, NULL
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        GROUP BY i.id, l.periodo
        ON CONFLICT (institucion_id, nombre) DO NOTHING
        """
    )

    cursor.execute(
        """
        WITH source_professors AS (
            SELECT DISTINCT i.id AS institucion_id, l.profesor AS nombre_completo
            FROM etl_load l
            JOIN institucion i ON i.slug = l.institucion_slug
        )
        INSERT INTO profesor (institucion_id, usuario_id, nombre_completo)
        SELECT src.institucion_id, NULL::UUID, src.nombre_completo
        FROM source_professors src
        WHERE NOT EXISTS (
            SELECT 1 FROM profesor p
            WHERE p.institucion_id = src.institucion_id
              AND p.nombre_completo = src.nombre_completo
        )
        """
    )
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM (
                SELECT DISTINCT i.id AS institucion_id, l.profesor AS nombre_completo
                FROM etl_load l
                JOIN institucion i ON i.slug = l.institucion_slug
            ) src
            LEFT JOIN profesor p
              ON p.institucion_id = src.institucion_id
             AND p.nombre_completo = src.nombre_completo
            GROUP BY src.institucion_id, src.nombre_completo
            HAVING COUNT(p.id) <> 1
        )
        """,
        "No se pudo resolver un único perfil para cada profesor.",
    )
    cursor.execute(
        """
        INSERT INTO profesor_area (institucion_id, profesor_id, area_id)
        SELECT DISTINCT i.id, p.id, a.id
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        JOIN profesor p
          ON p.institucion_id = i.id AND p.nombre_completo = l.profesor
        JOIN area a ON a.institucion_id = i.id AND a.nombre = l.area
        ON CONFLICT (institucion_id, profesor_id, area_id) DO NOTHING
        """
    )

    cursor.execute(
        """
        INSERT INTO alumno (
            institucion_id, usuario_id, matricula, nombre_completo, email
        )
        SELECT DISTINCT i.id, NULL::UUID, l.alumno_matricula, l.alumno_nombre,
                        l.alumno_email
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        ON CONFLICT (institucion_id, matricula) DO NOTHING
        """
    )
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM (
                SELECT DISTINCT institucion_slug, alumno_matricula,
                                alumno_nombre, alumno_email
                FROM etl_load
            ) src
            JOIN institucion i ON i.slug = src.institucion_slug
            LEFT JOIN alumno a
              ON a.institucion_id = i.id
             AND a.matricula = src.alumno_matricula
            WHERE a.id IS NULL
               OR a.nombre_completo IS DISTINCT FROM src.alumno_nombre
               OR LOWER(a.email) IS DISTINCT FROM LOWER(src.alumno_email)
        )
        """,
        "Una matrícula existente tiene nombre o correo distintos al CSV.",
    )

    cursor.execute(
        """
        WITH source_groups AS (
            SELECT DISTINCT institucion_slug, curso_clave, periodo, grupo_codigo,
                            profesor, ubicacion, horario, cupo_maximo,
                            cupo_ocupado_grupo, precio_grupo
            FROM etl_load
        )
        INSERT INTO grupo (
            institucion_id, curso_id, periodo_id, profesor_id, codigo_grupo,
            ubicacion, horario, cupo_maximo, cupo_ocupado, precio
        )
        SELECT i.id, c.id, pe.id, p.id, src.grupo_codigo, src.ubicacion,
               src.horario, src.cupo_maximo, src.cupo_ocupado_grupo,
               src.precio_grupo
        FROM source_groups src
        JOIN institucion i ON i.slug = src.institucion_slug
        JOIN curso c ON c.institucion_id = i.id AND c.clave = src.curso_clave
        JOIN periodo pe ON pe.institucion_id = i.id AND pe.nombre = src.periodo
        JOIN profesor p
          ON p.institucion_id = i.id AND p.nombre_completo = src.profesor
        ON CONFLICT (institucion_id, periodo_id, codigo_grupo) DO NOTHING
        """
    )
    created_open_groups = cursor.rowcount
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM (
                SELECT DISTINCT institucion_slug, curso_clave, periodo,
                                grupo_codigo, profesor, ubicacion, horario,
                                cupo_maximo, cupo_ocupado_grupo, precio_grupo
                FROM etl_load
            ) src
            JOIN institucion i ON i.slug = src.institucion_slug
            JOIN curso c ON c.institucion_id = i.id AND c.clave = src.curso_clave
            JOIN periodo pe ON pe.institucion_id = i.id AND pe.nombre = src.periodo
            JOIN profesor p
              ON p.institucion_id = i.id AND p.nombre_completo = src.profesor
            LEFT JOIN grupo g
              ON g.institucion_id = i.id
             AND g.periodo_id = pe.id
             AND g.codigo_grupo = src.grupo_codigo
            WHERE g.id IS NULL
               OR g.curso_id IS DISTINCT FROM c.id
               OR g.profesor_id IS DISTINCT FROM p.id
               OR g.ubicacion IS DISTINCT FROM src.ubicacion
               OR g.horario IS DISTINCT FROM src.horario
               OR g.cupo_maximo IS DISTINCT FROM src.cupo_maximo
               OR g.cupo_ocupado IS DISTINCT FROM src.cupo_ocupado_grupo
               OR g.precio IS DISTINCT FROM src.precio_grupo
        )
        """,
        "Un grupo existente tiene datos distintos al CSV.",
    )
    return created_open_groups


def _insert_enrollments_and_payments(cursor: psycopg.Cursor) -> None:
    cursor.execute(
        """
        INSERT INTO inscripcion_grupo (
            id, institucion_id, alumno_id, grupo_id, estado, motivo_baja,
            apartada_hasta, fecha_inscripcion, resultado
        )
        SELECT l.inscripcion_id, i.id, a.id, g.id,
               l.estado_inscripcion::estado_inscripcion,
               l.motivo_baja, l.apartada_hasta, l.fecha_inscripcion, l.resultado
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        JOIN alumno a
          ON a.institucion_id = i.id AND a.matricula = l.alumno_matricula
        JOIN periodo pe ON pe.institucion_id = i.id AND pe.nombre = l.periodo
        JOIN grupo g
          ON g.institucion_id = i.id
         AND g.periodo_id = pe.id
         AND g.codigo_grupo = l.grupo_codigo
        ON CONFLICT (id) DO NOTHING
        """
    )
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM etl_load l
            JOIN institucion i ON i.slug = l.institucion_slug
            JOIN alumno a
              ON a.institucion_id = i.id AND a.matricula = l.alumno_matricula
            JOIN periodo pe ON pe.institucion_id = i.id AND pe.nombre = l.periodo
            JOIN grupo g
              ON g.institucion_id = i.id
             AND g.periodo_id = pe.id
             AND g.codigo_grupo = l.grupo_codigo
            LEFT JOIN inscripcion_grupo e ON e.id = l.inscripcion_id
            WHERE e.id IS NULL
               OR e.institucion_id IS DISTINCT FROM i.id
               OR e.alumno_id IS DISTINCT FROM a.id
               OR e.grupo_id IS DISTINCT FROM g.id
               OR e.estado::TEXT IS DISTINCT FROM l.estado_inscripcion
               OR e.motivo_baja IS DISTINCT FROM l.motivo_baja
               OR e.apartada_hasta IS DISTINCT FROM l.apartada_hasta
               OR e.fecha_inscripcion IS DISTINCT FROM l.fecha_inscripcion
               OR e.resultado IS DISTINCT FROM l.resultado
        )
        """,
        "Una inscripción existente tiene datos distintos al CSV.",
    )

    cursor.execute(
        """
        INSERT INTO pago (
            id, institucion_id, inscripcion_grupo_id, pasarela, metodo,
            pasarela_tx_id, referencia_pago, monto, monto_reembolsado,
            estado, fecha_vencimiento, fecha_pago
        )
        SELECT l.pago_id, i.id, e.id, l.pasarela, l.metodo::metodo_pago,
               l.pasarela_tx_id, l.referencia_pago, l.monto,
               l.monto_reembolsado, l.estado_pago::estado_pago,
               l.fecha_vencimiento, l.fecha_pago
        FROM etl_load l
        JOIN institucion i ON i.slug = l.institucion_slug
        JOIN inscripcion_grupo e
          ON e.institucion_id = i.id AND e.id = l.inscripcion_id
        ON CONFLICT (id) DO NOTHING
        """
    )
    _fail_if_exists(
        cursor,
        """
        SELECT EXISTS (
            SELECT 1
            FROM etl_load l
            JOIN institucion i ON i.slug = l.institucion_slug
            JOIN inscripcion_grupo e
              ON e.institucion_id = i.id AND e.id = l.inscripcion_id
            LEFT JOIN pago p ON p.id = l.pago_id
            WHERE p.id IS NULL
               OR p.institucion_id IS DISTINCT FROM i.id
               OR p.inscripcion_grupo_id IS DISTINCT FROM e.id
               OR p.pasarela IS DISTINCT FROM l.pasarela
               OR p.metodo::TEXT IS DISTINCT FROM l.metodo
               OR p.pasarela_tx_id IS DISTINCT FROM l.pasarela_tx_id
               OR p.referencia_pago IS DISTINCT FROM l.referencia_pago
               OR p.monto IS DISTINCT FROM l.monto
               OR p.monto_reembolsado IS DISTINCT FROM l.monto_reembolsado
               OR p.estado::TEXT IS DISTINCT FROM l.estado_pago
               OR p.fecha_vencimiento IS DISTINCT FROM l.fecha_vencimiento
               OR p.fecha_pago IS DISTINCT FROM l.fecha_pago
        )
        """,
        "Un pago existente tiene datos distintos al CSV.",
    )


def _summarize_load(
    cursor: psycopg.Cursor, created_open_groups: int
) -> LoadSummary:
    cursor.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE estado_inscripcion = 'apartado'),
            COUNT(*) FILTER (WHERE estado_inscripcion = 'suspendido'),
            COUNT(*) FILTER (WHERE metodo = 'efectivo')
        FROM etl_load
        """
    )
    apartada_mapped, suspendida_mapped, cash_payments = cursor.fetchone()
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM (
            SELECT institucion_slug, periodo, grupo_codigo,
                   MAX(cupo_ocupado_grupo) AS declarado,
                   COUNT(*) FILTER (
                       WHERE estado_inscripcion IN ('apartado', 'activa', 'suspendido')
                   ) AS inscripciones_vigentes
            FROM etl_load
            GROUP BY institucion_slug, periodo, grupo_codigo
            HAVING MAX(cupo_ocupado_grupo) <> COUNT(*) FILTER (
                WHERE estado_inscripcion IN ('apartado', 'activa', 'suspendido')
            )
        ) discrepancies
        """
    )
    groups_with_occupancy_difference = cursor.fetchone()[0]
    return LoadSummary(
        created_open_groups=created_open_groups,
        apartada_mapped=apartada_mapped,
        suspendida_mapped=suspendida_mapped,
        cash_payments=cash_payments,
        groups_with_occupancy_difference=groups_with_occupancy_difference,
    )


def load_operational_data(
    checksum: str, expected_count: int, kwargs: dict[str, Any]
) -> LoadSummary | None:
    with psycopg.connect(**kwargs) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                ("siga-etl-normalizer-v1",),
            )
            cursor.execute(
                "SELECT status, row_count FROM etl.import_manifest WHERE sha256 = %s",
                (checksum,),
            )
            manifest = cursor.fetchone()
            if manifest is None:
                raise ValueError("No se encontró el manifiesto de staging.")
            if manifest[0] == "loaded":
                return None
            if manifest[1] != expected_count:
                raise ValueError("El conteo del manifiesto cambió antes de la carga.")

            _create_load_table(cursor)
            copied_rows = _copy_normalized_rows(
                connection, kwargs, checksum, expected_count
            )
            created_open_groups = _insert_catalogs(cursor)
            _insert_enrollments_and_payments(cursor)
            summary = _summarize_load(cursor, created_open_groups)
            cursor.execute(
                """
                UPDATE etl.import_manifest
                SET status = 'loaded', loaded_at = NOW()
                WHERE sha256 = %s
                """,
                (checksum,),
            )
        return summary


def main() -> int:
    path = Path(os.environ.get("ETL_CSV_PATH", "data/siga_inscripciones_pagos.csv"))
    default_migrations = Path(__file__).resolve().parents[1] / "database" / "migrations"
    migrations_dir = Path(
        os.environ.get("ETL_MIGRATIONS_PATH", str(default_migrations))
    )

    try:
        if not path.is_file():
            raise ValueError("No se encontró el archivo CSV configurado.")
        validate_header(path)
        checksum = calculate_sha256(path)
        kwargs = connect_kwargs()
        apply_migrations(migrations_dir, kwargs)
        _, row_count = stage_csv(path, checksum, kwargs)
        summary = load_operational_data(checksum, row_count, kwargs)
    except (OSError, UnicodeError, csv.Error, ValueError, psycopg.Error) as exc:
        print(f"ETL falló ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1

    if summary is not None:
        print(
            f"ETL completado: {row_count} filas cargadas al modelo operativo "
            f"(SHA-256 {checksum})."
        )
        print(
            "Transformaciones: "
            f"{summary.apartada_mapped} estados 'apartada' a 'apartado'; "
            f"{summary.suspendida_mapped} estados 'suspendida' a 'suspendido'; "
            f"{summary.cash_payments} pagos en efectivo."
        )
        print(
            f"Grupos nuevos con estado provisional 'abierto': "
            f"{summary.created_open_groups}."
        )
        if summary.groups_with_occupancy_difference:
            print(
                "Advertencia: "
                f"{summary.groups_with_occupancy_difference} grupos tienen "
                "cupo declarado distinto al conteo de inscripciones vigentes; "
                "se conservó el cupo del CSV.",
                file=sys.stderr,
            )
    else:
        print(
            f"Archivo ya cargado; no se duplicaron filas "
            f"({row_count} filas, SHA-256 {checksum})."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
