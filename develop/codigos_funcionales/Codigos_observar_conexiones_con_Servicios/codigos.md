# Verificación de Servicios y Creación de Buckets

1. **Estado de los contenedores (`docker compose ps`):** Verifica que los servicios (`postgres`, `redis`, `ministack` y `web`) estén activos y en estado `healthy`.

```bash
docker compose ps
```

2. **Respuesta del frontend (`curl -i localhost:8000/`):** Comprueba que la aplicación web responda con los encabezados HTTP y el HTML del sitio en el puerto `8000`.

```bash
curl -i localhost:8000/
```

3. **Balanceo de réplicas en el API (`curl localhost:8000/api`):** Consulta el endpoint del API para ver el `hostname` que responde; al repetir el comando debe alternar entre las 2 réplicas.

```bash
curl localhost:8000/api
```

4. **Salud de MiniStack (`curl localhost:4566/_ministack/health`):** Verifica que el servicio local compatible con AWS (MiniStack) esté operativo en el puerto `4566`.

```bash
curl localhost:4566/_ministack/health
```

5. **Conexión a PostgreSQL (`docker compose exec postgres psql ...`):** Ejecuta una consulta simple (`SELECT 1;`) dentro del contenedor `postgres` con el usuario `admin` y la base de datos `siga` para confirmar conectividad.

```bash
docker compose exec postgres psql -U admin -d siga -c "SELECT 1;"
```

6. **Logs de PgBouncer (`docker compose logs pgbouncer`):** Revisa los registros del pooler de conexiones para confirmar que no existan errores de autenticación.

```bash
docker compose logs pgbouncer
```

7. **Creación de buckets en MiniStack:** Ejecuta el CLI de AWS apuntando al endpoint local de MiniStack (`http://localhost:4566`) usando el archivo `.env` y `docker-compose.yml` para crear el bucket `siga-backups`.

```bash
docker compose --env-file ./.env -f ./docker-compose.yml exec ministack \
  aws --endpoint-url http://localhost:4566 s3 mb s3://siga-backups
```