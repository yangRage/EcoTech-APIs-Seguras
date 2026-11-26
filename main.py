import math
import getpass
from config import Configuracion
from auth import GestorSeguridad, SesionUsuario
from apiClima import ServicioClima
from apiEconomia import ServicioEconomia
from database import GestorBaseDatos

def solicitar_monto_positivo(mensaje: str) -> float:
    #Valida que la entrada sea un monto positivo y finito
    entrada = input(mensaje).strip().replace(",", ".")
    if not entrada:
        raise ValueError("El monto no puede estar vacío.")
    valor = float(entrada)
    if not math.isfinite(valor) or valor <= 0:
        raise ValueError("El monto debe ser un número positivo.")
    return valor

def flujo_autenticacion(sesion: SesionUsuario) -> bool:
    #Gestiona el acceso al sistema exigienfo inicio de sesión
    while not sesion.autenticado:
        print("\n--- Inicio de Sesión ---")
        print("  EcoTech Solutions - Acceso seguro a servicios externos")
        print("1. Iniciar sesión")
        print("2. Registrar nuevo usuario")
        print("3. Salir")
        opcion = input("Seleccione una opción (1-3): ").strip()
        
        if opcion == "1":
            try:
                username = input("Usuario: ")
                password = getpass.getpass("Contraseña: ")
                sesion.iniciar_sesion(username, password)
                print(f"Bienvenido, {sesion.usuario_actual}!")
                return True
            except (ValueError, PermissionError) as err:
                print(f"Error de autenticación: {err}")
        
        elif opcion == "2":
            try:
                print("\n--- Registro de Usuario ---")
                print("Nota: El nombre de usuario debe tener entre 4 y 20 caracteres (letras y números). Y la clave debe tener minimo 8 caracteres, letras y números.")
                nuevo_usuario = input("Ingrese nuevo nombre de usuario: ")
                nueva_password = getpass.getpass("Ingrese nueva contraseña: ")
                sesion.registrar_usuario(nuevo_usuario, nueva_password)
                print("Usuario registrado exitosamente. Ahora puede iniciar sesión.")
            except ValueError as err:
                print(f"Error de registro: {err}")
        
        elif opcion == "3":
            print("Saliendo del sistema. ¡Hasta luego!")
            return False
        
        else: 
            print("Opción inválida. Por favor, seleccione 1, 2 o 3.")
    return True

def ejecutar_planificacion_climatica(
    sesion: SesionUsuario,
    servicio_clima: ServicioClima,
    bd: GestorBaseDatos,
    bd_activa: bool
):
    #Consulta el clima de una ciudad y evalua la viabilidad de un proyecto
    print("\n--- Planificación Operativa de Proyectos (Clima) ---")
    proyecto = GestorSeguridad.sanitizar_parametro_api(
        input("Nombre del proyecto: "), campo="nombre del proyecto", max_len=50
    )
    ciudad=input("Ciudad de ejecucion (ej: Puerto Montt, Madrid, Brasilia): ")
    
    datos = servicio_clima.consultar_clima(ciudad)
    
    print("\n" + "-" * 40)
    print(f"Proyecto:    {proyecto}")
    print(f"Ubicación:    {datos['ciudad']}, {datos['pais']}")
    print(f"Temperatura:  {datos['temperatura_c']} °C")
    print(f"Condición:    {datos['estado_clima']}")
    print(f"Humedad:      {datos['humedad']}%")
    print(f"Evaluación:   {datos['recomendacion']}")
    print("-" * 40)
    
    if bd_activa and bd.guardar_consulta_clima(sesion.usuario_actual, proyecto, datos):
        print("Registro climático almacenado en MySQL")
    else:
        print("Consulta ejecutada, pero no se pudo persistir en MySQL (Verifique servicio local)")
        
