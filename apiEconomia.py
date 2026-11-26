from datetime import datetime, timedelta
import requests
from config import Configuracion
from auth import GestorSeguridad, SesionUsuario, requiere_autenticacion

class ServicioEconomia:
    #Gestiona la obtencion de datos economicos desde el BCCh
    SERIES_MONETARIAS = {
        "USD": {
            "codigo": "F073.CLP.PRE.Z.D",
            "nombre": "Dólar Estadounidense (USD)"
        },
        "EUR": {
            "codigo": "F072.CLP.EUR.N.O.D",
            "nombre": "Euro (EUR)"
        },
        "UF": {
            "codigo": "F073.UFF.PRE.Z.D",
            "nombre": "Unidad de Fomento (UF)"
        },
    }
    
    def __init__(self, sesion: SesionUsuario, timeout: int = 10):
        self.sesion = sesion
        self.timeout = timeout if timeout >0 else 10
        
    def _manejar_codigo_http(self, status_code: int):
        #Gestiona respuestas HTTP de la API del BCCh
        if status_code == 200:
            return
        elif status_code in (401, 403):
            raise PermissionError("Error de autorización con el proveedor económico. Verifique credenciales en .env.")
        elif status_code == 404:
            raise LookupError("Recurso económico no encontrado (HTTP 404).")
        elif status_code == 429:
            raise RuntimeError("Límite de consultas excedido en BCCh (HTTP 429). Intente más tarde.")
        elif status_code >= 500:
            raise ConnectionAbortedError(f"El servidor económico presenta indisponibilidad interna (HTTP {status_code}).")
        raise RuntimeError(f"Respuesta HTTP inesperada del servicio económico (Código {status_code}).")
    
    @requiere_autenticacion
    def consultar_indicador(self, moneda: str) -> dict:
        #Consulta el último valor hábil en CLP para la moneda especificada desde la API del BCCh
        Configuracion.validar_configuracion()
        moneda_sanitizada = GestorSeguridad.sanitizar_parametro_api(
            moneda, campo="moneda", max_len=10
        ).upper()
        
        if moneda_sanitizada not in self.SERIES_MONETARIAS:
            raise ValueError(f"Moneda '{moneda_sanitizada}' no soportada. Use: {', '.join(self.SERIES_MONETARIAS.keys())}")
        
        info_serie = self.SERIES_MONETARIAS[moneda_sanitizada]
        fecha_fin = datetime.now().strftime("%Y-%m-%d")
        fecha_inicio = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        
        parametros = {
            "user": Configuracion.BCCH_USER,
            "pass": Configuracion.BCCH_PASS,
            "funcion": "GetSeries",
            "timeseries": info_serie["codigo"],
            "firstdate": fecha_inicio,
            "lastdate": fecha_fin,
        }
        
        try:
            respuesta = requests.get(
                Configuracion.BCCH_URL, params=parametros, timeout=self.timeout
            )
            self._manejar_codigo_http(respuesta.status_code)
            datos = respuesta.json()
            
            #Validacion de respuesta interna de la API
            if datos.get("Codigo") != 0:
                raise ValueError(f"Error en la respuesta del BCCh: {datos.get('Descripcion', 'Error lógico en consulta')}")
            
            series = datos.get("Series", {})
            observaciones = series.get("Obs", [])
            
            if not observaciones:
                raise LookupError(f"No se encontraron observaciones para la moneda '{moneda_sanitizada}' en el rango de fechas especificado.")
            
            #Filtrado desde la última fecha hábil hacia atrás
            ultimo_dato_valido = None
            for obs in reversed(observaciones):
                valor_str = str(obs.get("value", "")).strip()
                estado = obs.get("statusCode", "").strip()
                if estado == "OK" and valor_str not in ("", "ND", "None"):
                    valor_numerico = float(valor_str)
                    if valor_numerico > 0:
                        fecha_dato = str(obs.get("indexDateString", "Sin fecha")).strip()
                        ultimo_dato_valido = {
                            "moneda": moneda_sanitizada,
                            "nombre_indicador": info_serie["nombre"],
                            "codigo_serie": info_serie["codigo"],
                            "valor_clp": valor_numerico,
                            "fecha_dato": fecha_dato
                        }
                        break
                    
            if not ultimo_dato_valido:
                raise LookupError(f"No se encontraron valores válidos para la moneda '{moneda_sanitizada}' en el rango de fechas especificado.")
            
            return ultimo_dato_valido
        
        except requests.exceptions.Timeout:
            raise TimeoutError("Tiempo de espera agotado: La solicitud a la API económica excedió el límite de tiempo.")
        except requests.exceptions.ConnectionError:
            raise ConnectionError("Error de conexión: No se pudo establecer comunicación con la API económica.")
        except (KeyError, ValueError, TypeError) as err:
            raise ValueError(f"Error al procesar la respuesta de la API: {err}")
        except requests.exceptions.RequestException:
            raise RuntimeError("Error de comunicacion HTTP al consultar la API económica.")
        
                        