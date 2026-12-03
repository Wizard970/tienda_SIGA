# Guía de trabajo: ETL del CSV de SIGA

## Instrucción para la IA que use este documento

Actúa como tutor técnico. El usuario quiere programar el ETL por sí mismo.

- No escribas el ETL completo ni entregues archivos de código terminados.
- Trabaja un paso a la vez: explica el objetivo, los conceptos, los criterios de aceptación y las pruebas de ese paso.
- Espera a que el usuario implemente el paso y comparta su resultado antes de continuar.
- Revisa el código del usuario con explicaciones concretas; señala errores y guía la corrección sin reemplazar el trabajo por una solución completa.
- Si hace falta una línea de ejemplo para aclarar una API, ofrece solo un ejemplo pequeño y pregunta antes de escribir código, salvo que el usuario lo solicite explícitamente.
- No inventes reglas de negocio, datos de personas ni fechas faltantes. Pregunta cuando un dato cambie el modelo o el significado de la carga.
- No muestres nombres, correos, credenciales u otros datos personales del CSV en logs, respuestas o ejemplos.
- Conserva los cambios existentes del repositorio y no borres volúmenes o datos sin advertirlo y pedir confirmación explícita.

El objetivo es que el usuario entienda y escriba cada etapa: lectura, validación, transformación, staging, carga relacional, idempotencia, pruebas y ejecución desde Docker.

## Objetivo del proyecto

Importar `develop/etl/data/siga_inscripciones_pagos.csv` a PostgreSQL mediante un proceso ETL:

1. **Extraer:** leer el CSV con streaming y codificación controlada.
2. **Transformar:** validar, normalizar y producir errores entendibles sin exponer PII.
3. **Cargar:** introducir filas primero en staging y luego en el modelo relacional, respetando llaves foráneas y transacciones.

El proceso deberá poder invocarse como un comando Docker. Después de probarlo manualmente, se podrá ajustar `develop/Launcher.sh` para invocarlo automáticamente cuando el archivo aún no se haya importado. Un reinicio normal no debe duplicar filas ni borrar datos.

## Tecnologías acordadas y razón

- **Python 3.13:** orquesta la extracción, validación, transformación, manejo de errores y reportes. La biblioteca estándar alcanza para leer CSV, fechas, decimales, UUID y JSON.
- **Psycopg 3:** conexión de PostgreSQL, transacciones y carga eficiente con `COPY`.
- **PostgreSQL 16:** staging, restricciones y transformaciones relacionales en el destino.
- **Docker Compose:** entorno reproducible; el ETL es un servicio puntual bajo el perfil `etl`.

Para más filas se debe leer el archivo por bloques o streaming, usar `COPY` a staging y transformar/cargar con consultas SQL por conjuntos. No almacenar todo el archivo en memoria. PySpark no es la recomendación inicial: no hay procesamiento distribuido y el destino es una sola instancia PostgreSQL. Reconsiderarlo solo si el volumen, las transformaciones y la infraestructura futura justifican un clúster.

## Configuración actual del repositorio

- Compose: `develop/docker-compose.yml`.
- Launcher: `develop/Launcher.sh`. Actualmente hace `down` y luego `up --build`; todavía **no invoca el ETL**.
- PostgreSQL monta `develop/database/init` en `/docker-entrypoint-initdb.d` y persiste datos en el volumen `postgres_data`.
- Los scripts iniciales solo se ejecutan cuando el directorio de datos de PostgreSQL está vacío. Un `docker compose up` posterior no vuelve a ejecutarlos.
- Se creó el servicio `etl` con perfil `etl`, imagen construida desde `develop/etl/Dockerfile`, Psycopg fijado en `develop/etl/requirements.txt`, host `postgres`, y el CSV montado como parte de `develop/etl` en solo lectura.
- `develop/etl/etl.py` conserva los valores originales en `etl.raw_inscription` y también carga las tablas operativas. Aplica las migraciones versionadas de `develop/database/migrations`, valida y transforma las filas, y no vuelve a insertar un archivo ya completado.
- La carga relacional aún requiere una prueba de integración contra PostgreSQL. No se debe ejecutar en producción con el superusuario de desarrollo.
- La ejecución manual prevista, desde la raíz del repositorio en PowerShell, es:

  `docker compose --env-file .\.env -f .\develop\docker-compose.yml --profile etl run --rm etl`

  En Git Bash/WSL se usan rutas con `/`.