def ejecutar_pago_internacional(
    sesion: SesionUsuario,
    servicio_economia: ServicioEconomia,
    bd: GestorBaseDatos,
    bd_activa: bool
):
    #Calculo de pagos internacionales en base a la divisa oficial del Banco Central
    print ("\n--- Gestión de pagos internacionales (Banco Central de Chile) ---")
    beneficiario = GestorSeguridad.sanitizar_parametro_api(
        input("Empleado o proyecto destino: "), campo="beneficiario/proyecto", max_len=80
    )
    moneda = input("Moneda a consultar (USD, EUR, UF): ")
    indicador= servicio_economia.consultar_indicador(moneda)
    tipo_cambio = indicador["valor_clp"]
    
    print(f"\n Indicador obtenido: {indicador['nombre_indicador']} = ${tipo_cambio:,.2f} CLP (Fecha: {indicador['fecha_dato']})")
    print("Tipo de cálculo:")
    print(f"   1. Converitr monto en {indicador["moneda"]} a Pesos Chilenos (CLP)")
    print(f"   2. Convertir presupuesto en Pesos Chilenos (CLP) a {indicador['moneda']}")
    modo = input("Seleccione modo (1 o 2): ").strip()
    
    if modo == "1":
        monto_divisa = solicitar_monto_positivo(f"Ingrese monto en {indicador["moneda"]}")
        monto_clp = monto_divisa * tipo_cambio
    elif modo == "2":
        monto_clp = solicitar_monto_positivo("Ingrese presupuesto en CLP: ")
        monto_divisa = monto_clp / tipo_cambio
    else:
        raise ValueError("Modo de conversion no válido. Seleccione opciones 1 o 2")
    
    print("\n" + "-" * 40)
    print(f"Beneficiario / Proyecto: {beneficiario}")
    print(f"Indicador Oficial:       {indicador['nombre_indicador']} ({indicador['codigo_serie']})")
    print(f"Tipo de Cambio:          ${tipo_cambio:,.2f} CLP ({indicador['fecha_dato']})")
    print(f"Monto en Divisa:         {monto_divisa:,.2f} {indicador['moneda']}")
    print(f"Equivalente Total CLP:   ${monto_clp:,.2f} CLP")
    print("-" * 40)
    
    if bd_activa and bd.guardar_pago_internacional(
        sesion.usuario_actual, beneficiario, indicador, monto_divisa, monto_clp
    ):
        print ("Cálculo de pago internacional guardado en MySQL")
    else:
        print("Cálculo realizado, pero no se pudo guardar en MySQL (Verifique servicio local)")
        
def mostrar_historial_local(bd: GestorBaseDatos, bd_activa: bool):
    #Mostrar los ultimos registros guardados en la base de datos
    print("\n--- Historial local de operaciones (MySQL) ---")
    if not bd_activa:
        print("La conexion a MySQL no está activa actualmente")
        return
    
    climas, pagos = bd.obtener_ultimos_registros()
    
    print("\n Últimas evaluaciones climáticas")
    if not climas:
        print (" Sin registros climáticos registrados")
    else:
        for c in climas:
            print(f"• Proyecto: {c[0]} | Ciudad: {c[1]} | {c[2]}°C ({c[3]}) -> {c[4]}")
            
    print("\n[Últimos Pagos Internacionales Calculados]")
    if not pagos:
        print("  Sin pagos internacionales almacenados.")
    else:
        for p in pagos:
            print(f"  • {p[0]} | {p[3]:,.2f} {p[1]} = ${p[4]:,.2f} CLP (TC: ${p[2]:,.2f} al {p[5]})")

def main():
    try:
        Configuracion.validar_configuracion()
    except EnvironmentError as err:
        print(f"Error crítico de configuración: {err}")
        return
    
    sesion=SesionUsuario()
    servicio_clima = ServicioClima(sesion=sesion, timeout = 8)
    servicio_economia = ServicioEconomia(sesion=sesion, timeout = 10)
    bd = GestorBaseDatos()
    bd_activa = bd.inicializar_base_datos()
    
    if not bd_activa:
        print("Aviso: No se detectó MySQL activo. El sistema operará en modo de consultas sin guardado en BD")
    
    while True:
        if not sesion.autenticado:
            if not flujo_autenticacion(sesion):
                print ("\n Sistema finalizado de forma segura")
                break
            
        print("\n" + "=" * 40)
        print(f"   MENÚ PRINCIPAL ECOTECH | Operador: {sesion.usuario_actual}")
        print("=" * 40)
        print("1. Consultar clima y viabilidad operativa de proyecto")
        print("2. Calcular pago internacional con indicador Banco Central")
        print("3. Ver historial guardado localmente")
        print("4. Cerrar sesión")
        print("5. Salir del sistema")
        
        opcion = input("Seleccione una opción: ").strip()
        
        try:
            if opcion == "1":
                ejecutar_planificacion_climatica(sesion, servicio_clima, bd, bd_activa)
            elif opcion == "2":
                ejecutar_pago_internacional(sesion, servicio_economia, bd, bd_activa)
            elif opcion == "3":
                mostrar_historial_local(bd, bd_activa)
            elif opcion == "4":
                sesion.cerrar_sesion()
                print("\n Sesión cerrada correctamente")
            elif opcion == "5":
                sesion.cerrar_sesion()
                print("\n Sesión cerrada. Hasta luego.")
                break
            else: print("\n Opcion no válida. Selecciona un número del 1 al 5.")
        except (
            ValueError,
            PermissionError,
            LookupError,
            TimeoutError,
            ConnectionError,
            RuntimeError
        ) as err:
            print(f"\n Operacion no completada: {err}")
            
            
if __name__ == "__main__":
    main()