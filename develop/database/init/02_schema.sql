BEGIN;

CREATE TYPE rol_usuario AS ENUM (
    'admin',
    'coordinador'
);

CREATE TYPE estado_grupo AS ENUM (
    'abierto',
    'lleno',
    'en_curso',
    'finalizado',
    'cancelado'
);

CREATE TYPE estado_inscripcion AS ENUM (
    'apartado',
    'activa',
    'suspendido',
    'cancelada',
    'baja',
    'expirada'
);

CREATE TYPE metodo_pago AS ENUM (
    'tarjeta',
    'spei',
    'oxxo'
);

CREATE TYPE estado_pago AS ENUM (
    'pendiente',
    'pagado',
    'fallido',
    'vencido',
    'reembolsado'
);

CREATE TABLE institucion (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre VARCHAR(150) NOT NULL,
    slug VARCHAR(150) UNIQUE,
    plan VARCHAR(30) NOT NULL DEFAULT 'free',
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_institucion_plan CHECK (plan IN ('free', 'pro', 'enterprise'))
);

CREATE TABLE usuario (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    email VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nombre VARCHAR(80) NOT NULL,
    apellido_paterno VARCHAR(80) NOT NULL,
    apellido_materno VARCHAR(80),
    telefono VARCHAR(20),
    acepto_privacidad_at TIMESTAMPTZ,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_usuario_institucion_email UNIQUE (institucion_id, email),
    CONSTRAINT uq_usuario_institucion_id UNIQUE (institucion_id, id)
);

CREATE TABLE usuario_rol (
    institucion_id UUID NOT NULL,
    usuario_id UUID NOT NULL,
    rol rol_usuario NOT NULL,
    PRIMARY KEY (institucion_id, usuario_id, rol),
    CONSTRAINT fk_usuario_rol_usuario
        FOREIGN KEY (institucion_id, usuario_id)
        REFERENCES usuario(institucion_id, id)
        ON DELETE CASCADE
);

CREATE TABLE profesor (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    usuario_id UUID NOT NULL,
    especialidad VARCHAR(100),
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_profesor_institucion_id UNIQUE (institucion_id, id),
    CONSTRAINT uq_profesor_institucion_usuario UNIQUE (institucion_id, usuario_id),
    CONSTRAINT fk_profesor_usuario
        FOREIGN KEY (institucion_id, usuario_id)
        REFERENCES usuario(institucion_id, id)
        ON DELETE RESTRICT
);

CREATE TABLE alumno (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    usuario_id UUID NOT NULL,
    matricula VARCHAR(50) NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_alumno_institucion_matricula UNIQUE (institucion_id, matricula),
    CONSTRAINT uq_alumno_institucion_id UNIQUE (institucion_id, id),
    CONSTRAINT uq_alumno_institucion_usuario UNIQUE (institucion_id, usuario_id),
    CONSTRAINT fk_alumno_usuario
        FOREIGN KEY (institucion_id, usuario_id)
        REFERENCES usuario(institucion_id, id)
        ON DELETE RESTRICT
);

CREATE TABLE area (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    nombre VARCHAR(100) NOT NULL,
    CONSTRAINT uq_area_institucion_nombre UNIQUE (institucion_id, nombre),
    CONSTRAINT uq_area_institucion_id UNIQUE (institucion_id, id)
);

CREATE TABLE profesor_area (
    institucion_id UUID NOT NULL,
    profesor_id UUID NOT NULL,
    area_id UUID NOT NULL,
    PRIMARY KEY (institucion_id, profesor_id, area_id),
    CONSTRAINT fk_profesor_area_profesor
        FOREIGN KEY (institucion_id, profesor_id)
        REFERENCES profesor(institucion_id, id)
        ON DELETE CASCADE,
    CONSTRAINT fk_profesor_area_area
        FOREIGN KEY (institucion_id, area_id)
        REFERENCES area(institucion_id, id)
        ON DELETE CASCADE
);

CREATE TABLE coordinador_area (
    institucion_id UUID NOT NULL,
    usuario_id UUID NOT NULL,
    area_id UUID NOT NULL,
    PRIMARY KEY (institucion_id, usuario_id, area_id),
    CONSTRAINT fk_coordinador_area_usuario
        FOREIGN KEY (institucion_id, usuario_id)
        REFERENCES usuario(institucion_id, id)
        ON DELETE CASCADE,
    CONSTRAINT fk_coordinador_area_area
        FOREIGN KEY (institucion_id, area_id)
        REFERENCES area(institucion_id, id)
        ON DELETE CASCADE
);

CREATE TABLE curso (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    area_id UUID NOT NULL,
    clave VARCHAR(30) NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    descripcion TEXT,
    minutos_apartado INT NOT NULL DEFAULT 15,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_curso_institucion_clave UNIQUE (institucion_id, clave),
    CONSTRAINT uq_curso_institucion_id UNIQUE (institucion_id, id),
    CONSTRAINT chk_curso_minutos_apartado CHECK (minutos_apartado > 0),
    CONSTRAINT fk_curso_area
        FOREIGN KEY (institucion_id, area_id)
        REFERENCES area(institucion_id, id)
        ON DELETE RESTRICT
);

CREATE TABLE periodo (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    nombre VARCHAR(50) NOT NULL,
    inscripcion_inicio TIMESTAMPTZ NOT NULL,
    inscripcion_fin TIMESTAMPTZ NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    CONSTRAINT uq_periodo_institucion_nombre UNIQUE (institucion_id, nombre),
    CONSTRAINT uq_periodo_institucion_id UNIQUE (institucion_id, id),
    CONSTRAINT chk_periodo_fechas CHECK (
        fecha_fin >= fecha_inicio
        AND inscripcion_fin >= inscripcion_inicio
    )
);

