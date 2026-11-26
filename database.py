import mysql.connector
from mysql.connector import Error
from config import Configuracion


class GestorBaseDatos:
    """Gestiona la persistencia local de indicadores externos y cálculos operativos en MySQL."""

    def __init__(self):
        self.host = Configuracion.DB_HOST
        self.user = Configuracion.DB_USER
        self.password = Configuracion.DB_PASSWORD
        self.database = Configuracion.DB_NAME

    def _conectar(self, incluir_bd: bool = True):
        """Establece una conexión segura con el servidor MySQL."""
        parametros = {
            "host": self.host,
            "user": self.user,
            "password": self.password,
            "connection_timeout": 5
        }
        if incluir_bd:
            parametros["database"] = self.database
        return mysql.connector.connect(**parametros)

    def inicializar_base_datos(self) -> bool:
        """Crea la base de datos y las tablas de persistencia si aún no existen."""
        conexion = None
        cursor = None
        try:
            conexion = self._conectar(incluir_bd=False)
            cursor = conexion.cursor()
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.close()
            conexion.close()

            conexion = self._conectar(incluir_bd=True)
            cursor = conexion.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS consultas_clima (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usuario_consulta VARCHAR(50) NOT NULL,
                    proyecto VARCHAR(100) NOT NULL,
                    ciudad VARCHAR(80) NOT NULL,
                    pais VARCHAR(80) NOT NULL,
                    temperatura_c DECIMAL(5, 2) NOT NULL,
                    humedad INT NOT NULL,
                    estado_clima VARCHAR(100) NOT NULL,
                    recomendacion VARCHAR(255) NOT NULL,
                    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pagos_internacionales (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usuario_consulta VARCHAR(50) NOT NULL,
                    beneficiario_proyecto VARCHAR(100) NOT NULL,
                    moneda VARCHAR(10) NOT NULL,
                    tipo_cambio_clp DECIMAL(12, 2) NOT NULL,
                    monto_divisa DECIMAL(14, 2) NOT NULL,
                    monto_clp DECIMAL(16, 2) NOT NULL,
                    fecha_indicador VARCHAR(20) NOT NULL,
                    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
            """)

            conexion.commit()
            return True
        except Error:
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion and conexion.is_connected():
                conexion.close()

    def guardar_consulta_clima(self, usuario: str, proyecto: str, datos_clima: dict) -> bool:
        """Persiste el resultado meteorológico y la evaluación operativa de un proyecto."""
        conexion = None
        cursor = None
        try:
            conexion = self._conectar(incluir_bd=True)
            cursor = conexion.cursor()
            sql = """
                INSERT INTO consultas_clima
                (usuario_consulta, proyecto, ciudad, pais, temperatura_c, humedad, estado_clima, recomendacion)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            valores = (
                usuario,
                proyecto,
                datos_clima["ciudad"],
                datos_clima["pais"],
                datos_clima["temperatura_c"],
                datos_clima["humedad"],
                datos_clima["estado_clima"],
                datos_clima["recomendacion"]
            )
            cursor.execute(sql, valores)
            conexion.commit()
            return True
        except Error:
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion and conexion.is_connected():
                conexion.close()

    def guardar_pago_internacional(
        self,
        usuario: str,
        beneficiario: str,
        datos_moneda: dict,
        monto_divisa: float,
        monto_clp: float
    ) -> bool:
        """Persiste el cálculo de pago internacional basado en el tipo de cambio oficial."""
        conexion = None
        cursor = None
        try:
            conexion = self._conectar(incluir_bd=True)
            cursor = conexion.cursor()
            sql = """
                INSERT INTO pagos_internacionales
                (usuario_consulta, beneficiario_proyecto, moneda, tipo_cambio_clp, monto_divisa, monto_clp, fecha_indicador)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            valores = (
                usuario,
                beneficiario,
                datos_moneda["moneda"],
                datos_moneda["valor_clp"],
                round(monto_divisa, 2),
                round(monto_clp, 2),
                datos_moneda["fecha_dato"]
            )
            cursor.execute(sql, valores)
            conexion.commit()
            return True
        except Error:
            return False
        finally:
            if cursor:
                cursor.close()
            if conexion and conexion.is_connected():
                conexion.close()

    def obtener_ultimos_registros(self) -> tuple[list, list]:
        """Recupera las últimas 5 consultas climáticas y los últimos 5 pagos registrados."""
        conexion = None
        cursor = None
        try:
            conexion = self._conectar(incluir_bd=True)
            cursor = conexion.cursor()

            cursor.execute("""
                SELECT proyecto, ciudad, temperatura_c, estado_clima, recomendacion, fecha_registro
                FROM consultas_clima
                ORDER BY id DESC LIMIT 5
            """)
            climas = cursor.fetchall()

            cursor.execute("""
                SELECT beneficiario_proyecto, moneda, tipo_cambio_clp, monto_divisa, monto_clp, fecha_indicador
                FROM pagos_internacionales
                ORDER BY id DESC LIMIT 5
            """)
            pagos = cursor.fetchall()

            return climas, pagos
        except Error:
            return [], []
        finally:
            if cursor:
                cursor.close()
            if conexion and conexion.is_connected():
                conexion.close()