- El CSV está en el directorio de datos; `.dockerignore` lo excluye de la imagen. El volumen del contenedor es de solo lectura, por lo que el primer reporte puede enviarse a stdout/stderr. Para producir archivos de salida, configurar más adelante un directorio dedicado escribible, sin hacer escribible todo el código fuente.
- La conexión del servicio actualmente usa las credenciales `POSTGRES_USER`/`POSTGRES_PASSWORD`, que son las del superusuario inicial. Esto es aceptable solo para aprendizaje local; antes de una aplicación real se necesita un rol ETL de mínimo privilegio y considerar las políticas RLS.

## Perfil observado del CSV

El archivo tiene 1,250 filas y 32 columnas. No fijar el programa a 1,250: debe procesar futuros archivos de tamaño distinto.

Columnas:

`inscripcion_id`, `institucion`, `institucion_slug`, `alumno_matricula`, `alumno_nombre`, `alumno_email`, `area`, `curso_clave`, `curso`, `grupo_codigo`, `periodo`, `profesor`, `ubicacion`, `horario`, `cupo_maximo`, `cupo_ocupado_grupo`, `precio_grupo`, `estado_inscripcion`, `resultado`, `motivo_baja`, `apartada_hasta`, `fecha_inscripcion`, `pago_id`, `pasarela`, `metodo`, `pasarela_tx_id`, `referencia_pago`, `monto`, `monto_reembolsado`, `estado_pago`, `fecha_vencimiento`, `fecha_pago`.

Observaciones verificadas sin mostrar datos personales:

- `inscripcion_id` y `pago_id` son UUID válidos y únicos en las 1,250 filas.
- Hay 3 instituciones, 4 áreas, 14 cursos, 3 periodos, 8 nombres de profesor, 72 grupos y 430 pares únicos de matrícula/correo de alumno.
- Los atributos descriptivos de cada grupo son consistentes entre sus filas.
- Las fechas presentes se pudieron interpretar como fechas ISO. Algunos campos de pago son legítimamente vacíos; tratarlos como nulos (`NULL`), no como la cadena vacía.
- `pasarela_tx_id` está vacío en algunas filas; `referencia_pago`, `fecha_vencimiento`, `fecha_pago` y `motivo_baja` también pueden estar vacíos.
- `horario` es texto con varios horarios separados por punto y coma, no JSON válido todavía.
- La consola puede representar mal caracteres acentuados. Verificar codificación del CSV y probar lectura UTF-8/UTF-8 con BOM sin imprimir PII.
- Existen 8 de 72 grupos cuyo `cupo_ocupado_grupo` no coincide con contar las inscripciones activas, apartadas y suspendidas.

## Decisiones de negocio ya comunicadas

- Cargar perfiles de personas sin inventar credenciales de inicio de sesión. Más adelante se proporcionará un CSV más completo.
- No dividir ni reinterpretar todavía `alumno_nombre`; conservar el nombre original tal como llega hasta que exista una fuente más completa.
- Guardar `resultado` asociado a la inscripción.
- Si no hay estado de grupo en el CSV, usar provisionalmente `abierto` y reportar que se aplicó ese valor por defecto.
- Conservar `cupo_ocupado_grupo` declarado en el CSV; generar una advertencia/reporte para las discrepancias, no recalcular ni alterar el dato en silencio.
- Convertir el texto de `horario` a JSON. Antes de fijar el formato JSON definitivo, acordar cómo representar cada día, hora inicial y hora final; preservar el dato de origen en staging para poder corregir la transformación.
- Para cada periodo, tomar temporalmente el mínimo y el máximo observados de `fecha_inscripcion` como inicio y fin de inscripción. Son límites observados en el archivo, no evidencia de las fechas comerciales reales:
  - `2026-1`: `2025-12-12` a `2026-01-08`.
  - `2026-2`: `2026-07-17` a `2026-08-13`.
  - `2027-1`: `2026-10-17` a `2026-11-26`.
- No se conocen las fechas de inicio/fin de los cursos. El usuario aceptó que sean nulas temporalmente y se completen con otra fuente.
- El usuario aceptó reemplazar la institución sintética de la prueba anterior una vez que el ETL esté listo, pero **el volumen actual no se ha borrado**. No hacer el borrado como parte del desarrollo rutinario ni sin confirmación y respaldo.

## Decisiones cerradas y salvaguardas pendientes