CREATE TABLE grupo (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    curso_id UUID NOT NULL,
    periodo_id UUID NOT NULL,
    profesor_id UUID NOT NULL,
    codigo_grupo VARCHAR(30) NOT NULL,
    ubicacion VARCHAR(100),
    horario JSONB NOT NULL DEFAULT '[]'::jsonb,
    cupo_maximo INT NOT NULL,
    cupo_ocupado INT NOT NULL DEFAULT 0,
    precio DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    estado estado_grupo NOT NULL DEFAULT 'abierto',
    CONSTRAINT uq_grupo_institucion_periodo_codigo
        UNIQUE (institucion_id, periodo_id, codigo_grupo),
    CONSTRAINT uq_grupo_institucion_id UNIQUE (institucion_id, id),
    CONSTRAINT chk_grupo_cupo
        CHECK (cupo_maximo > 0 AND cupo_ocupado BETWEEN 0 AND cupo_maximo),
    CONSTRAINT chk_grupo_precio CHECK (precio >= 0),
    CONSTRAINT fk_grupo_curso
        FOREIGN KEY (institucion_id, curso_id)
        REFERENCES curso(institucion_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_grupo_periodo
        FOREIGN KEY (institucion_id, periodo_id)
        REFERENCES periodo(institucion_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_grupo_profesor
        FOREIGN KEY (institucion_id, profesor_id)
        REFERENCES profesor(institucion_id, id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_grupo_institucion_estado
    ON grupo(institucion_id, estado);

CREATE TABLE inscripcion_grupo (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    alumno_id UUID NOT NULL,
    grupo_id UUID NOT NULL,
    estado estado_inscripcion NOT NULL DEFAULT 'apartado',
    motivo_baja TEXT,
    apartada_hasta TIMESTAMPTZ,
    fecha_inscripcion TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_inscripcion_institucion_id UNIQUE (institucion_id, id),
    CONSTRAINT fk_inscripcion_alumno
        FOREIGN KEY (institucion_id, alumno_id)
        REFERENCES alumno(institucion_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_inscripcion_grupo
        FOREIGN KEY (institucion_id, grupo_id)
        REFERENCES grupo(institucion_id, id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_inscripcion_institucion_grupo_estado
    ON inscripcion_grupo(institucion_id, grupo_id, estado);
CREATE INDEX idx_inscripcion_alumno_estado
    ON inscripcion_grupo(alumno_id, estado);
CREATE UNIQUE INDEX uq_inscripcion_vigente
    ON inscripcion_grupo(alumno_id, grupo_id)
    WHERE estado IN ('apartado', 'activa', 'suspendido');
CREATE INDEX idx_apartados_vencidos
    ON inscripcion_grupo(apartada_hasta)
    WHERE estado = 'apartado';

CREATE TABLE pago (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institucion_id UUID NOT NULL REFERENCES institucion(id) ON DELETE RESTRICT,
    inscripcion_grupo_id UUID NOT NULL,
    pasarela VARCHAR(30) NOT NULL,
    metodo metodo_pago NOT NULL,
    pasarela_tx_id VARCHAR(150),
    referencia_pago VARCHAR(60),
    monto DECIMAL(10, 2) NOT NULL,
    monto_reembolsado DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    estado estado_pago NOT NULL DEFAULT 'pendiente',
    fecha_vencimiento TIMESTAMPTZ,
    fecha_pago TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_pago_pasarela_tx UNIQUE (pasarela, pasarela_tx_id),
    CONSTRAINT chk_pago_montos
        CHECK (monto >= 0 AND monto_reembolsado BETWEEN 0 AND monto),
    CONSTRAINT fk_pago_inscripcion
        FOREIGN KEY (institucion_id, inscripcion_grupo_id)
        REFERENCES inscripcion_grupo(institucion_id, id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_pago_institucion_estado
    ON pago(institucion_id, estado);
CREATE UNIQUE INDEX uq_pago_unico_pagado_por_inscripcion
    ON pago(inscripcion_grupo_id)
    WHERE estado = 'pagado';

ALTER TABLE institucion ENABLE ROW LEVEL SECURITY;
ALTER TABLE usuario ENABLE ROW LEVEL SECURITY;
ALTER TABLE usuario_rol ENABLE ROW LEVEL SECURITY;
ALTER TABLE profesor ENABLE ROW LEVEL SECURITY;
ALTER TABLE alumno ENABLE ROW LEVEL SECURITY;
ALTER TABLE area ENABLE ROW LEVEL SECURITY;
ALTER TABLE profesor_area ENABLE ROW LEVEL SECURITY;
ALTER TABLE coordinador_area ENABLE ROW LEVEL SECURITY;
ALTER TABLE curso ENABLE ROW LEVEL SECURITY;
ALTER TABLE periodo ENABLE ROW LEVEL SECURITY;
ALTER TABLE grupo ENABLE ROW LEVEL SECURITY;
ALTER TABLE inscripcion_grupo ENABLE ROW LEVEL SECURITY;
ALTER TABLE pago ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_aislado_institucion ON institucion
    USING (id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_usuario ON usuario
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_usuario_rol ON usuario_rol
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_profesor ON profesor
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_alumno ON alumno
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_area ON area
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_profesor_area ON profesor_area
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_coordinador_area ON coordinador_area
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_curso ON curso
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_periodo ON periodo
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_grupo ON grupo
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_inscripcion_grupo ON inscripcion_grupo
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);
CREATE POLICY tenant_aislado_pago ON pago
    USING (institucion_id = current_setting('app.institucion_id', true)::uuid)
    WITH CHECK (institucion_id = current_setting('app.institucion_id', true)::uuid);

COMMIT;
