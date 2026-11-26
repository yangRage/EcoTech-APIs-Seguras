import requests
from config import Configuracion
from auth import GestorSeguridad, SesionUsuario, requiere_autenticacion

class ServicioClima:
    #Gestiona la obtencion de datos climáticos desde WeatherAPI
    def __init__(self, sesion: SesionUsuario, timeout: int = 8):
        self.sesion = sesion
        self.timeout = timeout if timeout > 0 else 8
        
    def _evaluar_viabilidad_operativa(self, temp_c: float, humedad: int, condicion: str) -> str:
        #Analiza las condiciones climaticas para apoyar la toma de decisiones
        condicion_lower = condicion.lower()
        alertas_riesgo = ["lluvia", "tormenta", "nieve", "granizo", "niebla", "ventisca"]
        if any(palabra in condicion_lower for palabra in alertas_riesgo):
            return "Riesgo Alto: Condiciones climáticas adversas detectadas. Se recomienda reprogramar trabajo en terreno."
        elif temp_c < 2.0 or temp_c > 35.0:
            return "Precaución: Temperatura fuera del rango óptimo (2°C - 35°C). Evaluar medidas de protección."
        elif humedad > 88:
            return "Precaución: Humedad elevada (>88%). Verificar proteccion de componentes electrónicos." 
        return "Óptimo: Condiciones favorables para trabajo en terreno. No se requieren medidas adicionales."
    
    def _manejar_codigo_http(self, status_code: int):
        #Gestiona respuestas HTTP de la API de clima
        if status_code == 200:
            return
        elif status_code == 400:
            raise ValueError("La ciudad ingresada no fue reconocida por el servicio meteorológico.")
        elif status_code in (401, 403):
            raise PermissionError("Error de autorización con el proveedor de clima. Verifique credenciales en .env.")
        elif status_code == 404:
            raise LookupError("Recurso meteorológico no encontrado (HTTP 404).")
        elif status_code == 429:
            raise RuntimeError("Límite de consultas excedido en WeatherAPI (HTTP 429). Intente más tarde.")
        elif status_code >= 500:
            raise ConnectionAbortedError(f"El servidor de clima presenta indisponibilidad interna (HTTP {status_code}).")
        raise RuntimeError(f"Respuesta HTTP inesperada del servicio de clima (Código {status_code}).")

    @requiere_autenticacion
    def consultar_clima(self, ciudad: str) -> dict:
        #Consulta de temperatura, estado climatico y humedad a la API externa
        Configuracion.validar_configuracion()
        ciudad_sanitizada = GestorSeguridad.sanitizar_parametro_api(
            ciudad, campo="ciudad", max_len=45
        )
        
        parametros = {
            "key": Configuracion.WEATHERAPI_KEY,
            "q": ciudad_sanitizada,
            "lang": "es"
        }
        
        try:
            respuesta = requests.get(
                Configuracion.WEATHERAPI_URL, params=parametros, timeout=self.timeout
            )
            self._manejar_codigo_http(respuesta.status_code)
            datos = respuesta.json()
            
            #Extrae y valida los campos JSON
            ubicacion = datos.get("location", {})
            clima_actual = datos.get("current", {})
            condicion_obj = clima_actual.get("condition", {})
            
            nombre_ciudad = str(ubicacion.get("name", ciudad_sanitizada))
            pais = str(ubicacion.get("country", "Desconocido"))
            temp_c = float(clima_actual["temp_c"])
            humedad = int(clima_actual["humidity"])
            estado_clima = str(condicion_obj.get("text", "Sin descripción"))
            
            recomendacion = self._evaluar_viabilidad_operativa(temp_c, humedad, estado_clima)
            
            return {
                "ciudad": nombre_ciudad,
                "pais": pais,
                "temperatura_c": temp_c,
                "humedad": humedad,
                "estado_clima": estado_clima,
                "recomendacion": recomendacion
            }
        except requests.exceptions.Timeout:
            raise TimeoutError("Tiempo de espera agotado: La solicitud a la API de clima excedió el límite de tiempo.")
        except requests.exceptions.ConnectionError:
            raise ConnectionError("Error de conexión: No se pudo establecer comunicación con la API de clima.")
        except (KeyError, ValueError, TypeError) as err:
            raise ValueError(f"Error al procesar la respuesta de la API: {err}")
        except requests.exceptions.RequestException:
            raise ConnectionError("Error de comunicacion HTTP al consultar la API de clima.")
        