1. Los perfiles de alumno y profesor se guardan sin inventar cuentas de acceso: la migración permite `usuario_id` nulo y agrega los datos de perfil. Se podrán enlazar con cuentas cuando exista esa información.
2. `resultado` se guarda en la inscripción; el enum `metodo_pago` se amplía con `efectivo` mediante migración.
3. `apartada` y `suspendida` se transforman explícitamente a `apartado` y `suspendido`. Los horarios se convierten en arreglos JSONB con `dia`, `inicio` y `fin`; el texto fuente se conserva en staging.
4. Los periodos nuevos usan los extremos observados de `fecha_inscripcion`; `fecha_inicio` y `fecha_fin` quedan nulos hasta recibir fechas del curso. Los grupos usan el estado provisional `abierto` y conservan el cupo declarado, aunque difiera del conteo de inscripciones.
5. El ETL no elimina el catálogo `siga-demo` ni otros datos existentes. El reemplazo elegido requiere respaldo verificable y una operación selectiva aparte; no se borra el volumen.
6. La ejecución Compose es solo para desarrollo local: usa credenciales de superusuario y omite las políticas RLS. Para producción faltan rol ETL de mínimo privilegio y contexto tenant comprobado.

## Plan de desarrollo guiado

Los pasos 1 a 6 están implementados en el ETL y su migración. El paso 7 requiere integración con PostgreSQL; el paso 8 (invocación desde Launcher) continúa pendiente y el comando es manual.

### Paso 1: contrato de entrada

- Inspeccionar encabezados con `csv.DictReader`; comprobar que estén los campos esperados, detectar duplicados/columnas faltantes y no depender del número fijo de filas.
- Elegir y documentar la codificación real; no “arreglar” texto acentuado con reemplazos que pierdan información.
- Definir de manera explícita qué columnas permiten vacío y a qué tipo de destino se convierten.
- Criterio: se puede leer el archivo en streaming y producir únicamente conteos de filas/columnas, sin imprimir PII.

### Paso 2: validación pura, sin base de datos

- Validar por fila: UUID, fechas, decimales, enteros, campos requeridos, categorías permitidas y límites compatibles con el esquema.
- Validar reglas entre columnas: reembolsado no mayor que monto; estados de pago compatibles con presencia/ausencia de fechas cuando la regla sea confirmada; cupo ocupado dentro del máximo; IDs únicos; coherencia de claves naturales.
- Diferenciar error fatal de advertencia. Errores fatales deben impedir la carga; advertencias se cuentan y se explican sin datos personales.
- Mostrar número de fila, columna, tipo de error y valor redactado/anonimizado cuando sea necesario.
- Criterio: pruebas con filas válidas e inválidas cubren UUID/formato, nulos, fechas, enums y duplicados.

### Paso 3: transformaciones puras

- Normalizar únicamente lo aprobado: estados de inscripción, `efectivo`, estado de grupo por defecto y JSON de horarios.
- No dividir `alumno_nombre` ni inventar contraseñas, nombres de usuario, IDs de profesor o datos de calendario.
- Usar `Decimal` para montos y tipos fecha/hora conscientes de zona cuando corresponda; no `float` para dinero.
- Criterio: cada transformación es determinista, tiene pruebas y produce un resumen de valores convertidos y rechazados.

### Paso 4: cerrar los cambios necesarios al esquema

- Elegir cómo conservar perfiles sin autenticación y relaciones a alumnos/profesores, sin fabricar credenciales.
- Definir la columna/tabla de resultado por inscripción.
- Acordar cómo agregar el método `efectivo`.
- Permitir fechas de curso nulas de forma controlada y usar la ventana observada de inscripciones acordada.
- Considerar guardar IDs de origen, hash del archivo, nombre lógico del origen y estado/conteos de la importación.
- Aplicar cambios mediante migraciones versionadas. No asumir que cambiar `01_extensions.sql`, `02_schema.sql` o `03_seed.sql` afectará un volumen que ya fue inicializado.
- Criterio: crear una base limpia con las migraciones y verificar constraints, índices, enums y políticas RLS.

### Paso 5: tabla de staging e idempotencia

- Crear una tabla staging para conservar las columnas originales (y metadatos de importación/fila) antes de transformarlas.
- Mantener la extracción en streaming y aprovechar `COPY` de Psycopg para cargar staging en bloques; no construir un `INSERT` concatenando CSV ni SQL.
- Diseñar una tabla/manifiesto de importaciones con checksum SHA-256 del archivo, estado, marcas de tiempo y conteos. Un checksum ya completado debe permitir saltar una repetición idéntica.
- Usar las claves existentes para detectar duplicados: UUID de inscripción y pago; institution slug, matrícula, curso/periodo/grupo como claves naturales, con alcance por institución cuando aplique.
- Definir explícitamente comportamiento ante reintento, mismo archivo, archivo corregido y cargas parciales. No usar `ON CONFLICT DO NOTHING` indiscriminadamente porque puede ocultar datos distintos.
- Criterio: ejecutar dos veces el mismo archivo no duplica filas y un fallo no deja una carga parcialmente confirmada.

### Paso 6: carga normalizada y transacciones

