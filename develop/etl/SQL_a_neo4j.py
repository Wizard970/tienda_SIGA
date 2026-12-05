import os
import sys

import psycopg
from neo4j import GraphDatabase
import json

BATCH_SIZE = 500
NEO4J_DEFAULT_URI = "bolt://neo4j:7687"

#solo necesta ejecutarse una vez porfavor correr en la carpeta root con este comando docker compose --env-file ./develop/.env -f ./develop/docker-compose.yml --profile graph-etl run --build --rm graph-etl
#no olvidar poner el comentario de arriba en un archivo para toda la instalacion  agregar un emoji de like bien aca
#La IA nos ayudo a ponerle formato y corregir el codigo espaguetti perdon

def obtener_config_postgres() -> dict[str, str | int]:
    requeridas = ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD")
    faltantes = [nombre for nombre in requeridas if not os.environ.get(nombre)]
    if faltantes:
        raise ValueError(
            "Faltan variables de conexión requeridas: " + ", ".join(faltantes)
        )
    return {
        "host": os.environ["PGHOST"],
        "port": int(os.environ.get("PGPORT", "5432")),
        "dbname": os.environ["PGDATABASE"],
        "user": os.environ["PGUSER"],
        "password": os.environ["PGPASSWORD"],
    }


def conectar_neo4j():
    uri = os.environ.get("NEO4J_URI", NEO4J_DEFAULT_URI)
    usuario = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD", "")
    return GraphDatabase.driver(uri, auth=(usuario, password))


def consultar_todo(config_pg: dict, query: str) -> list[dict]:
    with psycopg.connect(
        host=config_pg["host"],
        port=config_pg["port"],
        dbname=config_pg["dbname"],
        user=config_pg["user"],
        password=config_pg["password"],
    ) as conn, conn.cursor() as cur:
        cur.execute(query)
        columnas = [desc.name for desc in cur.description]
        return [dict(zip(columnas, fila)) for fila in cur.fetchall()]


def crear_restricciones(session) -> None:
    restricciones = [
        "CREATE CONSTRAINT institucion_id IF NOT EXISTS "
        "FOR (n:Institucion) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT area_id IF NOT EXISTS "
        "FOR (n:Area) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT curso_id IF NOT EXISTS "
        "FOR (n:Curso) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT periodo_id IF NOT EXISTS "
        "FOR (n:Periodo) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT profesor_id IF NOT EXISTS "
        "FOR (n:Profesor) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT alumno_id IF NOT EXISTS "
        "FOR (n:Alumno) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT grupo_id IF NOT EXISTS "
        "FOR (n:Grupo) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT inscripcion_id IF NOT EXISTS "
        "FOR (n:Inscripcion) REQUIRE n.id IS UNIQUE",
        "CREATE CONSTRAINT pago_id IF NOT EXISTS "
        "FOR (n:Pago) REQUIRE n.id IS UNIQUE",
    ]
    for sentencia in restricciones:
        session.run(sentencia)


def _a_texto(valor) -> str:
    return str(valor)


def _a_json(valor):
    if valor is None:
        return None
    return json.dumps(valor, ensure_ascii=False)


# creacion de los nodos

