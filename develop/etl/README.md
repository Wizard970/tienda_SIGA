# ETL de SIGA

Este servicio lee `develop/etl/data/siga_inscripciones_pagos.csv`, conserva las filas originales en staging y carga los datos normalizados en PostgreSQL.

## Requisitos

- Docker Desktop iniciado y Docker Compose disponible.
- El archivo `.env` en la raíz del repositorio, con la configuración de PostgreSQL.
- Ejecutar los comandos desde la raíz del repositorio.

No agregues credenciales al CSV ni las publiques en terminales compartidas.

## Ejecutar la carga

### Git Bash

```bash
docker compose --env-file ./.env -f ./develop/docker-compose.yml --profile etl run --build --rm etl
```

### PowerShell

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml --profile etl run --build --rm etl
```

El comando inicia el servicio puntual `etl`; Compose espera a que PostgreSQL esté saludable. No reinicia el resto del proyecto y elimina el contenedor ETL al terminar. Ejecutar el mismo archivo otra vez no duplica filas: el proceso reconoce el SHA-256 de una importación completada.

El ETL aplica automáticamente las migraciones de `develop/database/migrations`, carga el CSV en `etl.raw_inscription` y después inserta los datos en las tablas operativas. La carga operativa se realiza en una transacción; si falla, se revierte y la importación queda en staging para poder corregirla o reintentarla.

**Antes de ejecutar contra una base con datos que debas conservar, haz un respaldo.** El ETL no elimina el catálogo de demostración `siga-demo` ni otros datos existentes. Un archivo corregido con checksum diferente puede reutilizar entidades existentes solo si sus datos coinciden; si encuentra conflictos, cancela en lugar de sobrescribirlos.

## Generar y cargar datos ficticios desde CSV

Este CSV maestro es distinto del archivo de inscripciones existente. Contiene 15,000 filas: 1,000 para cada tabla operativa y 3,000 usuarios (alumno, profesor y coordinador por institución). Cada fila identifica la tabla y lleva el registro correspondiente en JSON. Las tablas internas de staging/manifiesto del ETL quedan excluidas.

Desde la raíz del repositorio en PowerShell, genera el archivo:

```powershell
python .\develop\etl\seed_demo_data.py generate
```

Después cárgalo en PostgreSQL:

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml --profile etl run --build --rm --entrypoint python etl seed_demo_data.py load
```

La carga valida el encabezado, el orden y el conteo por tabla antes de escribir; inserta dentro de una transacción y reporta los totales al finalizar. Usa identificadores estables y `ON CONFLICT DO NOTHING`, por lo que repetirla no duplica datos. En esta base los registros de prueba equivalentes ya existen: cargarlos desde el CSV los reconoce y conserva los conteos.

Los registros son ficticios. Las instituciones, alumnos, profesores y usuarios de prueba quedan desactivados; las cuentas usan correos `@example.test` y hashes derivados de secretos aleatorios que no se guardan. No hay contraseñas utilizables ni inicio de sesión para esas cuentas. La pantalla de login actual es solo una demostración y no autentica contra PostgreSQL. No ejecutes esto en producción.

## Transformaciones

- `apartada` se convierte en `apartado`; `suspendida`, en `suspendido`.
- Los horarios se guardan como JSONB, por ejemplo:

  ```json
  [{"dia":"lunes","inicio":"08:00","fin":"10:00"}]
  ```

- Los perfiles de alumno y profesor se crean sin cuentas de acceso ni contraseñas inventadas; quedan sin enlazar a un usuario.
- Se agrega el método de pago `efectivo` mediante migración.
- Los grupos nuevos usan provisionalmente el estado `abierto`. Se conserva el cupo declarado en el CSV; las diferencias con el conteo de inscripciones se reportan como advertencia.
- Las fechas de inicio y fin del curso quedan nulas. Las fechas de inscripción de periodos nuevos se obtienen de los extremos observados en el CSV.

Los logs muestran conteos y advertencias, no imprimen las filas. El staging sí contiene nombres y correos; no compartas ni publiques sus valores JSONB.

## Pruebas unitarias

Estas pruebas no conectan con PostgreSQL ni cargan datos.

### Con Docker (recomendado)

Desde la raíz del repositorio:

```bash
docker compose --env-file ./.env -f ./develop/docker-compose.yml --profile etl run --build --rm --no-deps --entrypoint python etl -m unittest -v test_etl.py test_seed_demo_data.py
```

En PowerShell, usa `.\.env` y `.\develop\docker-compose.yml` en lugar de las rutas con `/`.

Para comprobar la sintaxis de los módulos:

```bash
docker compose --env-file ./.env -f ./develop/docker-compose.yml --profile etl run --build --rm --no-deps --entrypoint python etl -m py_compile etl.py transform.py test_etl.py seed_demo_data.py test_seed_demo_data.py
```

### Con Python local

Desde la raíz del repositorio:

```bash
python -m pip install -r ./develop/etl/requirements.txt
cd ./develop/etl
python -m unittest -v test_etl.py test_seed_demo_data.py
python -m py_compile etl.py transform.py test_etl.py seed_demo_data.py test_seed_demo_data.py
```

La integración con PostgreSQL se valida ejecutando el comando de carga en una base aislada o de prueba. El comando de carga indicado arriba escribe en la base configurada por `.env`; no lo uses como prueba si no quieres modificar esa base.
