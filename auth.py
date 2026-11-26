import os
import re
import hmac
import hashlib
from functools import wraps


class GestorSeguridad:
    """Provee funciones criptográficas y de saneamiento de entradas."""

    @staticmethod
    def hashear_password(password: str) -> str:
        """Genera un hash seguro PBKDF2-HMAC-SHA256 con salt aleatorio de 16 bytes."""
        salt = os.urandom(16)
        clave_derivada = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100_000
        )
        return f"{salt.hex()}:{clave_derivada.hex()}"

    @staticmethod
    def verificar_password(password: str, hash_almacenado: str) -> bool:
        """Verifica una contraseña en tiempo constante para evitar ataques de temporización."""
        try:
            salt_hex, clave_hex = hash_almacenado.split(":")
            salt = bytes.fromhex(salt_hex)
            clave_esperada = bytes.fromhex(clave_hex)
            clave_calculada = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                100_000
            )
            return hmac.compare_digest(clave_calculada, clave_esperada)
        except (ValueError, TypeError):
            return False

    @staticmethod
    def validar_usuario(username: str) -> str:
        """Valida que el usuario tenga formato seguro (4-20 caracteres alfanuméricos)."""
        if not username or not isinstance(username, str):
            raise ValueError("El nombre de usuario no puede estar vacío.")
        usuario_limpio = username.strip()
        if not re.match(r"^[a-zA-Z0-9_]{4,20}$", usuario_limpio):
            raise ValueError(
                "Usuario inválido: use entre 4 y 20 caracteres (solo letras, números o guion bajo)."
            )
        return usuario_limpio

    @staticmethod
    def validar_password(password: str) -> str:
        """Exige contraseña robusta (mínimo 8 caracteres, al menos 1 letra y 1 número)."""
        if not password or not isinstance(password, str):
            raise ValueError("La contraseña no puede estar vacía.")
        if len(password) < 8 or len(password) > 64:
            raise ValueError("La contraseña debe tener entre 8 y 64 caracteres.")
        if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
            raise ValueError("La contraseña debe incluir al menos una letra y un número.")
        return password

    @staticmethod
    def sanitizar_parametro_api(valor: str, campo: str = "parámetro", max_len: int = 50) -> str:
        """Sanea entradas destinadas a consultas API bloqueando caracteres de inyección."""
        if not valor or not isinstance(valor, str):
            raise ValueError(f"El campo '{campo}' es obligatorio.")
        limpio = valor.strip()
        if len(limpio) < 2 or len(limpio) > max_len:
            raise ValueError(f"El campo '{campo}' debe tener entre 2 y {max_len} caracteres.")
        if not re.match(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ0-9\s,.-]+$", limpio):
            raise ValueError(f"El campo '{campo}' contiene caracteres no permitidos.")
        return limpio


class SesionUsuario:
    """Controla el estado de autenticación y acceso a servicios externos."""

    def __init__(self):
        self._usuarios = {
            "admin_ecotech": GestorSeguridad.hashear_password("EcoTech2026")
        }
        self.usuario_actual = None
        self.autenticado = False

    def registrar_usuario(self, username: str, password: str) -> bool:
        """Registra un nuevo usuario validando formato y almacenando solo su hash."""
        usuario_valido = GestorSeguridad.validar_usuario(username)
        password_valida = GestorSeguridad.validar_password(password)

        if usuario_valido in self._usuarios:
            raise ValueError("El nombre de usuario ya se encuentra registrado.")

        self._usuarios[usuario_valido] = GestorSeguridad.hashear_password(password_valida)
        return True

    def iniciar_sesion(self, username: str, password: str) -> bool:
        """Autentica credenciales cifradas y habilita la sesión."""
        usuario_valido = GestorSeguridad.validar_usuario(username)
        if not password or not isinstance(password, str):
            raise ValueError("Debe ingresar una contraseña.")

        hash_guardado = self._usuarios.get(usuario_valido)
        if not hash_guardado or not GestorSeguridad.verificar_password(password, hash_guardado):
            self.autenticado = False
            self.usuario_actual = None
            raise PermissionError("Credenciales incorrectas.")

        self.usuario_actual = usuario_valido
        self.autenticado = True
        return True

    def cerrar_sesion(self):
        """Finaliza la sesión activa."""
        self.usuario_actual = None
        self.autenticado = False


def requiere_autenticacion(func):
    """Decorador que bloquea el consumo de APIs si la sesión no está autenticada."""
    @wraps(func)
    def envoltura(self, *args, **kwargs):
        if not getattr(self, "sesion", None) or not self.sesion.autenticado:
            raise PermissionError("Acceso denegado: debe iniciar sesión antes de consumir servicios externos.")
        return func(self, *args, **kwargs)
    return envoltura