# SIGA — sitio web

React 19 + Vite + Tailwind CSS v4. En Docker se compila y se sirve con nginx (servicio `web`).

## Con Docker (recomendado)
Desde la carpeta raíz del proyecto: `docker compose --env-file .env -f develop/docker-compose.yml up -d --build` y abrir http://localhost:8000

## En local (sin Docker)
```bash
pnpm install
pnpm dev        # http://localhost:5173 ; /api se envía a http://localhost:8000
pnpm typecheck
```
El indicador "Estado del servicio" del pie y del panel consulta `/api`: necesita la pila de Docker arriba.
Para apuntar a otro destino: `API_TARGET=http://host:puerto pnpm dev`.