def cargar_instituciones(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        "SELECT id, nombre, slug FROM institucion ORDER BY id",
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Institucion {id: row.id})
        SET n.nombre = row.nombre,
            n.slug = row.slug
        """,
        rows=filas,
    )
    return len(filas)


def cargar_areas(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT a.id, a.nombre, a.institucion_id
        FROM area a
        ORDER BY a.id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Area {id: row.id})
        SET n.nombre = row.nombre
        WITH n, row
        MATCH (i:Institucion {id: row.institucion_id})
        MERGE (i)-[:TIENE_AREA]->(n)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_cursos(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT c.id, c.clave, c.nombre, c.institucion_id, c.area_id
        FROM curso c
        ORDER BY c.id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
        fila["area_id"] = _a_texto(fila["area_id"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Curso {id: row.id})
        SET n.clave = row.clave, n.nombre = row.nombre
        WITH n, row
        MATCH (a:Area {id: row.area_id})
        MERGE (a)-[:OFRECE_CURSO]->(n)
        WITH n, row
        MATCH (i:Institucion {id: row.institucion_id})
        MERGE (i)-[:TIENE_CURSO]->(n)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_periodos(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT id, nombre, institucion_id, inscripcion_inicio, inscripcion_fin,
               fecha_inicio, fecha_fin
        FROM periodo
        ORDER BY id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
        for campo in ("inscripcion_inicio", "inscripcion_fin", "fecha_inicio", "fecha_fin"):
            fila[campo] = fila[campo].isoformat() if fila[campo] else None
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Periodo {id: row.id})
        SET n.nombre = row.nombre,
            n.inscripcion_inicio = row.inscripcion_inicio,
            n.inscripcion_fin = row.inscripcion_fin,
            n.fecha_inicio = row.fecha_inicio,
            n.fecha_fin = row.fecha_fin
        WITH n, row
        MATCH (i:Institucion {id: row.institucion_id})
        MERGE (i)-[:TIENE_PERIODO]->(n)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_profesores(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        "SELECT id, institucion_id, nombre_completo FROM profesor ORDER BY id",
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Profesor {id: row.id})
        SET n.nombre_completo = row.nombre_completo
        WITH n, row
        MATCH (i:Institucion {id: row.institucion_id})
        MERGE (i)-[:TIENE_PROFESOR]->(n)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_profesor_area(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT pa.profesor_id, pa.area_id
        FROM profesor_area pa
        ORDER BY pa.profesor_id, pa.area_id
        """,
    )
    for fila in filas:
        fila["profesor_id"] = _a_texto(fila["profesor_id"])
        fila["area_id"] = _a_texto(fila["area_id"])
    session.run(
        """
        UNWIND $rows AS row
        MATCH (p:Profesor {id: row.profesor_id})
        MATCH (a:Area {id: row.area_id})
        MERGE (p)-[:IMPARTE_EN_AREA]->(a)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_alumnos(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT id, institucion_id, matricula, nombre_completo, email
        FROM alumno
        ORDER BY id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Alumno {id: row.id})
        SET n.matricula = row.matricula,
            n.nombre_completo = row.nombre_completo,
            n.email = row.email
        WITH n, row
        MATCH (i:Institucion {id: row.institucion_id})
        MERGE (i)-[:TIENE_ALUMNO]->(n)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_grupos(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT id, institucion_id, curso_id, periodo_id, profesor_id,
               codigo_grupo, ubicacion, horario, cupo_maximo, cupo_ocupado,
               precio, estado
        FROM grupo
        ORDER BY id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
        fila["curso_id"] = _a_texto(fila["curso_id"])
        fila["periodo_id"] = _a_texto(fila["periodo_id"])
        fila["profesor_id"] = _a_texto(fila["profesor_id"])
        fila["precio"] = str(fila["precio"]) if fila["precio"] is not None else None
        fila["horario"] = _a_json(fila["horario"])
        fila["estado"] = str(fila["estado"]) if fila["estado"] is not None else None
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Grupo {id: row.id})
        SET n.codigo_grupo = row.codigo_grupo,
            n.ubicacion = row.ubicacion,
            n.horario = row.horario,
            n.cupo_maximo = row.cupo_maximo,
            n.cupo_ocupado = row.cupo_ocupado,
            n.precio = row.precio,
            n.estado = row.estado
        WITH n, row
        MATCH (c:Curso {id: row.curso_id})
        MERGE (c)-[:TIENE_GRUPO]->(n)
        WITH n, row
        MATCH (pe:Periodo {id: row.periodo_id})
        MERGE (pe)-[:ABRE_GRUPO]->(n)
        WITH n, row
        MATCH (p:Profesor {id: row.profesor_id})
        MERGE (n)-[:IMPARTIDO_POR]->(p)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_inscripciones(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT id, institucion_id, alumno_id, grupo_id, estado, motivo_baja,
               apartada_hasta, fecha_inscripcion, resultado
        FROM inscripcion_grupo
        ORDER BY id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
        fila["alumno_id"] = _a_texto(fila["alumno_id"])
        fila["grupo_id"] = _a_texto(fila["grupo_id"])
        fila["estado"] = str(fila["estado"]) if fila["estado"] is not None else None
        fila["apartada_hasta"] = (
            fila["apartada_hasta"].isoformat() if fila["apartada_hasta"] else None
        )
        fila["fecha_inscripcion"] = (
            fila["fecha_inscripcion"].isoformat()
            if fila["fecha_inscripcion"]
            else None
        )
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Inscripcion {id: row.id})
        SET n.estado = row.estado,
            n.motivo_baja = row.motivo_baja,
            n.apartada_hasta = row.apartada_hasta,
            n.fecha_inscripcion = row.fecha_inscripcion,
            n.resultado = row.resultado
        WITH n, row
        MATCH (a:Alumno {id: row.alumno_id})
        MERGE (a)-[:SE_INSCRIBE]->(n)
        WITH n, row
        MATCH (g:Grupo {id: row.grupo_id})
        MERGE (n)-[:EN_GRUPO]->(g)
        """,
        rows=filas,
    )
    return len(filas)


