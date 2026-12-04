-- Propuesta US-04.3: revisar antes de aplicar a Supabase compartida.
-- Ejecutar una sola vez en transacción; no altera fechas ni datos históricos.
ALTER TABLE gofit.membresias ADD COLUMN fecha_cancelacion DATE;

ALTER TABLE gofit.membresias ADD CONSTRAINT ck_membresia_cancelacion
    CHECK (fecha_cancelacion IS NULL OR (
        cancelada AND fecha_cancelacion >= fecha_inicio AND fecha_cancelacion <= fecha_fin
    ));

COMMENT ON COLUMN gofit.membresias.fecha_cancelacion IS
    'Último día de cobertura inclusivo. NULL en cancelaciones antiguas de fecha desconocida.';
