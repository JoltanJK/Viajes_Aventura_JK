import getpass
from agencia import AgenciaService
from destino import Destino
from paquete import Paquete

def menu_principal():
    servicio = AgenciaService()
    
    # Crear un administrador por defecto si no existe
    servicio.registrar_usuario("Admin Viajes", "admin@viajesaventura.cl", "Admin1234", rol="admin")

    while True:
        print("\n=== AGENCIA VIAJES AVENTURA ===")
        print("1. Iniciar Sesión")
        print("2. Registrarse como Cliente")
        print("3. Salir")
        opcion = input("Seleccione una opción: ")

        if opcion == "1":
            email = input("Correo: ")
            # getpass oculta la contraseña al escribirla en consola
            password = getpass.getpass("Contraseña: ")
            usuario = servicio.autenticar_usuario(email, password)
            
            if usuario:
                print(f"\nBienvenido/a, {usuario.nombre} ({usuario.rol})")
                if usuario.rol == "admin":
                    menu_admin(servicio)
                else:
                    menu_cliente(servicio, usuario)
            else:
                print("Credenciales incorrectas.")

        elif opcion == "2":
            nombre = input("Nombre completo: ")
            email = input("Correo electrónico: ")
            password = getpass.getpass("Contraseña (mín. 8 chars, Mayús, minús y número): ")
            exito, msg = servicio.registrar_usuario(nombre, email, password)
            print(msg)

        elif opcion == "3":
            print("Saliendo del sistema...")
            break
        else:
            print("Opción inválida.")

def menu_admin(servicio: AgenciaService):
    while True:
        print("\n--- MENÚ ADMINISTRADOR ---")
        print("1. Registrar Destino")
        print("2. Listar Destinos")
        print("3. Modificar Destino")
        print("4. Eliminar Destino")
        print("5. Crear Paquete Turístico")
        print("6. Cerrar Sesión")
        op = input("Opción: ")

        if op == "1":
            nombre = input("Nombre destino: ")
            pais = input("País: ")
            desc = input("Descripción: ")
            try:
                costo = float(input("Costo base ($): "))
                if costo < 0: raise ValueError
                servicio.crear_destino(Destino(nombre, pais, desc, costo))
                print("Destino registrado.")
            except ValueError:
                print("Costo inválido.")

        elif op == "2":
            for d in servicio.listar_destinos():
                print(f"[{d.id}] {d.nombre} ({d.pais}) - ${d.costo_base:,.0f}")

        elif op == "3":
            try:
                id_d = int(input("ID del destino a modificar: "))
                nombre = input("Nuevo nombre: ")
                costo = float(input("Nuevo costo: "))
                if servicio.modificar_destino(id_d, nombre, costo):
                    print("Destino actualizado.")
                else:
                    print("ID no encontrado.")
            except ValueError:
                print("Datos numéricos inválidos.")

        elif op == "4":
            try:
                id_d = int(input("ID del destino a eliminar: "))
                if servicio.eliminar_destino(id_d):
                    print("Destino eliminado.")
                else:
                    print("ID no encontrado.")
            except ValueError:
                print("ID inválido.")

        elif op == "5":
            destinos = servicio.listar_destinos()
            if not destinos:
                print("Debe registrar destinos primero.")
                continue
            for d in destinos:
                print(f"[{d.id}] {d.nombre} - ${d.costo_base:,.0f}")
            
            ids_str = input("Ingrese IDs de destinos separados por coma (ej: 1,2): ")
            try:
                ids_sel = [int(x.strip()) for x in ids_str.split(",")]
                destinos_paquete = [d for d in destinos if d.id in ids_sel]
                if not destinos_paquete:
                    print("No seleccionó destinos válidos.")
                    continue
                
                nombre_p = input("Nombre del paquete: ")
                f_ini = input("Fecha inicio (YYYY-MM-DD): ")
                f_fin = input("Fecha fin (YYYY-MM-DD): ")
                cupos = int(input("Cupos disponibles: "))
                
                paquete = Paquete(nombre_p, f_ini, f_fin, cupos, destinos_paquete)
                servicio.crear_paquete(paquete)
                print(f"Paquete creado con costo total calculado de: ${paquete.costo_total:,.0f}")
            except ValueError:
                print("Error en formato de datos.")

        elif op == "6":
            break

def menu_cliente(servicio: AgenciaService, usuario):
    while True:
        print("\n--- MENÚ CLIENTE ---")
        print("1. Ver Paquetes Disponibles")
        print("2. Reservar Paquete")
        print("3. Mi Historial de Reservas")
        print("4. Cerrar Sesión")
        op = input("Opción: ")

        if op == "1":
            paquetes = servicio.listar_paquetes_disponibles()
            for p in paquetes:
                print(f"[{p[0]}] {p[1]} | {p[2]} al {p[3]} | Cupos: {p[4]} | Precio: ${p[5]:,.0f}")

        elif op == "2":
            try:
                id_p = int(input("ID del paquete a reservar: "))
                exito, msg = servicio.realizar_reserva(usuario.id, id_p)
                print(msg)
            except ValueError:
                print("ID inválido.")

        elif op == "3":
            reservas = servicio.historial_reservas_usuario(usuario.id)
            if not reservas:
                print("No tienes reservas registradas.")
            for r in reservas:
                print(f"Reserva #{r[0]} | Paquete: {r[1]} | Salida: {r[2]} | Total: ${r[3]:,.0f} | Estado: {r[5]}")

        elif op == "4":
            break

if __name__ == "__main__":
    menu_principal()