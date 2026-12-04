from pathlib import Path

from sqlalchemy import text


def test_migracion_conserva_filas_antiguas(db):
    # Esquema independiente dentro de la transacción de prueba (rollback al terminar).
    for archivo in ("01_tablas.sql", "02_relaciones.sql"):
        sql = Path("sql", archivo).read_text(encoding="utf-8")
        db.execute(text(sql.replace("gofit", "gofit_migracion_test")))
    db.execute(text("""
        INSERT INTO gofit_migracion_test.socios (nombre, apellidos, email)
        VALUES ('Ana', 'Prueba', 'migracion@example.com');
        INSERT INTO gofit_migracion_test.membresias
            (socio_id, fecha_inicio, fecha_fin, precio, cancelada)
        VALUES (1, '2026-12-01', '2026-12-31', 30, true),
               (1, '2027-01-01', '2027-01-31', 30, false);
    """))
    sql = Path("sql/03_membresias_cancelacion.sql").read_text(encoding="utf-8")
    db.execute(text(sql.replace("gofit", "gofit_migracion_test")))
    filas = db.execute(text("""
        SELECT cancelada, fecha_cancelacion, precio, fecha_fin::text
        FROM gofit_migracion_test.membresias ORDER BY id
    """)).all()
    assert filas == [(True, None, 30, "2026-12-31"), (False, None, 30, "2027-01-31")]
    db.execute(text("""
        INSERT INTO gofit_migracion_test.entrenadores (nombre, apellidos, email)
        VALUES ('Luis', 'Prueba', 'entrenador@example.com');
        INSERT INTO gofit_migracion_test.clases
            (entrenador_id, nombre, dia_semana, hora, aforo_maximo)
        VALUES (1, 'Yoga', 1, '18:00', 10);
        INSERT INTO gofit_migracion_test.inscripciones (socio_id, clase_id, fecha_clase)
        VALUES (1, 1, '2026-12-21');
    """))
    sql = Path("sql/04_inscripciones_cancelacion.sql").read_text(encoding="utf-8")
    db.execute(text(sql.replace("gofit", "gofit_migracion_test")))
    assert db.execute(text("""
        SELECT socio_id, clase_id, fecha_clase::text, cancelada
        FROM gofit_migracion_test.inscripciones
    """)).all() == [(1, 1, "2026-12-21", False)]
