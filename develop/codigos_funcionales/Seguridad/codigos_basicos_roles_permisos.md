# Roles y Permisos en PostgreSQL

1. **Rol para la aplicación web / Backend (`siga_app`):** Crea un rol con permiso de inicio de sesión (`LOGIN`) y contraseña, habilitándole el uso del esquema `public`, operaciones DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) sobre todas las tablas existentes y permisos sobre secuencias (`USAGE`, `SELECT`) para la generación de identificadores autoincrementales.

```sql
CREATE ROLE siga_app ;

GRANT USAGE ON SCHEMA public TO siga_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO siga_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO siga_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON  TABLES  TO siga_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES  TO siga_app;


CREATE user app_user with password 'holaquehace' ;
grant siga_app to app_user; 
```

2. **Rol para analistas de datos / Grafana (`siga_analista`):** Crea un rol de solo lectura con `LOGIN` y contraseña, otorgándole acceso al esquema `public` y únicamente permiso `SELECT` en todas las tablas para consultar datos y alimentar tableros o herramientas de BI sin riesgo de modificar o borrar registros.

```sql
CREATE ROLE siga_analista ;
GRANT USAGE ON SCHEMA public TO siga_analista;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO siga_analista;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES  TO siga_app;

CREATE user analista with password 'holaquehace2' ;
grant siga_analsta to analista; 
```