def cargar_pagos(session, config_pg) -> int:
    filas = consultar_todo(
        config_pg,
        """
        SELECT id, institucion_id, inscripcion_grupo_id, pasarela, metodo,
               pasarela_tx_id, referencia_pago, monto, monto_reembolsado,
               estado, fecha_vencimiento, fecha_pago
        FROM pago
        ORDER BY id
        """,
    )
    for fila in filas:
        fila["id"] = _a_texto(fila["id"])
        fila["institucion_id"] = _a_texto(fila["institucion_id"])
        fila["inscripcion_grupo_id"] = _a_texto(fila["inscripcion_grupo_id"])
        fila["monto"] = str(fila["monto"]) if fila["monto"] is not None else None
        fila["monto_reembolsado"] = (
            str(fila["monto_reembolsado"])
            if fila["monto_reembolsado"] is not None
            else None
        )
        fila["estado"] = str(fila["estado"]) if fila["estado"] is not None else None
        fila["metodo"] = str(fila["metodo"]) if fila["metodo"] is not None else None
        fila["fecha_vencimiento"] = (
            fila["fecha_vencimiento"].isoformat()
            if fila["fecha_vencimiento"]
            else None
        )
        fila["fecha_pago"] = (
            fila["fecha_pago"].isoformat() if fila["fecha_pago"] else None
        )
    session.run(
        """
        UNWIND $rows AS row
        MERGE (n:Pago {id: row.id})
        SET n.pasarela = row.pasarela,
            n.metodo = row.metodo,
            n.pasarela_tx_id = row.pasarela_tx_id,
            n.referencia_pago = row.referencia_pago,
            n.monto = row.monto,
            n.monto_reembolsado = row.monto_reembolsado,
            n.estado = row.estado,
            n.fecha_vencimiento = row.fecha_vencimiento,
            n.fecha_pago = row.fecha_pago
        WITH n, row
        MATCH (e:Inscripcion {id: row.inscripcion_grupo_id})
        MERGE (e)-[:GENERA_PAGO]->(n)
        """,
        rows=filas,
    )
    return len(filas)


# ---------- Orquestación ----------

CARGADORES = [
    ("instituciones", cargar_instituciones),
    ("areas", cargar_areas),
    ("cursos", cargar_cursos),
    ("periodos", cargar_periodos),
    ("profesores", cargar_profesores),
    ("profesor_area", cargar_profesor_area),
    ("alumnos", cargar_alumnos),
    ("grupos", cargar_grupos),
    ("inscripciones", cargar_inscripciones),
    ("pagos", cargar_pagos),
]


def main() -> int:
    try:
        config_pg = obtener_config_postgres()
    except ValueError as exc:
        print(f"Graph ETL falló: {exc}", file=sys.stderr)
        return 1

    driver = conectar_neo4j()
    try:
        with driver.session() as session:
            crear_restricciones(session)
            for nombre, cargador in CARGADORES:
                cantidad = cargador(session, config_pg)
                print(f"{nombre}: {cantidad} registros cargados al grafo.")
    except Exception as exc:
        print(f"Graph ETL falló ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1
    finally:
        driver.close()

    print("Graph ETL completado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())