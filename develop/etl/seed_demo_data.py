import argparse
import base64
import csv
import hashlib
import json
import os
import secrets
import sys
from collections import Counter
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5


SEED_SIZE = 1000
PASSWORD_HASH_ITERATIONS = 10000
DEFAULT_CSV_PATH = (
    Path(__file__).resolve().parent / "data" / "demo_operational_seed.csv"
)
CSV_HEADER = ("table_name", "record_json")
_TABLE_COLUMNS = {
    "institucion": ("id", "nombre", "slug", "activa"),
    "usuario": (
        "id",
        "institucion_id",
        "email",
        "password_hash",
        "nombre",
        "apellido_paterno",
        "apellido_materno",
        "activo",
    ),
    "usuario_rol": ("institucion_id", "usuario_id", "rol"),
    "profesor": (
        "id",
        "institucion_id",
        "usuario_id",
        "nombre_completo",
        "activo",
    ),
    "alumno": (
        "id",
        "institucion_id",
        "usuario_id",
        "matricula",
        "nombre_completo",
        "email",
        "activo",
    ),
    "area": ("id", "institucion_id", "nombre"),
    "profesor_area": ("institucion_id", "profesor_id", "area_id"),
    "coordinador_area": ("institucion_id", "usuario_id", "area_id"),
    "curso": ("id", "institucion_id", "area_id", "clave", "nombre"),
    "periodo": (
        "id",
        "institucion_id",
        "nombre",
        "inscripcion_inicio",
        "inscripcion_fin",
        "fecha_inicio",
        "fecha_fin",
    ),
    "grupo": (
        "id",
        "institucion_id",
        "curso_id",
        "periodo_id",
        "profesor_id",
        "codigo_grupo",
        "ubicacion",
        "horario",
        "cupo_maximo",
        "cupo_ocupado",
        "precio",
        "estado",
    ),
    "inscripcion_grupo": (
        "id",
        "institucion_id",
        "alumno_id",
        "grupo_id",
        "estado",
        "motivo_baja",
        "apartada_hasta",
        "fecha_inscripcion",
        "resultado",
    ),
    "pago": (
        "id",
        "institucion_id",
        "inscripcion_grupo_id",
        "pasarela",
        "metodo",
        "pasarela_tx_id",
        "referencia_pago",
        "monto",
        "monto_reembolsado",
        "estado",
        "fecha_vencimiento",
        "fecha_pago",
    ),
}
_TABLES = tuple(_TABLE_COLUMNS)
_EXPECTED_COUNTS = {
    table: (SEED_SIZE * 3 if table == "usuario" else SEED_SIZE)
    for table in _TABLES
}
_INSERT_SQL = {
    "institucion": """
        INSERT INTO institucion (id, nombre, slug, activa)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "usuario": """
        INSERT INTO usuario (
            id, institucion_id, email, password_hash, nombre,
            apellido_paterno, apellido_materno, activo
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "usuario_rol": """
        INSERT INTO usuario_rol (institucion_id, usuario_id, rol)
        VALUES (%s, %s, %s::rol_usuario)
        ON CONFLICT DO NOTHING
    """,
    "profesor": """
        INSERT INTO profesor (
            id, institucion_id, usuario_id, nombre_completo, activo
        )
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "alumno": """
        INSERT INTO alumno (
            id, institucion_id, usuario_id, matricula,
            nombre_completo, email, activo
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "area": """
        INSERT INTO area (id, institucion_id, nombre)
        VALUES (%s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "profesor_area": """
        INSERT INTO profesor_area (institucion_id, profesor_id, area_id)
        VALUES (%s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "coordinador_area": """
        INSERT INTO coordinador_area (institucion_id, usuario_id, area_id)
        VALUES (%s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "curso": """
        INSERT INTO curso (id, institucion_id, area_id, clave, nombre)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "periodo": """
        INSERT INTO periodo (
            id, institucion_id, nombre, inscripcion_inicio,
            inscripcion_fin, fecha_inicio, fecha_fin
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """,
    "grupo": """
        INSERT INTO grupo (
            id, institucion_id, curso_id, periodo_id, profesor_id,
            codigo_grupo, ubicacion, horario, cupo_maximo, cupo_ocupado,
            precio, estado
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s::estado_grupo)
        ON CONFLICT DO NOTHING
    """,
    "inscripcion_grupo": """
        INSERT INTO inscripcion_grupo (
            id, institucion_id, alumno_id, grupo_id, estado, motivo_baja,
            apartada_hasta, fecha_inscripcion, resultado
        )
        VALUES (
            %s, %s, %s, %s, %s::estado_inscripcion, %s, %s, %s, %s
        )
        ON CONFLICT DO NOTHING
    """,
    "pago": """
        INSERT INTO pago (
            id, institucion_id, inscripcion_grupo_id, pasarela, metodo,
            pasarela_tx_id, referencia_pago, monto, monto_reembolsado,
            estado, fecha_vencimiento, fecha_pago
        )
        VALUES (
            %s, %s, %s, %s, %s::metodo_pago, %s, %s, %s, %s,
            %s::estado_pago, %s, %s
        )
        ON CONFLICT DO NOTHING
    """,
}


def _id(kind: str, number: int) -> UUID:
    return uuid5(NAMESPACE_URL, f"siga-demo-seed:{kind}:{number}")


def _password_hash() -> str:
    secret = secrets.token_bytes(32)
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", secret, salt, PASSWORD_HASH_ITERATIONS
    )
    return "pbkdf2_sha256${}${}${}".format(
        PASSWORD_HASH_ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def _records(table: str):
    for number in range(1, SEED_SIZE + 1):
        institution_id = _id("institution", number)
        student_user_id = _id("student-user", number)
        professor_user_id = _id("professor-user", number)
        coordinator_user_id = _id("coordinator-user", number)
        area_id = _id("area", number)
        professor_id = _id("professor", number)
        student_id = _id("student", number)
        course_id = _id("course", number)
        period_id = _id("period", number)
        group_id = _id("group", number)
        enrollment_id = _id("enrollment", number)

        if table == "institucion":
            yield (
                institution_id,
                f"Institución ficticia de prueba {number:04d}",
                f"siga-prueba-{number:04d}",
                False,
            )
        elif table == "usuario":
            for role, user_id in (
                ("alumno", student_user_id),
                ("profesor", professor_user_id),
                ("coordinador", coordinator_user_id),
            ):
                yield (
                    user_id,
                    institution_id,
                    f"{role}.{number:04d}@example.test",
                    _password_hash(),
                    role.capitalize(),
                    "Prueba",
                    f"{number:04d}",
                    False,
                )
        elif table == "usuario_rol":
            yield (institution_id, coordinator_user_id, "coordinador")
        elif table == "profesor":
            yield (
                professor_id,
                institution_id,
                professor_user_id,
                f"Profesor de prueba {number:04d}",
                False,
            )
        elif table == "alumno":
            yield (
                student_id,
                institution_id,
                student_user_id,
                f"PRU-{number:06d}",
                f"Alumno de prueba {number:04d}",
                f"alumno.{number:04d}@example.test",
                False,
            )
        elif table == "area":
            yield (area_id, institution_id, f"Área de prueba {number:04d}")
        elif table == "profesor_area":
            yield (institution_id, professor_id, area_id)
        elif table == "coordinador_area":
            yield (institution_id, coordinator_user_id, area_id)
        elif table == "curso":
            yield (
                course_id,
                institution_id,
                area_id,
                f"PRU-{number:06d}",
                f"Curso de prueba {number:04d}",
            )
        elif table == "periodo":
            yield (
                period_id,
                institution_id,
                f"Prueba {number:04d}",
                "2026-01-01T00:00:00+00:00",
                "2026-12-31T23:59:59+00:00",
                "2026-01-01",
                "2026-12-31",
            )
        elif table == "grupo":
            yield (
                group_id,
                institution_id,
                course_id,
                period_id,
                professor_id,
                f"PRU-{number:06d}",
                None,
                "[]",
                1,
                1,
                "0.00",
                "abierto",
            )
        elif table == "inscripcion_grupo":
            yield (
                enrollment_id,
                institution_id,
                student_id,
                group_id,
                "activa",
                None,
                None,
                "2026-01-02T00:00:00+00:00",
                None,
            )
        elif table == "pago":
            yield (
                _id("payment", number),
                institution_id,
                enrollment_id,
                "prueba",
                "efectivo",
                None,
                f"PRU-{number:06d}",
                "0.00",
                "0.00",
                "pendiente",
                None,
                None,
            )


def generate_csv(path: Path = DEFAULT_CSV_PATH) -> dict[str, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(path.name + ".tmp")
    counts: Counter[str] = Counter()
    try:
        with temporary_path.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=CSV_HEADER)
            writer.writeheader()
            for table in _TABLES:
                columns = _TABLE_COLUMNS[table]
                for values in _records(table):
                    payload = dict(zip(columns, values))
                    writer.writerow(
                        {
                            "table_name": table,
                            "record_json": json.dumps(
                                payload,
                                default=str,
                                ensure_ascii=False,
                                separators=(",", ":"),
                            ),
                        }
                    )
                    counts[table] += 1
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
    return dict(counts)


def iter_csv_records(path: Path):
    counts: Counter[str] = Counter()
    previous_table_index = -1
    table_indexes = {table: index for index, table in enumerate(_TABLES)}
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if tuple(reader.fieldnames or ()) != CSV_HEADER:
            raise ValueError("El encabezado del CSV maestro no es válido.")

        for row_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(
                    f"Fila {row_number}: el número de campos no coincide "
                    "con el encabezado."
                )
            table = row["table_name"]
            if table not in _TABLE_COLUMNS:
                raise ValueError(f"Fila {row_number}: tabla desconocida.")
            table_index = table_indexes[table]
            if table_index < previous_table_index:
                raise ValueError(
                    f"Fila {row_number}: las tablas no están en orden de carga."
                )
            previous_table_index = table_index

            try:
                payload = json.loads(row["record_json"])
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Fila {row_number}: registro JSON inválido."
                ) from exc
            columns = _TABLE_COLUMNS[table]
            if not isinstance(payload, dict) or set(payload) != set(columns):
                raise ValueError(
                    f"Fila {row_number}: las columnas del registro no coinciden."
                )
            counts[table] += 1
            yield table, tuple(payload[column] for column in columns)

    if dict(counts) != _EXPECTED_COUNTS:
        missing_or_wrong = [
            f"{table}={counts.get(table, 0)} (esperado {_EXPECTED_COUNTS[table]})"
            for table in _TABLES
            if counts.get(table, 0) != _EXPECTED_COUNTS[table]
        ]
        raise ValueError(
            "El CSV no tiene el conteo esperado por tabla: "
            + ", ".join(missing_or_wrong)
        )


def load_csv(path: Path = DEFAULT_CSV_PATH) -> dict[str, int]:
    for _ in iter_csv_records(path):
        pass

    try:
        import psycopg

        from etl import apply_migrations, connect_kwargs
    except ImportError as exc:
        raise RuntimeError(
            "Para cargar el CSV se requiere ejecutar con las dependencias del ETL."
        ) from exc

    migrations_dir = Path(
        os.environ.get(
            "ETL_MIGRATIONS_PATH",
            str(Path(__file__).resolve().parents[1] / "database" / "migrations"),
        )
    )
    kwargs = connect_kwargs()

    try:
        apply_migrations(migrations_dir, kwargs)
        with psycopg.connect(**kwargs) as connection:
            with connection.cursor() as cursor:
                active_table = None
                batch = []
                for table, values in iter_csv_records(path):
                    if active_table is not None and table != active_table:
                        cursor.executemany(_INSERT_SQL[active_table], batch)
                        batch = []
                    active_table = table
                    batch.append(values)
                if active_table is not None:
                    cursor.executemany(_INSERT_SQL[active_table], batch)

                institution_ids = [
                    _id("institution", number)
                    for number in range(1, SEED_SIZE + 1)
                ]
                synthetic_counts: dict[str, int] = {}
                for table in _TABLES:
                    if table == "institucion":
                        cursor.execute(
                            "SELECT COUNT(*) FROM institucion WHERE id = ANY(%s)",
                            (institution_ids,),
                        )
                    else:
                        cursor.execute(
                            f"SELECT COUNT(*) FROM {table} "
                            "WHERE institucion_id = ANY(%s)",
                            (institution_ids,),
                        )
                    actual = cursor.fetchone()[0]
                    expected = _EXPECTED_COUNTS[table]
                    if actual != expected:
                        raise ValueError(
                            f"La tabla {table} tiene {actual} registros de prueba; "
                            f"se esperaban {expected}."
                        )
                    synthetic_counts[table] = actual

                total_counts: dict[str, int] = {}
                for table in _TABLES:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    total_counts[table] = cursor.fetchone()[0]
                return total_counts
    except psycopg.Error as exc:
        raise RuntimeError(f"Falló la carga CSV en PostgreSQL: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera o carga datos ficticios desde un CSV maestro."
    )
    parser.add_argument("action", choices=("generate", "load"))
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH)
    args = parser.parse_args()

    try:
        if args.action == "generate":
            counts = generate_csv(args.csv)
            print(f"CSV generado: {args.csv}")
            print(f"Filas de datos: {sum(counts.values())}")
        else:
            counts = load_csv(args.csv)
            print("Carga completada desde CSV (sin borrar registros existentes).")
        for table, count in counts.items():
            print(f"{table}: {count}")
    except (OSError, UnicodeError, csv.Error, ValueError, RuntimeError) as exc:
        print(f"Proceso de CSV falló ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1

    print(
        "Las cuentas ficticias están desactivadas y sus secretos aleatorios "
        "no se conservan; no sirven para iniciar sesión."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
