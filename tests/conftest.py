"""Configuración común de los tests.

Define variables de entorno de prueba ANTES de importar la app,
para que los tests corran sin archivo .env y sin base de datos.
"""

import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
os.environ.setdefault("JWT_SECRET", "clave-solo-para-tests-de-32-caracteres-o-mas")
os.environ.setdefault("ORGANIZADOR_INICIAL_PASSWORD", "clave-solo-para-tests")
