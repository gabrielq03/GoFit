"""La carga de la aplicación en tests nunca usa la configuración compartida."""
import os

os.environ.update({
    "PYTHON_DOTENV_DISABLED": "1",
    "DATABASE_URL": "postgresql://postgres@localhost:55432/gofit_test",
    "DB_USER": "postgres", "DB_PASSWORD": "", "DB_HOST": "localhost",
    "DB_PORT": "55432", "DB_NAME": "gofit_test",
})
