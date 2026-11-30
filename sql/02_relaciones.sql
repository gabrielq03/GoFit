SET search_path TO gofit;

ALTER TABLE membresias
    ADD CONSTRAINT fk_membresia_socio FOREIGN KEY (socio_id) REFERENCES socios (id) ON DELETE RESTRICT;

ALTER TABLE clases
    ADD CONSTRAINT fk_clase_entrenador FOREIGN KEY (entrenador_id) REFERENCES entrenadores (id) ON DELETE RESTRICT;

ALTER TABLE inscripciones
    ADD CONSTRAINT fk_inscripcion_socio FOREIGN KEY (socio_id) REFERENCES socios (id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_inscripcion_clase FOREIGN KEY (clase_id) REFERENCES clases (id) ON DELETE RESTRICT,
    ADD CONSTRAINT uq_inscripcion UNIQUE (socio_id, clase_id, fecha_clase);