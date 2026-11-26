import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)

class Configuracion:
    """Gestiona de forma segura las variables de entorno sin exponer secretos."""

    DB_HOST = os.getenv("DB_HOST", "localhost").strip()
    DB_USER = os.getenv("DB_USER", "root").strip()
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "ecotech_db").strip()

    BCCH_USER = os.getenv("BCCH_USER", "").strip()
    BCCH_PASS = os.getenv("BCCH_PASS", "").strip()
    BCCH_URL = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"

    WEATHERAPI_KEY = os.getenv("WEATHERAPI_KEY", "").strip()
    WEATHERAPI_URL = "https://api.weatherapi.com/v1/current.json"

    @classmethod
    def validar_configuracion(cls):
        """Verifica que las llaves críticas estén cargadas sin imprimir su contenido."""
        faltantes = []
        if not cls.BCCH_USER or not cls.BCCH_PASS:
            faltantes.append("BCCH_USER / BCCH_PASS")
        if not cls.WEATHERAPI_KEY:
            faltantes.append("WEATHERAPI_KEY")

        if faltantes:
            raise EnvironmentError(
                f"Faltan variables de entorno requeridas en .env: {', '.join(faltantes)}"
            )
        return True