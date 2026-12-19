-- Esquema inicial de Ruta Segura (PostgreSQL + PostGIS)

-- Usuarios (privados: nunca se exponen en reportes públicos)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    device_hash VARCHAR(128) UNIQUE NOT NULL,
    reputation_score NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    total_reports INTEGER NOT NULL DEFAULT 0,
    verified_reports INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Capa en vivo: reportes temporales con vencimiento y puntaje de confianza
CREATE TABLE IF NOT EXISTS live_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    reporter_id UUID REFERENCES users(id) ON DELETE SET NULL,
    modality VARCHAR(40) NOT NULL,         -- raponazo, atraco_armado, cosquilleo, hurto_moto, hurto_bici, zona_sospechosa
    transport_mode VARCHAR(20) NOT NULL,   -- peaton, bici, moto, carro, todos
    severity SMALLINT NOT NULL DEFAULT 2 CHECK (severity BETWEEN 1 AND 3),
    description VARCHAR(240),
    location GEOGRAPHY(POINT, 4326) NOT NULL,
    reporter_gps_distance_m NUMERIC(8, 2), -- distancia entre GPS del usuario y punto marcado
    trust_score NUMERIC(4, 2) NOT NULL DEFAULT 0.50,
    confirmations_yes INTEGER NOT NULL DEFAULT 0,
    confirmations_no INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

-- Confirmación cruzada estilo Waze ("¿Sigues viendo riesgo aquí? Sí / No")
CREATE TABLE IF NOT EXISTS report_confirmations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID NOT NULL REFERENCES live_reports(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    still_present BOOLEAN NOT NULL,
    voter_distance_m NUMERIC(8, 2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (report_id, user_id)
);

-- Capa histórica: estadísticas agregadas (sin direcciones exactas de residencias)
CREATE TABLE IF NOT EXISTS historical_zones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    city VARCHAR(80) NOT NULL DEFAULT 'Bogotá',
    locality VARCHAR(100) NOT NULL,
    neighborhood VARCHAR(120),
    modality VARCHAR(40) NOT NULL,
    transport_mode VARCHAR(20) NOT NULL DEFAULT 'todos',
    time_slot VARCHAR(20) NOT NULL,        -- madrugada, manana, tarde, noche
    incident_count INTEGER NOT NULL DEFAULT 1,
    risk_weight NUMERIC(5, 2) NOT NULL DEFAULT 1.00,
    centroid GEOGRAPHY(POINT, 4326) NOT NULL,
    radius_m INTEGER NOT NULL DEFAULT 250,
    source VARCHAR(120) DEFAULT 'Datos Abiertos',
    period_label VARCHAR(40),              -- ej: 2026-Q1
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Índices espaciales (consultas en milisegundos con ST_DWithin)
CREATE INDEX IF NOT EXISTS idx_live_reports_location
    ON live_reports USING GIST (location);

CREATE INDEX IF NOT EXISTS idx_live_reports_active_expires
    ON live_reports (is_active, expires_at DESC);

CREATE INDEX IF NOT EXISTS idx_historical_zones_centroid
    ON historical_zones USING GIST (centroid);

CREATE INDEX IF NOT EXISTS idx_historical_zones_filters
    ON historical_zones (time_slot, transport_mode, modality);