- Cargar en orden de dependencias: instituciones; perfiles/cuentas elegidos; áreas; cursos; periodos; profesores/grupos; alumnos; inscripciones; pagos.
- Resolver IDs mediante claves naturales estables y validar que todas las referencias encuentren exactamente una entidad.
- Insertar/actualizar cada unidad de importación transaccionalmente. Marcar éxito en el manifiesto solo al completar el `COMMIT`; registrar fallo y propagar error en caso contrario.
- Para RLS, procesar por institución con el contexto tenant establecido de forma transaccional, una vez implementado el rol apropiado.
- Criterio: constraints y FK se cumplen, conteos de staging/destino concuerdan y hay rollback comprobable.

### Paso 7: pruebas de integración

- Usar una base o volumen de prueba aislado; nunca borrar el volumen del usuario para probar.
- Probar importación completa, duplicado del mismo archivo, CSV con errores, fallo intermedio y reintento.
- Comprobar conteos por institución/estado, montos agregados sin PII, claves foráneas, cupos declarados, métodos de pago y estados transformados.
- Confirmar qué registros van a staging por no tener todavía identidad completa.
- Criterio: repetir la prueba produce los mismos conteos y no altera datos inesperadamente.

### Paso 8: invocación por Compose y Launcher

- Probar manualmente primero con:

  `docker compose --env-file .\.env -f .\develop\docker-compose.yml --profile etl run --rm etl`

- Mantener el ETL fuera del `up` normal mientras se desarrolla. El perfil permite ejecutarlo como trabajo puntual y Compose espera la salud de PostgreSQL.
- Luego ajustar `develop/Launcher.sh` de modo que:
  1. Inicie la pila en segundo plano (`up -d --build`) sin borrar volúmenes.
  2. Espere la disponibilidad de PostgreSQL mediante healthcheck/Compose.
  3. Ejecute el ETL como comando puntual.
  4. Propague un código de error distinto de cero si falla; no continuar como si hubiera tenido éxito.
  5. Opcionalmente siga los logs después de completar la importación.
- El launcher puede invocar el comando en cada arranque si el ETL consulta su manifiesto persistente y omite correctamente el checksum ya importado. No depender solo de un archivo bandera local que se pierda fuera del volumen.
- Criterio: primer inicio inicializa la base y carga el archivo; reinicio conserva la información y no duplica; error del ETL se ve claramente en terminal.

## Alcance implementado actualmente

La lectura acepta UTF-8 y UTF-8 con BOM, requiere las 32 columnas conocidas y procesa el CSV en streaming. Primero conserva cada fila sin transformar en `etl.raw_inscription`; luego una transacción carga instituciones, áreas, cursos, periodos, perfiles de alumno/profesor, grupos, inscripciones y pagos. Los errores de validación no imprimen valores personales.

El manifiesto registra el SHA-256, conteo y estado. Si falla la carga relacional, la transacción operativa se revierte y el manifiesto queda en staging para reintentar. Un archivo ya completado se omite; un archivo corregido con checksum distinto solo reutiliza entidades existentes si sus datos coinciden, y aborta ante conflictos en vez de sobrescribirlos.

La migración `001_operational_etl.sql` se aplica automáticamente al ejecutar el ETL. Los registros de `siga-demo` no se eliminan. La carga aún requiere validación de integración contra PostgreSQL antes de considerarse verificada.

Para ejecutar pruebas unitarias del contrato CSV desde `develop/etl`:

`python -m unittest -v test_etl.py`

La ejecución Docker manual se mantiene como se indica arriba. Para inspeccionar el estado, consulta `etl.import_manifest`; evita seleccionar o compartir el JSONB completo de staging porque contiene datos personales.

## Privacidad y seguridad de datos

- El CSV incluye nombres y correos. No imprimir filas, no incluir muestras reales en documentación/tests y no registrar contraseñas.
- No subir el CSV si contiene información personal real. Revisar `.gitignore` y el estado de Git antes de hacer commit.
- Mantener `.env` fuera del repositorio. No copiar secretos al CSV, imagen, logs o documentación.
- La configuración existente es de desarrollo, no de producción.

## Forma de colaboración esperada

El desarrollo por defecto es guiado y avanza un paso a la vez. No inventar datos para cuentas, fechas del curso ni identidades. Nunca eliminar el volumen o el catálogo sintético sin respaldo y confirmación explícita de la operación concreta. En cada vuelta:

1. El usuario comparte su implementación y salida de pruebas.
2. La IA la revisa y explica por qué algo funciona o falla.
3. La IA pide solo el siguiente cambio necesario.
4. No editar archivos fuera del alcance que pidió el usuario.

