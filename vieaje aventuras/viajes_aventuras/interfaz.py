import os
import secrets
import shutil
import time
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

from seguridad import (Seguridad, DatoInvalido, ControlIntentos, LARGO_MAX_EMAIL,
                       LARGO_MIN_PASSWORD, LARGO_MAX_PASSWORD,
                       MINUTOS_INACTIVIDAD)

LARGO_MAX_NOMBRE = 50
MAX_PERSONAS_POR_COMPRA = 10

DIR_BASE = os.path.dirname(os.path.abspath(__file__))
DIR_IMG = os.path.join(DIR_BASE, "img")

# La contrasena del admin se guarda SOLO como hash bcrypt, asi no aparece escrita en el codigo.
# Para cambiarla, genera un hash nuevo con:
#   python -c "from seguridad import Seguridad; print(Seguridad.encriptar_password('NuevaClave'))"
ADMIN_HASH = b"$2b$12$ajP.GMGaYBcqgzYnUnHwHuWa8CZ.PdBr7JaRy.A6LuAiQ4X/1Azb."

# Hash de una clave al azar. Se usa cuando el correo no existe, para que el login
# tarde lo mismo y no se pueda adivinar que correos estan registrados.
HASH_FALSO = b"$2b$12$2AoClnGrTH5WaIBsoiL.0uBqpGwDmjBjnkon3FYivHWlOYJYjpILK"

# Campos del formulario del admin: (clave, etiqueta, ancho del campo, maximo de caracteres)
CAMPOS = {
    "paquete": [
        ("nombre", "Nombre", 22, 40),
        ("destino", "Destino", 16, 40),
        ("dias", "Días", 5, 2),
        ("fecha", "Salida", 11, 10),
        ("incluye", "Incluye", 22, 90),
        ("precio", "Precio normal", 11, 12),
        ("descuento", "Oferta %", 5, 2),
        ("cupos", "Cupos", 5, 3),
    ],
    "vuelo": [
        ("ruta", "Ruta", 28, 60),
        ("fecha", "Fecha", 11, 10),
        ("precio", "Precio", 11, 12),
        ("cupos", "Cupos", 5, 3),
    ],
}

# Columnas de las tablas del admin: (clave, titulo, ancho)
COLUMNAS = {
    "paquete": [("id", "ID", 40), ("nombre", "Nombre", 170), ("destino", "Destino", 110),
                ("dias", "Días", 45), ("fecha", "Salida", 85), ("precio", "Precio", 85),
                ("descuento", "Oferta", 55), ("final", "Precio final", 90), ("cupos", "Cupos", 50)],
    "vuelo": [("id", "ID", 50), ("ruta", "Ruta", 330), ("fecha", "Fecha", 120),
              ("precio", "Tarifa", 120), ("cupos", "Cupos", 80)],
}


def clp(numero):
    """450000 -> '$450.000'"""
    return "$" + f"{numero:,}".replace(",", ".")


class AerolineaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Agencia Viajes Aventura - Portal de Vuelos")
        self.root.geometry("900x640")
        self.root.configure(bg="#F0F4F8")

        estilo = ttk.Style()
        estilo.configure("TNotebook.Tab", padding=(14, 5), font=("Segoe UI", 10, "bold"))

        # Usuarios: las contrasenas se guardan encriptadas con bcrypt, nunca en texto plano.
        self.usuarios = {
            "admin@viajesaventura.cl": {"hash": ADMIN_HASH, "rol": "admin", "nombre": "Admin Viajes"},
        }
        self.datos = {
            "vuelo": [
                {"id": 1, "ruta": "Santiago - Isla de Pascua", "fecha": "15/01/2027", "precio": 450000, "cupos": 12, "imagen": None},
                {"id": 2, "ruta": "Concepcion - Punta Arenas", "fecha": "22/01/2027", "precio": 180000, "cupos": 8, "imagen": None},
                {"id": 3, "ruta": "Santiago - Rio de Janeiro", "fecha": "05/02/2027", "precio": 320000, "cupos": 5, "imagen": None},
            ],
            "paquete": [
                {"id": 1, "nombre": "Santiago Express", "destino": "Santiago", "dias": 4,
                 "incluye": "Vuelo ida y vuelta + 3 noches de hotel + city tour", "fecha": "10/01/2027",
                 "precio": 420000, "descuento": 25, "cupos": 15, "imagen": None},
                {"id": 2, "nombre": "Isla de Pascua Mágica", "destino": "Isla de Pascua", "dias": 6,
                 "incluye": "Vuelo + 5 noches en hostal + tour a los moais", "fecha": "20/02/2027",
                 "precio": 1250000, "descuento": 15, "cupos": 8, "imagen": None},
                {"id": 3, "nombre": "San Pedro de Atacama", "destino": "San Pedro de Atacama", "dias": 4,
                 "incluye": "Vuelo + 3 noches + tour a los geysers del Tatio", "fecha": "18/01/2027",
                 "precio": 610000, "descuento": 20, "cupos": 6, "imagen": None},
                {"id": 4, "nombre": "Torres del Paine Aventura", "destino": "Puerto Natales", "dias": 5,
                 "incluye": "Vuelo + 4 noches + trekking guiado", "fecha": "05/03/2027",
                 "precio": 890000, "descuento": 0, "cupos": 10, "imagen": None},
            ],
        }
        self.compras = []

        self.usuario_actual = None
        self.intentos = ControlIntentos()
        self._temporizador = None
        self._ultima_actividad = 0.0
        self._refrescar_cliente = None

        # Cualquier tecla, clic o movimiento del mouse cuenta como actividad.
        for evento in ("<Any-KeyPress>", "<Any-ButtonPress>", "<Motion>"):
            self.root.bind_all(evento, self._registrar_actividad, add="+")

        self.pantalla_inicio()

    # =================================================================
    #  Utilidades generales
    # =================================================================
    def limpiar(self):
        self.root.unbind_all("<MouseWheel>")
        for w in self.root.winfo_children():
            w.destroy()

    def header(self, texto):
        barra = tk.Frame(self.root, bg="#0A2540", height=70)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        tk.Label(barra, text="AGENCIA VIAJES AVENTURA", font=("Segoe UI", 16, "bold"), bg="#0A2540", fg="white").pack(side="left", padx=20)
        tk.Label(barra, text=texto, font=("Segoe UI", 10), bg="#0A2540", fg="#94A3B8").pack(side="right", padx=20)

    def _buscar(self, tipo, item_id):
        for item in self.datos[tipo]:
            if item["id"] == item_id:
                return item
        return None

    def _precio_final(self, item, tipo):
        if tipo == "paquete":
            return item["precio"] * (100 - item["descuento"]) // 100
        return item["precio"]

    def _titulo(self, item, tipo):
        return item["nombre"] if tipo == "paquete" else item["ruta"].replace(" - ", " a ")

    # =================================================================
    #  Sesion y control de acceso
    # =================================================================
    def _tiene_rol(self, rol):
        """Control de acceso: revisa que haya una sesion iniciada con el rol correcto."""
        if self.usuario_actual and self.usuario_actual["rol"] == rol:
            return True
        messagebox.showerror("Acceso denegado", "No tienes permiso para hacer esto. Inicia sesión de nuevo.")
        return False

    def _iniciar_sesion(self, email, datos):
        # Solo se guarda lo necesario de la sesion (nunca el hash de la contrasena).
        self.usuario_actual = {"email": email, "nombre": datos["nombre"], "rol": datos["rol"]}
        self._registrar_actividad(forzar=True)
        if self.usuario_actual["rol"] == "admin":
            self.panel_admin()
        else:
            self.panel_cliente()

    def cerrar_sesion(self, mensaje=None):
        self.usuario_actual = None
        self._refrescar_cliente = None
        if self._temporizador:
            self.root.after_cancel(self._temporizador)
            self._temporizador = None
        self.pantalla_inicio()
        if mensaje:
            messagebox.showinfo("Sesión cerrada", mensaje)

    def _registrar_actividad(self, _evento=None, forzar=False):
        """Reinicia el reloj de inactividad cada vez que el usuario hace algo."""
        if self.usuario_actual is None:
            return
        ahora = time.monotonic()
        if not forzar and ahora - self._ultima_actividad < 1:
            return
        self._ultima_actividad = ahora
        if self._temporizador:
            self.root.after_cancel(self._temporizador)
        self._temporizador = self.root.after(int(MINUTOS_INACTIVIDAD * 60_000), self._sesion_expirada)

    def _sesion_expirada(self):
        self._temporizador = None
        if self.usuario_actual:
            self.cerrar_sesion(f"Por seguridad, tu sesión se cerró después de "
                               f"{MINUTOS_INACTIVIDAD} minutos sin actividad.")

    # =================================================================
    #  Inicio, login y registro
    # =================================================================
    def pantalla_inicio(self):
        self.limpiar()
        self.header("Portal Oficial de Vuelos")

        card = tk.Frame(self.root, bg="white", highlightbackground="#CBD5E1", highlightthickness=1)
        card.place(relx=0.5, rely=0.55, anchor="center", width=400, height=300)

        tk.Frame(card, bg="#00A8E8", height=6).pack(fill="x")
        tk.Label(card, text="Bienvenido a bordo", font=("Segoe UI", 18, "bold"), bg="white", fg="#0A2540").pack(pady=(25, 5))
        tk.Label(card, text="Gestiona tus vuelos, paquetes y reservas", font=("Segoe UI", 10), bg="white", fg="#64748B").pack(pady=(0, 25))

        tk.Button(card, text="Iniciar Sesión", font=("Segoe UI", 11, "bold"), bg="#0066CC", fg="white", relief="flat", width=25, height=2, command=self.ventana_login).pack(pady=6)
        tk.Button(card, text="Registrarse como Cliente", font=("Segoe UI", 11, "bold"), bg="#E2E8F0", fg="#0A2540", relief="flat", width=25, height=2, command=self.ventana_registro).pack(pady=6)

    def _campo(self, win, texto, maximo, oculto=False, pady=(10, 2)):
        """Crea una etiqueta y un campo de texto que no deja escribir mas de 'maximo' caracteres."""
        tk.Label(win, text=texto, font=("Segoe UI", 10, "bold"), bg="white").pack(anchor="w", padx=30, pady=pady)
        limite = (win.register(lambda nuevo: len(nuevo) <= maximo), "%P")
        entry = tk.Entry(win, font=("Segoe UI", 11), show="*" if oculto else "",
                         validate="key", validatecommand=limite)
        entry.pack(fill="x", padx=30)
        return entry

    def _aviso_en_vivo(self, win, entry, revisar, ayuda):
        """Texto chico bajo el campo: gris con la ayuda, rojo si hay un error, verde si esta bien."""
        # height=2 reserva dos lineas para que la ventana no "salte" al cambiar el mensaje
        aviso = tk.Label(win, text=ayuda, font=("Segoe UI", 8), bg="white", fg="#64748B",
                         anchor="nw", justify="left", wraplength=290, height=2)
        aviso.pack(fill="x", padx=30)

        def actualizar(_evento=None):
            valor = entry.get().strip()
            if not valor:
                aviso.config(text=ayuda, fg="#64748B")
                return
            error = revisar(valor)
            if error:
                aviso.config(text=error, fg="#DC2626")
            else:
                aviso.config(text="✓ Correcto", fg="#16A34A")

        entry.bind("<KeyRelease>", actualizar)

    def ventana_login(self):
        win = tk.Toplevel(self.root)
        win.title("Iniciar Sesión")
        win.geometry("350x260")
        win.configure(bg="white")
        win.grab_set()

        e_mail = self._campo(win, "Correo:", LARGO_MAX_EMAIL, pady=(20, 2))
        e_pass = self._campo(win, "Contraseña:", LARGO_MAX_PASSWORD, oculto=True, pady=(15, 2))
        e_mail.focus_set()

        def entrar():
            mail = e_mail.get().strip().lower()
            pwd = e_pass.get().strip()
            if not mail or not pwd:
                messagebox.showwarning("Atención", "Ingresa tu correo y tu contraseña", parent=win)
                return

            espera = self.intentos.segundos_restantes(mail)
            if espera:
                messagebox.showerror("Acceso bloqueado",
                                     f"Demasiados intentos fallidos con este correo.\n"
                                     f"Espera {espera} segundos e intenta de nuevo.", parent=win)
                return

            error = Seguridad.revisar_email(mail)
            if error:
                messagebox.showerror("Correo no válido", error, parent=win)
                return
            error = Seguridad.revisar_password(pwd)
            if error:
                messagebox.showerror("Contraseña no válida", error, parent=win)
                return

            usuario = self.usuarios.get(mail)
            hash_guardado = usuario["hash"] if usuario else HASH_FALSO
            correcto = Seguridad.verificar_password(pwd, hash_guardado) and usuario is not None
            if not correcto:
                e_pass.delete(0, "end")
                quedan = self.intentos.registrar_fallo(mail)
                if quedan:
                    detalle = f"Te quedan {quedan} intento(s)."
                else:
                    detalle = f"Por seguridad, este correo quedó bloqueado {self.intentos.segundos} segundos."
                messagebox.showerror("Error", f"Correo o contraseña incorrectos.\n{detalle}", parent=win)
                return

            self.intentos.reiniciar(mail)
            win.destroy()
            self._iniciar_sesion(mail, usuario)

        tk.Button(win, text="Entrar", font=("Segoe UI", 10, "bold"), bg="#0066CC", fg="white", relief="flat", command=entrar).pack(fill="x", padx=30, pady=25, ipady=5)
        win.bind("<Return>", lambda e: entrar())

    def ventana_registro(self):
        win = tk.Toplevel(self.root)
        win.title("Registro")
        win.geometry("350x380")
        win.configure(bg="white")
        win.grab_set()

        e_nom = self._campo(win, "Nombre:", LARGO_MAX_NOMBRE, pady=(15, 2))

        e_mail = self._campo(win, "Correo:", LARGO_MAX_EMAIL)
        self._aviso_en_vivo(win, e_mail,
                            lambda m: Seguridad.revisar_email(m, permitir_empresa=False),
                            f"Solo {Seguridad.texto_dominios()}")

        def revisar_pass(p):
            if len(p) < LARGO_MIN_PASSWORD:
                return f"Faltan {LARGO_MIN_PASSWORD - len(p)} caracteres (mínimo {LARGO_MIN_PASSWORD})"
            return Seguridad.revisar_password(p)

        e_pass = self._campo(win, "Contraseña:", LARGO_MAX_PASSWORD, oculto=True)
        self._aviso_en_vivo(win, e_pass, revisar_pass, f"Mínimo {LARGO_MIN_PASSWORD} caracteres")
        e_nom.focus_set()

        def guardar():
            mail, pwd = e_mail.get().strip().lower(), e_pass.get().strip()
            if not e_nom.get().strip() or not mail or not pwd:
                messagebox.showwarning("Atención", "Completa todos los campos", parent=win)
                return
            try:
                nom = Seguridad.leer_texto(e_nom.get(), "El nombre", 2, LARGO_MAX_NOMBRE)
            except DatoInvalido as error:
                messagebox.showwarning("Nombre no válido", str(error), parent=win)
                return
            error = Seguridad.revisar_email(mail, permitir_empresa=False)
            if error:
                messagebox.showwarning("Correo no válido", error, parent=win)
                return
            error = Seguridad.revisar_password(pwd)
            if error:
                messagebox.showwarning("Contraseña no válida", error, parent=win)
                return
            if mail in self.usuarios:
                messagebox.showwarning("Atención", "Ese correo ya está registrado", parent=win)
                return
            self.usuarios[mail] = {"hash": Seguridad.encriptar_password(pwd), "rol": "cliente", "nombre": nom}
            messagebox.showinfo("Listo", "Usuario registrado con éxito", parent=win)
            win.destroy()

        tk.Button(win, text="Crear Cuenta", font=("Segoe UI", 10, "bold"), bg="#0A2540", fg="white", relief="flat", command=guardar).pack(fill="x", padx=30, pady=20, ipady=5)
        win.bind("<Return>", lambda e: guardar())

    # =================================================================
    #  Imagenes de las tarjetas
    # =================================================================
    def _ruta_imagen(self, item, tipo):
        if item.get("imagen"):
            # basename evita que un nombre como "../../archivo" salga de la carpeta img
            return os.path.join(DIR_IMG, os.path.basename(item["imagen"]))
        if tipo == "vuelo":
            return os.path.join(DIR_IMG, f"{item['id']}.png")  # forma antigua: img/<id>.png
        return None

    def _cargar_foto(self, ruta, ancho, alto):
        if not ruta or not os.path.exists(ruta):
            return None
        try:
            foto = tk.PhotoImage(file=ruta)
        except tk.TclError:
            return None
        # Si la imagen es mucho mas grande que la tarjeta, se achica (sin dejar bordes vacios)
        factor = max(1, min(foto.width() // ancho, foto.height() // alto))
        return foto.subsample(factor) if factor > 1 else foto

    def _banner(self, parent, item, tipo, ancho=250, alto=110):
        """Imagen de la tarjeta. Usa la imagen que subio el admin; si no hay,
        dibuja un paisaje simple. Los paquetes en oferta llevan la etiqueta de descuento."""
        c = tk.Canvas(parent, width=ancho, height=alto, highlightthickness=0, bd=0, bg="#CBD5E1")
        foto = self._cargar_foto(self._ruta_imagen(item, tipo), ancho, alto)
        if foto:
            c.image = foto
            c.create_image(ancho // 2, alto // 2, image=foto, anchor="center")
        else:
            paletas = [
                ("#7DD3FC", "#334155", "#64748B"),
                ("#FDBA74", "#7C2D12", "#B45309"),
                ("#A7F3D0", "#14532D", "#15803D"),
                ("#C4B5FD", "#312E81", "#4F46E5"),
            ]
            desfase = 2 if tipo == "paquete" else 0
            cielo, monte_atras, monte_frente = paletas[(item["id"] - 1 + desfase) % len(paletas)]
            c.create_rectangle(0, 0, ancho, alto, fill=cielo, outline="")
            c.create_oval(ancho - 70, 14, ancho - 30, 54, fill="#FDE68A", outline="")
            c.create_polygon(0, alto, 0, 70, 50, 35, 90, 65, 140, 25, 190, 60, ancho, 45, ancho, alto, fill=monte_atras, outline="")
            c.create_polygon(0, alto, 0, 90, 70, 72, 130, 88, 200, 70, ancho, 86, ancho, alto, fill=monte_frente, outline="")
        if tipo == "paquete" and item["descuento"] > 0:
            c.create_rectangle(0, 10, 68, 36, fill="#DC2626", outline="")
            c.create_text(34, 23, text=f"-{item['descuento']}%", fill="white", font=("Segoe UI", 11, "bold"))
        return c

    def _guardar_imagen(self, ruta, tipo, item_id):
        """Revisa la imagen elegida y la copia a la carpeta img con un nombre generado por el programa."""
        error = Seguridad.revisar_imagen(ruta)
        if error:
            messagebox.showerror("Imagen no válida", error)
            return None
        os.makedirs(DIR_IMG, exist_ok=True)
        extension = os.path.splitext(ruta)[1].lower()
        nombre = f"{tipo}_{item_id}_{secrets.token_hex(4)}{extension}"
        destino = os.path.join(DIR_IMG, nombre)
        try:
            shutil.copyfile(ruta, destino)
            tk.PhotoImage(file=destino)  # comprueba que de verdad se puede abrir
        except (OSError, tk.TclError):
            if os.path.exists(destino):
                os.remove(destino)
            messagebox.showerror("Imagen no válida", "No se pudo abrir la imagen. Prueba guardándola de nuevo como PNG.")
            return None
        return nombre

    # =================================================================
    #  Panel del cliente
    # =================================================================
    def _zona_scroll(self, parent, fondo):
        zona = tk.Frame(parent, bg=fondo)
        zona.pack(fill="both", expand=True)
        lienzo = tk.Canvas(zona, bg=fondo, highlightthickness=0)
        scroll = ttk.Scrollbar(zona, orient="vertical", command=lienzo.yview)
        lienzo.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        lienzo.pack(side="left", fill="both", expand=True)
        interior = tk.Frame(lienzo, bg=fondo)
        lienzo.create_window((0, 0), window=interior, anchor="nw")
        interior.bind("<Configure>", lambda e: lienzo.configure(scrollregion=lienzo.bbox("all")))

        def rueda(e):
            lienzo.yview_scroll(int(-e.delta / 120), "units")

        lienzo.bind("<Enter>", lambda e: lienzo.bind_all("<MouseWheel>", rueda))
        lienzo.bind("<Leave>", lambda e: lienzo.unbind_all("<MouseWheel>"))
        return interior

    def panel_cliente(self):
        if not self._tiene_rol("cliente"):
            self.cerrar_sesion()  # acceso no permitido: se cierra la sesion por seguridad
            return
        self.limpiar()
        self.header(f"Pasajero: {self.usuario_actual['nombre']}")
        fondo = "#F0F4F8"
        box = tk.Frame(self.root, bg=fondo)
        box.pack(fill="both", expand=True, padx=20, pady=10)

        barra = tk.Frame(box, bg=fondo)
        barra.pack(fill="x", pady=(0, 8))
        tk.Label(barra, text="Ofertas de viaje", font=("Segoe UI", 14, "bold"), bg=fondo, fg="#0A2540").pack(side="left")
        tk.Button(barra, text="Cerrar Sesión", bg="#DC2626", fg="white", relief="flat", command=self.cerrar_sesion).pack(side="right")

        nb = ttk.Notebook(box)
        nb.pack(fill="both", expand=True)
        refrescar_paquetes = self._pestana_catalogo(nb, "paquete", "Paquetes y ofertas")
        refrescar_vuelos = self._pestana_catalogo(nb, "vuelo", "Vuelos")
        refrescar_compras = self._pestana_mis_compras(nb)
        nb.bind("<<NotebookTabChanged>>", lambda e: refrescar_compras())

        def refrescar_todo():
            refrescar_paquetes()
            refrescar_vuelos()
            refrescar_compras()

        self._refrescar_cliente = refrescar_todo

    def _pestana_catalogo(self, nb, tipo, titulo):
        fondo = "#F0F4F8"
        marco = tk.Frame(nb, bg=fondo)
        nb.add(marco, text=titulo)

        filtros = tk.Frame(marco, bg="white", highlightbackground="#CBD5E1", highlightthickness=1)
        filtros.pack(fill="x", pady=(10, 10))
        limite = (marco.register(lambda nuevo: len(nuevo) <= 40), "%P")
        tk.Label(filtros, text="Destino:" if tipo == "paquete" else "Ruta:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(12, 4), pady=10)
        e_texto = tk.Entry(filtros, font=("Segoe UI", 10), width=20, validate="key", validatecommand=limite)
        e_texto.pack(side="left")
        tk.Label(filtros, text="Presupuesto max (CLP):", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(14, 4))
        e_pres = tk.Entry(filtros, font=("Segoe UI", 10), width=11, validate="key", validatecommand=limite)
        e_pres.pack(side="left")
        solo_ofertas = tk.BooleanVar(value=False)

        interior = self._zona_scroll(marco, fondo)

        def dibujar():
            for w in interior.winfo_children():
                w.destroy()
            texto = e_texto.get().strip().lower()
            pres = None
            if e_pres.get().strip():
                try:
                    pres = Seguridad.leer_entero(e_pres.get(), "El presupuesto", 1, 999_999_999, dinero=True)
                except DatoInvalido as error:
                    messagebox.showwarning("Presupuesto no válido", str(error))
                    return
            lista = []
            for item in self.datos[tipo]:
                buscar_en = (item["nombre"] + " " + item["destino"]) if tipo == "paquete" else item["ruta"]
                if texto not in buscar_en.lower():
                    continue
                if pres is not None and self._precio_final(item, tipo) > pres:
                    continue
                if solo_ofertas.get() and item.get("descuento", 0) == 0:
                    continue
                lista.append(item)
            if not lista:
                tk.Label(interior, text="No hay viajes que coincidan con tu búsqueda",
                         font=("Segoe UI", 11), bg=fondo, fg="#64748B").grid(row=0, column=0, padx=10, pady=30)
                return
            for i, item in enumerate(lista):
                fila, col = divmod(i, 3)
                self._tarjeta(interior, item, tipo).grid(row=fila, column=col, padx=8, pady=8, sticky="n")

        def limpiar_filtros():
            e_texto.delete(0, "end")
            e_pres.delete(0, "end")
            solo_ofertas.set(False)
            dibujar()

        if tipo == "paquete":
            tk.Checkbutton(filtros, text="Solo ofertas", variable=solo_ofertas, bg="white",
                           font=("Segoe UI", 10), command=dibujar).pack(side="left", padx=(12, 0))
        tk.Button(filtros, text="Buscar", bg="#0066CC", fg="white", relief="flat", command=dibujar).pack(side="left", padx=(12, 4))
        tk.Button(filtros, text="Limpiar", bg="#E2E8F0", fg="#0A2540", relief="flat", command=limpiar_filtros).pack(side="left")
        e_texto.bind("<Return>", lambda e: dibujar())
        e_pres.bind("<Return>", lambda e: dibujar())
        dibujar()
        return dibujar

    def _tarjeta(self, parent, item, tipo):
        card = tk.Frame(parent, bg="white", highlightbackground="#CBD5E1", highlightthickness=1)
        self._banner(card, item, tipo).pack()
        if tipo == "paquete":
            tk.Label(card, text=item["nombre"], font=("Segoe UI", 12, "bold"), bg="white", fg="#0A2540",
                     wraplength=225, justify="left", anchor="w").pack(fill="x", padx=12, pady=(10, 0))
            tk.Label(card, text=f"{item['dias']} días  ·  {item['destino']}", font=("Segoe UI", 9, "bold"),
                     bg="white", fg="#0066CC").pack(anchor="w", padx=12)
            tk.Label(card, text=item["incluye"], font=("Segoe UI", 9), bg="white", fg="#334155", wraplength=225,
                     justify="left", anchor="nw", height=2).pack(fill="x", padx=12, pady=(4, 0))
        else:
            tk.Label(card, text=self._titulo(item, tipo), font=("Segoe UI", 12, "bold"), bg="white", fg="#0A2540",
                     wraplength=225, justify="left", anchor="w", height=2).pack(fill="x", padx=12, pady=(10, 0))
        tk.Label(card, text=f"Salida: {item['fecha']}  |  {item['cupos']} cupos", font=("Segoe UI", 9), bg="white", fg="#64748B").pack(anchor="w", padx=12)

        if tipo == "paquete" and item["descuento"] > 0:
            tk.Label(card, text=f"antes {clp(item['precio'])}", font=("Segoe UI", 9, "overstrike"), bg="white", fg="#94A3B8").pack(anchor="e", padx=12, pady=(6, 0))
        else:
            tk.Label(card, text="desde", font=("Segoe UI", 8), bg="white", fg="#64748B").pack(anchor="e", padx=12, pady=(6, 0))
        tk.Label(card, text=f"CLP {clp(self._precio_final(item, tipo)).lstrip('$')}", font=("Segoe UI", 16, "bold"), bg="white", fg="#00A8C6").pack(anchor="e", padx=12)
        tk.Label(card, text="por persona" if tipo == "paquete" else "Solo ida", font=("Segoe UI", 8), bg="white", fg="#64748B").pack(anchor="e", padx=12)

        if item["cupos"] > 0:
            texto, color, estado = ("Comprar" if tipo == "paquete" else "Reservar"), "#00B4D8", "normal"
        else:
            texto, color, estado = "Agotado", "#94A3B8", "disabled"
        tk.Button(card, text=texto, font=("Segoe UI", 10, "bold"), bg=color, fg="white", relief="flat", state=estado,
                  command=lambda: self._ventana_compra(tipo, item["id"])).pack(fill="x", padx=12, pady=(8, 12), ipady=5)
        return card

    def _ventana_compra(self, tipo, item_id):
        if not self._tiene_rol("cliente"):
            return
        item = self._buscar(tipo, item_id)
        if item is None or item["cupos"] <= 0:
            messagebox.showwarning("Sin cupos", "Este viaje ya no tiene cupos disponibles.")
            return
        maximo = min(item["cupos"], MAX_PERSONAS_POR_COMPRA)
        unitario = self._precio_final(item, tipo)

        win = tk.Toplevel(self.root)
        win.title("Confirmar compra")
        win.geometry("380x360")
        win.configure(bg="white")
        win.resizable(False, False)
        win.grab_set()

        tk.Frame(win, bg="#00A8E8", height=6).pack(fill="x")
        tk.Label(win, text=self._titulo(item, tipo), font=("Segoe UI", 14, "bold"), bg="white", fg="#0A2540",
                 wraplength=330, justify="left").pack(anchor="w", padx=25, pady=(18, 2))
        if tipo == "paquete":
            detalle = f"{item['dias']} días  ·  {item['destino']}\n{item['incluye']}"
        else:
            detalle = "Vuelo solo ida"
        tk.Label(win, text=detalle, font=("Segoe UI", 9), bg="white", fg="#334155", wraplength=330,
                 justify="left").pack(anchor="w", padx=25)
        tk.Label(win, text=f"Salida: {item['fecha']}", font=("Segoe UI", 9), bg="white", fg="#64748B").pack(anchor="w", padx=25, pady=(4, 0))

        tk.Label(win, text=f"Precio por persona: {clp(unitario)}", font=("Segoe UI", 10, "bold"),
                 bg="white", fg="#0A2540").pack(anchor="w", padx=25, pady=(10, 0))
        if tipo == "paquete" and item["descuento"] > 0:
            tk.Label(win, text=f"Antes {clp(item['precio'])}  ·  ahorras {item['descuento']}%", font=("Segoe UI", 9),
                     bg="white", fg="#16A34A").pack(anchor="w", padx=25)

        fila = tk.Frame(win, bg="white")
        fila.pack(anchor="w", padx=25, pady=(12, 0))
        tk.Label(fila, text="Personas:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left")
        # readonly: solo se cambia con las flechas, asi no se puede escribir cualquier cosa
        personas = tk.Spinbox(fila, from_=1, to=maximo, width=4, font=("Segoe UI", 11), state="readonly")
        personas.pack(side="left", padx=8)
        tk.Label(fila, text=f"(máx. {maximo})", font=("Segoe UI", 8), bg="white", fg="#64748B").pack(side="left")

        lbl_total = tk.Label(win, text="", font=("Segoe UI", 16, "bold"), bg="white", fg="#00A8C6")
        lbl_total.pack(anchor="w", padx=25, pady=(12, 0))

        def actualizar_total():
            lbl_total.config(text=f"Total: {clp(unitario * int(personas.get()))}")

        personas.config(command=actualizar_total)
        actualizar_total()

        def confirmar():
            if not self._tiene_rol("cliente"):
                win.destroy()
                return
            # Se vuelve a revisar todo al confirmar: el viaje pudo cambiar mientras la ventana estaba abierta.
            actual = self._buscar(tipo, item_id)
            if actual is None or actual["cupos"] <= 0:
                messagebox.showwarning("Sin cupos", "Este viaje ya no está disponible.", parent=win)
                win.destroy()
                return
            try:
                cantidad = Seguridad.leer_entero(personas.get(), "La cantidad de personas", 1,
                                                 min(actual["cupos"], MAX_PERSONAS_POR_COMPRA))
            except DatoInvalido as error:
                messagebox.showwarning("Revisa la compra", str(error), parent=win)
                return
            # El precio se calcula aqui, con los datos guardados, no con lo que muestra la pantalla.
            precio = self._precio_final(actual, tipo)
            total = precio * cantidad
            actual["cupos"] -= cantidad
            codigo = Seguridad.generar_codigo_compra({c["codigo"] for c in self.compras})
            self.compras.append({
                "codigo": codigo,
                "email": self.usuario_actual["email"],
                "cliente": self.usuario_actual["nombre"],
                "tipo": tipo,
                "detalle": f"{actual['nombre']} ({actual['dias']} días)" if tipo == "paquete" else actual["ruta"],
                "salida": actual["fecha"],
                "personas": cantidad,
                "total": total,
                "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
            })
            win.destroy()
            if self._refrescar_cliente:
                self._refrescar_cliente()
            messagebox.showinfo("¡Compra realizada!",
                                f"Código de compra: {codigo}\n\n{self._titulo(actual, tipo)}\n"
                                f"Salida: {actual['fecha']}\nPersonas: {cantidad}\nTotal: {clp(total)}\n\n"
                                f"Puedes verla en la pestaña 'Mis compras'.")

        botones = tk.Frame(win, bg="white")
        botones.pack(fill="x", padx=25, pady=(16, 0))
        tk.Button(botones, text="Confirmar compra", font=("Segoe UI", 10, "bold"), bg="#0066CC", fg="white",
                  relief="flat", command=confirmar).pack(side="left", fill="x", expand=True, ipady=5)
        tk.Button(botones, text="Cancelar", font=("Segoe UI", 10), bg="#E2E8F0", fg="#0A2540",
                  relief="flat", command=win.destroy).pack(side="left", padx=(8, 0), ipady=5, ipadx=10)

    def _pestana_mis_compras(self, nb):
        fondo = "#F0F4F8"
        marco = tk.Frame(nb, bg=fondo)
        nb.add(marco, text="Mis compras")
        resumen = tk.Label(marco, text="", font=("Segoe UI", 10), bg=fondo, fg="#334155")
        resumen.pack(anchor="w", pady=(10, 6))

        columnas = [("codigo", "Código", 90), ("tipo", "Tipo", 70), ("detalle", "Detalle", 250),
                    ("salida", "Salida", 90), ("personas", "Personas", 70), ("total", "Total", 100),
                    ("fecha", "Fecha de compra", 130)]
        tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings", height=14)
        for clave, titulo, ancho in columnas:
            tabla.heading(clave, text=titulo)
            tabla.column(clave, width=ancho, anchor="w" if clave == "detalle" else "center")
        tabla.pack(fill="both", expand=True)

        def refrescar():
            if not self.usuario_actual:
                return
            tabla.delete(*tabla.get_children())
            # Cada cliente ve solo sus propias compras.
            mias = [c for c in self.compras if c["email"] == self.usuario_actual["email"]]
            for c in mias:
                tabla.insert("", "end", values=(c["codigo"], c["tipo"].capitalize(), c["detalle"], c["salida"],
                                                c["personas"], clp(c["total"]), c["fecha"]))
            if mias:
                resumen.config(text=f"Tienes {len(mias)} compra(s) por un total de {clp(sum(c['total'] for c in mias))}")
            else:
                resumen.config(text="Aún no tienes compras. Revisa los paquetes y ofertas.")

        refrescar()
        return refrescar

    # =================================================================
    #  Panel del administrador
    # =================================================================
    def panel_admin(self):
        if not self._tiene_rol("admin"):
            self.cerrar_sesion()  # acceso no permitido: se cierra la sesion por seguridad
            return
        self.limpiar()
        self.header("Administración de Vuelos y Paquetes")
        fondo = "#F0F4F8"
        box = tk.Frame(self.root, bg=fondo)
        box.pack(fill="both", expand=True, padx=25, pady=10)

        barra = tk.Frame(box, bg=fondo)
        barra.pack(fill="x", pady=(0, 6))
        tk.Label(barra, text="Panel de administración", font=("Segoe UI", 14, "bold"), bg=fondo, fg="#0A2540").pack(side="left")
        tk.Button(barra, text="Cerrar Sesión", bg="#DC2626", fg="white", relief="flat", command=self.cerrar_sesion).pack(side="right")

        nb = ttk.Notebook(box)
        nb.pack(fill="both", expand=True)
        self._pestana_crud(nb, "paquete", "Paquetes y ofertas")
        self._pestana_crud(nb, "vuelo", "Vuelos")
        refrescar_ventas = self._pestana_ventas(nb)
        nb.bind("<<NotebookTabChanged>>", lambda e: refrescar_ventas())

    def _validar(self, tipo, crudo):
        """Convierte lo escrito en el formulario a datos limpios. Lanza DatoInvalido si algo esta mal."""
        S = Seguridad
        if tipo == "vuelo":
            return {
                "ruta": S.leer_texto(crudo["ruta"], "La ruta", 3, 60),
                "fecha": S.leer_fecha(crudo["fecha"], "La fecha"),
                "precio": S.leer_entero(crudo["precio"], "El precio", 1_000, 50_000_000, dinero=True),
                "cupos": S.leer_entero(crudo["cupos"], "La cantidad de cupos", 0, 500),
            }
        return {
            "nombre": S.leer_texto(crudo["nombre"], "El nombre", 3, 40),
            "destino": S.leer_texto(crudo["destino"], "El destino", 2, 40),
            "dias": S.leer_entero(crudo["dias"], "La cantidad de días", 1, 60),
            "fecha": S.leer_fecha(crudo["fecha"], "La fecha de salida"),
            "incluye": S.leer_texto(crudo["incluye"], "Lo que incluye", 5, 90),
            "precio": S.leer_entero(crudo["precio"], "El precio", 1_000, 50_000_000, dinero=True),
            "descuento": S.leer_entero(crudo["descuento"] or "0", "La oferta (%)", 0, 90),
            "cupos": S.leer_entero(crudo["cupos"], "La cantidad de cupos", 0, 500),
        }

    def _fila_tabla(self, item, tipo):
        if tipo == "vuelo":
            return (item["id"], item["ruta"], item["fecha"], clp(item["precio"]), item["cupos"])
        oferta = f"-{item['descuento']}%" if item["descuento"] else "—"
        return (item["id"], item["nombre"], item["destino"], item["dias"], item["fecha"], clp(item["precio"]),
                oferta, clp(self._precio_final(item, tipo)), item["cupos"])

    def _pestana_crud(self, nb, tipo, titulo):
        fondo = "#F0F4F8"
        nombre_tipo = "Paquete" if tipo == "paquete" else "Vuelo"
        marco = tk.Frame(nb, bg=fondo)
        nb.add(marco, text=titulo)

        # --- Formulario (izquierda) e imagen (derecha) ---
        arriba = tk.Frame(marco, bg="white", highlightbackground="#CBD5E1", highlightthickness=1)
        arriba.pack(fill="x", pady=(10, 8))
        form = tk.Frame(arriba, bg="white")
        form.pack(side="left", padx=12, pady=10, anchor="n")

        entradas = {}
        for i, (clave, etiqueta, ancho, maximo) in enumerate(CAMPOS[tipo]):
            fila, col = divmod(i, 2)
            tk.Label(form, text=etiqueta + ":", bg="white", font=("Segoe UI", 9, "bold")).grid(
                row=fila, column=col * 2, sticky="w", padx=(0 if col == 0 else 14, 6), pady=3)
            limite = (form.register(lambda nuevo, m=maximo: len(nuevo) <= m), "%P")
            e = tk.Entry(form, width=ancho, font=("Segoe UI", 9), validate="key", validatecommand=limite)
            e.grid(row=fila, column=col * 2 + 1, sticky="w", pady=3)
            entradas[clave] = e
        tk.Label(form, text="Fechas: dd/mm/aaaa  ·  Precios en pesos sin decimales (ej: 450000)",
                 font=("Segoe UI", 8), bg="white", fg="#64748B").grid(
            row=(len(CAMPOS[tipo]) + 1) // 2, column=0, columnspan=4, sticky="w", pady=(6, 0))

        vista = tk.Frame(arriba, bg="white")
        vista.pack(side="right", padx=12, pady=10, anchor="n")
        tk.Label(vista, text="Imagen de la tarjeta (PNG o GIF)", font=("Segoe UI", 9, "bold"), bg="white").pack(anchor="w")
        cont_img = tk.Frame(vista, bg="#E2E8F0", width=250, height=110)
        cont_img.pack(pady=(2, 6))
        cont_img.pack_propagate(False)
        botones_img = tk.Frame(vista, bg="white")
        botones_img.pack(fill="x")

        # --- Botones y tabla ---
        botones = tk.Frame(marco, bg=fondo)
        botones.pack(fill="x", pady=(0, 8))

        zona_tabla = tk.Frame(marco, bg=fondo)
        zona_tabla.pack(fill="both", expand=True)
        tabla = ttk.Treeview(zona_tabla, columns=[c[0] for c in COLUMNAS[tipo]], show="headings", height=8)
        for clave, titulo_col, ancho in COLUMNAS[tipo]:
            tabla.heading(clave, text=titulo_col)
            tabla.column(clave, width=ancho, anchor="w" if clave in ("ruta", "nombre", "destino") else "center")
        scroll = ttk.Scrollbar(zona_tabla, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tabla.pack(side="left", fill="both", expand=True)

        def seleccionado(avisar=True):
            sel = tabla.selection()
            item = self._buscar(tipo, int(sel[0])) if sel else None
            if item is None and avisar:
                messagebox.showwarning("Atención", f"Selecciona un {nombre_tipo.lower()} en la tabla primero")
            return item

        def mostrar_imagen(item):
            for w in cont_img.winfo_children():
                w.destroy()
            if item is None:
                tk.Label(cont_img, text="Selecciona una fila\npara ver su imagen", bg="#E2E8F0",
                         fg="#64748B", font=("Segoe UI", 9)).place(relx=0.5, rely=0.5, anchor="center")
            else:
                self._banner(cont_img, item, tipo).pack()

        def limpiar_campos():
            for e in entradas.values():
                e.delete(0, "end")

        def cargar(seleccionar_id=None):
            tabla.delete(*tabla.get_children())
            for item in self.datos[tipo]:
                tabla.insert("", "end", iid=str(item["id"]), values=self._fila_tabla(item, tipo))
            if seleccionar_id is not None and tabla.exists(str(seleccionar_id)):
                tabla.selection_set(str(seleccionar_id))
                tabla.see(str(seleccionar_id))
            else:
                mostrar_imagen(None)

        def al_seleccionar(_evento=None):
            item = seleccionado(avisar=False)
            if item is None:
                return
            limpiar_campos()
            for clave, e in entradas.items():
                e.insert(0, str(item[clave]))
            mostrar_imagen(item)

        def leer_formulario():
            crudo = {clave: e.get() for clave, e in entradas.items()}
            try:
                return self._validar(tipo, crudo)
            except DatoInvalido as error:
                messagebox.showwarning("Revisa los datos", str(error))
                return None

        def agregar():
            if not self._tiene_rol("admin"):
                return
            datos = leer_formulario()
            if datos is None:
                return
            nuevo_id = max((i["id"] for i in self.datos[tipo]), default=0) + 1
            self.datos[tipo].append({"id": nuevo_id, **datos, "imagen": None})
            cargar(nuevo_id)
            messagebox.showinfo("Listo", f"{nombre_tipo} agregado. Ahora puedes ponerle una imagen.")

        def modificar():
            if not self._tiene_rol("admin"):
                return
            item = seleccionado()
            if item is None:
                return
            datos = leer_formulario()
            if datos is None:
                return
            item.update(datos)
            cargar(item["id"])
            messagebox.showinfo("Listo", f"{nombre_tipo} actualizado")

        def eliminar():
            if not self._tiene_rol("admin"):
                return
            item = seleccionado()
            if item is None:
                return
            if messagebox.askyesno("Confirmar", f"¿Eliminar «{self._titulo(item, tipo)}»?"):
                self.datos[tipo].remove(item)
                limpiar_campos()
                cargar()

        def cambiar_imagen():
            if not self._tiene_rol("admin"):
                return
            item = seleccionado()
            if item is None:
                return
            ruta = filedialog.askopenfilename(parent=self.root, title="Elige la imagen de la tarjeta",
                                              filetypes=[("Imágenes PNG o GIF", "*.png *.gif")])
            if not ruta:
                return
            nombre = self._guardar_imagen(ruta, tipo, item["id"])
            if nombre:
                item["imagen"] = nombre
                mostrar_imagen(item)

        def quitar_imagen():
            if not self._tiene_rol("admin"):
                return
            item = seleccionado()
            if item is None:
                return
            if not item["imagen"]:
                messagebox.showinfo("Imagen", "Esta tarjeta ya usa la imagen por defecto.")
                return
            item["imagen"] = None
            mostrar_imagen(item)

        tk.Button(botones_img, text="Cambiar imagen...", bg="#0A2540", fg="white", relief="flat",
                  command=cambiar_imagen).pack(side="left", fill="x", expand=True)
        tk.Button(botones_img, text="Quitar imagen", bg="#E2E8F0", fg="#0A2540", relief="flat",
                  command=quitar_imagen).pack(side="left", fill="x", expand=True, padx=(6, 0))

        tk.Button(botones, text="+ Agregar", bg="#0066CC", fg="white", relief="flat", width=11, command=agregar).pack(side="left")
        tk.Button(botones, text="Modificar", bg="#F59E0B", fg="white", relief="flat", width=11, command=modificar).pack(side="left", padx=6)
        tk.Button(botones, text="Eliminar", bg="#DC2626", fg="white", relief="flat", width=11, command=eliminar).pack(side="left")
        tk.Button(botones, text="Limpiar campos", bg="#E2E8F0", fg="#0A2540", relief="flat", width=13,
                  command=lambda: (tabla.selection_remove(tabla.selection()), limpiar_campos(), mostrar_imagen(None))).pack(side="left", padx=6)
        tk.Label(botones, text="Tip: haz clic en una fila para editarla", font=("Segoe UI", 8), bg=fondo, fg="#64748B").pack(side="right", padx=(0, 6))

        tabla.bind("<<TreeviewSelect>>", al_seleccionar)
        cargar()

    def _pestana_ventas(self, nb):
        fondo = "#F0F4F8"
        marco = tk.Frame(nb, bg=fondo)
        nb.add(marco, text="Ventas")
        resumen = tk.Label(marco, text="", font=("Segoe UI", 10, "bold"), bg=fondo, fg="#0A2540")
        resumen.pack(anchor="w", pady=(10, 6))

        columnas = [("codigo", "Código", 90), ("cliente", "Cliente", 150), ("tipo", "Tipo", 65),
                    ("detalle", "Detalle", 165), ("salida", "Salida", 85), ("personas", "Pers.", 45),
                    ("total", "Total", 90), ("fecha", "Fecha", 120)]
        tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings", height=14)
        for clave, titulo, ancho in columnas:
            tabla.heading(clave, text=titulo)
            tabla.column(clave, width=ancho, anchor="w" if clave in ("cliente", "detalle") else "center")
        tabla.pack(fill="both", expand=True)

        def refrescar():
            if not self.usuario_actual or self.usuario_actual["rol"] != "admin":
                return
            tabla.delete(*tabla.get_children())
            for c in self.compras:
                tabla.insert("", "end", values=(c["codigo"], c["email"], c["tipo"].capitalize(), c["detalle"],
                                                c["salida"], c["personas"], clp(c["total"]), c["fecha"]))
            total = sum(c["total"] for c in self.compras)
            resumen.config(text=f"{len(self.compras)} venta(s)  ·  Total vendido: {clp(total)}")

        refrescar()
        return refrescar


def main():
    root = tk.Tk()
    try:
        import bcrypt  # noqa: F401  (se usa en seguridad.py para encriptar las contrasenas)
    except ImportError:
        root.withdraw()
        messagebox.showerror("Falta una librería",
                             "Para proteger las contraseñas se necesita 'bcrypt'.\n\n"
                             "Abre una terminal en la carpeta del proyecto y ejecuta:\n\n"
                             "pip install bcrypt")
        root.destroy()
        return
    AerolineaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()