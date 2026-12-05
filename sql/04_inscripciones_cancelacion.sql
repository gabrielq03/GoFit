-- Propuesta US-04.4: conserva reservas e historial; revisar antes de aplicar en Supabase.
ALTER TABLE gofit.inscripciones ADD COLUMN cancelada BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX ix_inscripciones_plazas_vigentes
    ON gofit.inscripciones (clase_id, fecha_clase) WHERE cancelada = FALSE;

COMMENT ON COLUMN gofit.inscripciones.cancelada IS
    'Cancelación lógica: las filas canceladas no ocupan plaza.';
