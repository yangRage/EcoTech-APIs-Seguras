# EcoTech Solutions — Sistema Seguro de Integración de APIs y Persistencia MySQL

**Asignatura:** Programación Orientada a Objeto Seguro (TI3021)  
**Evaluación:** Evaluación Sumativa 3 (ES3)  
**Autor:** Gerardo Godoy  

---

## 1. Descripción General del Sistema

Aplicación modular desarrollada en Python para **EcoTech Solutions** que integra servicios externos en tiempo real para apoyar la planificación operativa y la gestión financiera internacional, incorporando controles de autenticación cifrada, saneamiento de entradas, manejo controlado de errores y persistencia local en **MySQL**:

1. **Planificación Operativa de Proyectos (WeatherAPI):** Consulta condiciones meteorológicas actuales (temperatura, humedad, estado climático) por ciudad y genera recomendaciones de viabilidad para trabajos en terreno.
2. **Gestión de Pagos Internacionales (Banco Central de Chile - API SIETE):** Consulta indicadores económicos oficiales (`USD`, `EUR`, `UF`) filtrando días inhábiles (`ND`) y realiza conversiones bidireccionales entre divisa extranjera y Pesos Chilenos (`CLP`).
3. **Persistencia Relacional Local (MySQL):** Almacena y consulta el historial de evaluaciones climáticas y cálculos financieros mediante consultas parametrizadas.

---

## 2. Arquitectura Modular del Proyecto

* `config.py`: Carga centralizada y validación previa de variables de entorno desde `.env` mediante `python-dotenv` y `pathlib`.
* `auth.py`: Gestión de credenciales mediante hashing `PBKDF2-HMAC-SHA256` (100.000 iteraciones y *salt* aleatorio de 16 bytes), verificación en tiempo constante (`hmac.compare_digest`), lectura oculta (`getpass`), saneamiento con expresiones regulares y control de flujo mediante el decorador `@requiere_autenticacion`.
* `apiClima.py`: Consumo seguro de **WeatherAPI** con validación de códigos HTTP, control de `timeout`, normalización de JSON y generación de recomendaciones operativas.
* `apiEconomia.py`: Consumo de series económicas del **Banco Central de Chile (SIETE)** sobre ventana móvil de fechas, búsqueda inversa para descartar valores `ND` y cálculo de conversiones monetarias.
* `database.py`: Capa de acceso a datos en **MySQL** (`ecotech_db`, motor `InnoDB`) con creación automática de tablas (`consultas_clima` y `pagos_internacionales`), sentencias parametrizadas (`%s`) y liberación garantizada de cursores y conexiones en bloques `finally`.
* `main.py`: Orquestador de interfaz de consola con validación de entradas, manejo jerárquico de excepciones y operación resiliente ante fallos de red o de base de datos.

---

## 3. Instalación, Configuración y Ejecución

1. **Crear y activar el entorno virtual:**
   - `python -m venv .venv`
   - `.\.venv\Scripts\Activate.ps1`
2. **Instalar dependencias oficiales:**
   - `pip install -r requirements.txt`
3. **Configurar variables de entorno:**
   - Copiar `.env.example` a `.env` y completar credenciales reales de MySQL, WeatherAPI y Banco Central de Chile.
4. **Ejecutar la aplicación:**
   - `python main.py`
   - **Usuario por defecto:** `admin_ecotech`
   - **Contraseña por defecto:** `EcoTech2026`

---

## 4. Trazabilidad y Auditoría Crítica de Código con IA (Criterio 3.1.4)

### 4.1. Uso Documentado de Herramientas de IA
Se emplearon herramientas de IA generativa como apoyo iterativo para:
* Estructurar el esqueleto modular orientado a objetos y el control de sesiones.
* Generar borradores iniciales de peticiones HTTP con `requests` y parseo JSON para WeatherAPI y Banco Central.
* Diagnosticar y corregir discrepancias de contratos entre módulos (`AttributeError`, `KeyError`, `NameError` y esquemas SQL) durante las pruebas de integración.

### 4.2. Vulnerabilidades Detectadas y Refactorización Aplicada

| Módulo / Ámbito | Deficiencia Detectada en Propuestas Iniciales de IA | Riesgo Técnico / Seguridad | Refactorización y Justificación de Ingeniería |
| :--- | :--- | :--- | :--- |
| **Gestión de Secretos (`config.py`, `.env`)** | Credenciales y llaves de API definidas en texto plano en el código o rutas relativas frágiles hacia `.env`. | Fuga de secretos en repositorios y fallos de carga según el directorio de ejecución. | Externalización en `.env`, carga con ruta absoluta basada en `Path(__file__).resolve().parent`, validación al inicio y exclusión en `.gitignore`. |
| **Autenticación y Sesión (`auth.py`, `main.py`)** | Comparación directa de contraseñas (`==`) o invocación de métodos de servicio sin validar sesión activa. | Vulnerabilidad ante *timing attacks*, almacenamiento inseguro y acceso no autorizado a APIs. | Implementación de `PBKDF2-HMAC-SHA256` con *salt*, `hmac.compare_digest`, `getpass` y decorador `@requiere_autenticacion` sobre métodos de instancia. |
| **Validación y Saneamiento (`auth.py`, `main.py`)** | Aceptación de cadenas crudas o falta de validación de tipos/rangos en entradas del usuario. | Inyección de caracteres maliciosos, parámetros de URL alterados o fallos matemáticos (`<= 0`). | Saneamiento mediante expresiones regulares antes de consultar APIs y validación estricta de opciones, monedas y montos numéricos. |
| **Red y Códigos HTTP (`apiClima.py`, `apiEconomia.py`)** | Peticiones sin `timeout`, captura genérica de excepciones e impresión de errores crudos con URLs. | Bloqueo indefinido del hilo y exposición de `WEATHERAPI_KEY` o credenciales `BCCH` en consola. | Configuración de `timeout` explícitos, captura de errores de red y mapeo controlado por código HTTP (`400`, `401/403`, `404`, `429`, `5xx`) con mensajes seguros. |
| **Series Económicas (`apiEconomia.py`)** | Lectura directa del último elemento de `Obs` asumiendo siempre un valor numérico válido. | Caída por `ValueError` durante fines de semana o feriados en Chile, donde la serie retorna `"ND"`. | Iteración inversa sobre ventana de fechas filtrando `statusCode == "OK"` y descartando registros `"ND"` hasta obtener el último dato hábil. |
| **Persistencia MySQL (`database.py`)** | Inconsistencias en nombres de columnas/métodos y riesgo de fugas de conexión o caída total si MySQL está apagado. | Errores en tiempo de ejecución, agotamiento de sockets e interrupción del flujo operativo. | Alineación de contratos entre capas, consultas parametrizadas (`%s`), cierre garantizado en `finally` y modo degradado que mantiene operativo el menú. |