# tienda_SIGA

Proyecto educativo para simular la infraestructura de una tienda y practicar administracion de bases de datos.

> **Estado actual:** este repositorio configura servicios de infraestructura con Docker Compose, pero todavia no contiene el codigo de una tienda funcional. En el primer inicio de PostgreSQL se crean el esquema y datos sinteticos de catalogo; la aplicacion usa `traefik/whoami` como imagen de prueba por defecto.

## Requisitos

- Git para clonar el repositorio.
- Docker y Docker Compose v2:
  - **Windows:** Docker Desktop, con el motor iniciado y contenedores Linux habilitados (WSL 2 es la opcion recomendada).
  - **macOS:** Docker Desktop, con el motor iniciado.
  - **Linux:** Docker Engine y el complemento `docker compose`.
- Conexion a Internet la primera vez que se inicia el proyecto para descargar las imagenes.
- Los puertos indicados en [Servicios y puertos](#servicios-y-puertos) deben estar disponibles.

No es necesario instalar PostgreSQL, Redis, Node.js, Python ni Neo4j en el equipo: se ejecutan como contenedores. Se recomienda una version reciente de Docker Compose v2; la configuracion se valido con Compose 2.31.

## Clonar el repositorio

```bash
git clone https://github.com/Wizard970/tienda_SIGA.git
cd tienda_SIGA
```

Ejecuta los comandos de Compose desde la carpeta raiz del repositorio. Si usas VS Code, abre esa carpeta como tu espacio de trabajo.

## Configurar las variables de entorno

Compose necesita variables para inicializar PostgreSQL y configurar la aplicacion. El archivo `.env` contiene credenciales locales y no se versiona. Al clonar el proyecto, crea una copia de la plantilla:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
notepad .env
```

**macOS, Linux, Git Bash o WSL**

```bash
cp .env.example .env
```

Edita `.env` en la raiz y sustituye los valores de ejemplo por valores locales propios:

| Variable | Obligatoria | Para que se usa |
| --- | --- | --- |
| `POSTGRES_USER` | Si | Usuario administrador inicial de PostgreSQL. |
| `POSTGRES_PASSWORD` | Si | Contrasena de ese usuario. Debe ser no vacia. |
| `POSTGRES_DB` | Si | Nombre de la base de datos que PostgreSQL crea al inicializarse. |
| `WEBHOOK_SECRET` | Recomendada | Compose la espera y la pasa como variable de entorno; el `whoami` de prueba no implementa un webhook real. |
| `INTERNAL_TOKEN` | Recomendada | Compose la espera y la pasa como variable de entorno; el `whoami` de prueba no implementa autenticacion interna. |
| `APP_IMAGE` | No | Imagen de la aplicacion. Si se omite, Compose usa `traefik/whoami`. |

La plantilla incluye valores de ejemplo solo para desarrollo local. Cambia las contrasenas y secretos antes de usar una aplicacion propia; no reutilices esos valores en produccion ni compartas el archivo `.env`. Evita dejar vacia `POSTGRES_PASSWORD`: de lo contrario, PostgreSQL termina con el error `Database is uninitialized and superuser password is not specified`.

El `.gitignore` excluye `.env` para evitar publicar credenciales. No quites esa regla ni subas tu archivo local al repositorio.

## Iniciar el proyecto

Comprueba primero que Docker esta activo:

```bash
docker info
docker compose version
```

Valida que Compose encuentra el archivo de variables y que la configuracion es correcta:

**Windows PowerShell**

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml config --quiet
```

**macOS, Linux, Git Bash o WSL**

```bash
docker compose --env-file .env -f develop/docker-compose.yml config --quiet
```

Si no aparece un error, puedes descargar las imagenes por adelantado (opcional) y levantar los servicios en segundo plano:

**Windows PowerShell**

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml pull
docker compose --env-file .\.env -f .\develop\docker-compose.yml up -d
```

**macOS, Linux, Git Bash o WSL**

```bash
docker compose --env-file .env -f develop/docker-compose.yml pull
docker compose --env-file .env -f develop/docker-compose.yml up -d
```

`up -d` descarga las imagenes que falten, crea las redes y contenedores y deja los servicios ejecutandose en segundo plano. No hay un Dockerfile que compilar en la configuracion actual.

### Usar el Launcher

`develop/Launcher.sh` es un script Bash que busca el Compose junto al propio script, carga el `.env` de la raiz, baja los contenedores del proyecto y despues ejecuta `up --build` en primer plano. Esto reconstruye la web si cambiaste su codigo.

Desde Git Bash, WSL, macOS o Linux, situado en la raiz:

```bash
bash ./develop/Launcher.sh
```

El Launcher reinicia los contenedores existentes antes de iniciarlos y mantiene la terminal mostrando los registros. Para una ejecucion en segundo plano que no detenga primero el proyecto, usa el comando `docker compose ... up -d` de la seccion anterior. En PowerShell tambien puedes usar directamente ese comando; no necesitas Bash.

## Comprobar el estado y ver registros

Ejecuta desde la raiz del repositorio:

**Windows PowerShell**

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml ps
docker compose --env-file .\.env -f .\develop\docker-compose.yml logs -f
```

**macOS, Linux, Git Bash o WSL**

```bash
docker compose --env-file .env -f develop/docker-compose.yml ps
docker compose --env-file .env -f develop/docker-compose.yml logs -f
```

Para seguir los registros de un solo servicio, agrega su nombre, por ejemplo `logs -f postgres`. Para dejar de seguir los registros sin detener los servicios, pulsa `Ctrl+C` cuando estes ejecutando `logs -f`.

## Servicios y puertos

Abre estos servicios en el navegador cuando los contenedores esten iniciados:

| Servicio | Direccion local | Funcion |
| --- | --- | --- |
| Entrada web (CDN simulado) | <http://localhost:8000> | Entrada al flujo CDN -> WAF -> balanceador -> aplicacion de prueba. |
| Grafana | <http://localhost:3000> | Interfaz de monitoreo. La imagen oficial suele iniciar con `admin` / `admin` y pedir cambiar la contrasena. |
| Prometheus | <http://localhost:9090> | Monitoreo; la configuracion actual solo consulta al propio Prometheus. |
| Stackport | <http://localhost:8080> | Consola visual de MiniStack. |
| Neo4j Browser | <http://localhost:7474> | Interfaz de Neo4j; Bolt escucha en el puerto `7687`. |
| MiniStack | <http://localhost:4566> | Endpoint local para servicios estilo AWS. |
| Pasarela simulada | <http://localhost:9091> | Servicio de prueba, no procesa pagos reales. |
| PostgreSQL | `localhost:1654` | Puerto para conectarse desde el equipo anfitrion; dentro de Docker usa `5432`. |

Redis y PgBouncer son accesibles desde las redes internas de Docker, no mediante un puerto publicado en el equipo anfitrion. Si un puerto ya esta ocupado, cambia el **lado izquierdo** de la asignacion `puerto-anfitrion:puerto-contenedor` en `develop/docker-compose.yml`. Por ejemplo, `8000:80` se puede cambiar a `8001:80` y se accederia por `http://localhost:8001`.

## Que hace cada parte

- **PostgreSQL 16:** base relacional principal.
- **PgBouncer:** intermediario de conexiones entre la aplicacion y PostgreSQL.
- **Redis 7:** servicio de datos en memoria.
- **Neo4j 5:** base de datos de grafos.
- **MiniStack y Stackport:** simulacion local de servicios AWS y una consola para inspeccionarlos.
- **CDN, WAF y ALB:** contenedores Nginx/ModSecurity que simulan la entrada publica, filtrado y balanceo hacia la aplicacion.
- **Aplicacion:** por defecto es `traefik/whoami`, un servicio de demostracion. No implementa catalogo, compras, pagos ni logica SIGA.
- **Pasarela de pago:** otro `whoami` de demostracion; no es una pasarela real.
- **Prometheus y Grafana:** herramientas de monitoreo. No hay paneles ni integracion de metricas de la aplicacion preconfigurados.

Compose crea varias redes para separar trafico publico, aplicacion, datos y bases de datos. Tambien crea volumenes con nombre para PostgreSQL, Redis y Neo4j.

### Sustituir la aplicacion de prueba

Para usar una imagen propia, asignala a `APP_IMAGE` en `.env` y confirma que el contenedor escuche en el puerto `3000`: el balanceador envia las solicitudes a `app:3000`. La imagen de prueba usa `WHOAMI_PORT_NUMBER=3000`; una aplicacion propia puede necesitar otra configuracion. Tambien tendras que implementar en esa aplicacion la conexion a PostgreSQL/PgBouncer, Redis o MiniStack si los necesitas, y definir su esquema y datos iniciales.

## Datos y carga inicial

En el primer inicio, si el volumen `postgres_data` esta vacio, la imagen oficial de PostgreSQL ejecuta en orden los scripts de `develop/database/init`: `01_extensions.sql`, `02_schema.sql` y `03_seed.sql`. Esto crea las tablas y agrega una institucion, areas, cursos y un periodo sinteticos; no crea usuarios ni contrasenas de prueba. Los scripts de inicializacion solo se ejecutan una vez por volumen. `Launcher.sh` conserva el volumen al bajar y volver a levantar los contenedores, asi que no duplica datos ni reinicia la base.

Para cambiar un esquema que ya fue inicializado, agrega una migracion SQL versionada en lugar de editar los scripts iniciales y esperar que se vuelvan a ejecutar.

El esquema incluye politicas RLS por institucion, pero la configuracion actual conecta con `POSTGRES_USER`, que es administrador y puede omitir esas politicas. Antes de conectar una aplicacion real, crea un rol de minimo privilegio y configura la institucion en cada transaccion. Asimismo, `cupo_ocupado` aun no se sincroniza automaticamente con las inscripciones; la logica de reservas debe actualizarlo de forma transaccional antes de habilitar inscripciones reales.

`pgloader` sigue siendo opcional bajo el perfil `carga`, pero necesita `develop/database/creacion.load` y la fuente de datos correspondiente; ese archivo no esta incluido.

### ETL del CSV

El ETL y el CSV maestro de datos ficticios se ejecutan por separado. Los comandos siguientes se deben ejecutar desde la raiz del repositorio y requieren Docker Desktop iniciado y el archivo `.env` configurado.

#### Generar el CSV maestro

Este paso crea `develop/etl/data/demo_operational_seed.csv` con 1,000 registros por tabla operativa:

**Windows PowerShell**

```powershell
python .\develop\etl\seed_demo_data.py generate
```

**macOS, Linux, Git Bash o WSL**

```bash
python ./develop/etl/seed_demo_data.py generate
```

#### Cargar el CSV maestro en PostgreSQL

Despues de generar el archivo, ejecuta:

**Windows PowerShell**

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml --profile etl run --build --rm --entrypoint python etl seed_demo_data.py load
```

**macOS, Linux, Git Bash o WSL**

```bash
docker compose --env-file .env -f ./develop/docker-compose.yml --profile etl run --build --rm --entrypoint python etl seed_demo_data.py load
```

Compose inicia PostgreSQL si hace falta y espera a que este saludable. La carga valida el archivo, inserta sus filas en una transaccion y muestra el total de cada tabla. Es aditiva e idempotente: no borra datos y volver a ejecutarla no duplica los registros de prueba.

Para cargar el CSV original de inscripciones y pagos, ejecuta `docker compose --env-file .\.env -f .\develop\docker-compose.yml --profile etl run --build --rm etl` en PowerShell, o `docker compose --env-file .env -f ./develop/docker-compose.yml --profile etl run --build --rm etl` en Bash. Los detalles estan en [develop/etl/README.md](./develop/etl/README.md).

No se define un proceso que cree automaticamente colas SQS, buckets S3 u otros recursos en MiniStack. La configuracion tampoco cambia las credenciales de desarrollo por credenciales de produccion.

```text
|
├── development/
│   └── codigos_funcionales/      # Codigos para las metricas, seguridad y conexiones
|       └── Codigos_observar_conexiones_con_Servicios
```

La creacion de un bucket se encuentra en codigos funcionales:
funcionales -> codigos_observar_conexiones.

Los datos de PostgreSQL, Redis y Neo4j persisten en volumenes con nombre al recrear contenedores. Como en cualquier entorno local, haz respaldos antes de cambios destructivos y no uses esta configuracion como almacenamiento de produccion.

## Ejecucion de ETL para neo4j

Para ejecutar los scripts para transformar llos datos a un modelo no sql
1.-Tener levantado el proyecto y haber ejecutado el comando ETL del csv (paso anterior)
2.- Escribir el siguiente comando:
```bash
docker compose --env-file ./develop/.env -f ./develop/docker-compose.yml --profile graph-etl run --build --rm graph-etl 
```

## Detener y limpiar

Para detener y eliminar contenedores y redes sin pedir borrar los volumenes con nombre:

**Windows PowerShell**

```powershell
docker compose --env-file .\.env -f .\develop\docker-compose.yml down
```

**macOS, Linux, Git Bash o WSL**

```bash
docker compose --env-file .env -f develop/docker-compose.yml down
```

Para borrar tambien los volumenes y sus datos, agrega `-v` a `down`. **Esto es destructivo:** elimina los datos persistidos de PostgreSQL, Redis y Neo4j. No lo uses como forma habitual de volver a ejecutar los scripts iniciales.

## Seguridad y uso previsto

Esta configuracion es para desarrollo y demostracion, no para produccion. PostgreSQL, Neo4j y otros servicios publican puertos en el anfitrion; Neo4j tiene `NEO4J_AUTH=none`; las credenciales AWS son valores de prueba; y el WAF, CDN y pasarela son simulaciones. No expongas estos puertos a Internet ni uses datos o secretos reales de produccion.