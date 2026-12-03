BEGIN;

INSERT INTO institucion (id, nombre, slug, plan)
VALUES (
    '10000000-0000-4000-8000-000000000001',
    'Institucion de demostracion',
    'siga-demo',
    'free'
)
ON CONFLICT (id) DO NOTHING;

INSERT INTO area (id, institucion_id, nombre)
VALUES
    (
        '20000000-0000-4000-8000-000000000001',
        '10000000-0000-4000-8000-000000000001',
        'Tecnologia'
    ),
    (
        '20000000-0000-4000-8000-000000000002',
        '10000000-0000-4000-8000-000000000001',
        'Administracion'
    )
ON CONFLICT (id) DO NOTHING;

INSERT INTO curso (id, institucion_id, area_id, clave, nombre, descripcion)
VALUES
    (
        '30000000-0000-4000-8000-000000000001',
        '10000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        'TEC-001',
        'Fundamentos de programacion',
        'Curso sintetico para validar el catalogo inicial.'
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        '10000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000002',
        'ADM-001',
        'Introduccion a la administracion',
        'Curso sintetico para validar el catalogo inicial.'
    )
ON CONFLICT (id) DO NOTHING;

INSERT INTO periodo (
    id,
    institucion_id,
    nombre,
    inscripcion_inicio,
    inscripcion_fin,
    fecha_inicio,
    fecha_fin
)
VALUES (
    '40000000-0000-4000-8000-000000000001',
    '10000000-0000-4000-8000-000000000001',
    'Periodo de demostracion',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP + INTERVAL '30 days',
    CURRENT_DATE + 31,
    CURRENT_DATE + 120
)
ON CONFLICT (id) DO NOTHING;

COMMIT;
