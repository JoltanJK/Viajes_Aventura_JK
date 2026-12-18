import math
import os
import re
import secrets
import time
from datetime import date, datetime

# ---------------------------------------------------------------
# Reglas de seguridad (puedes cambiarlas aqui)
# ---------------------------------------------------------------

# Dominios de correo que se aceptan para los clientes.
DOMINIOS_PERMITIDOS = (
    "gmail.com",
    "hotmail.com",
    "hotmail.cl",
    "outlook.com",
    "yahoo.com",
)

# Dominio del personal de la agencia (admin). Puede iniciar sesion,
# pero no se puede usar para registrarse como cliente.
DOMINIO_EMPRESA = "viajesaventura.cl"

LARGO_MAX_EMAIL = 60
LARGO_MIN_PASSWORD = 8
LARGO_MAX_PASSWORD = 64  # bcrypt solo acepta hasta 72 bytes

# Inicio de sesion: despues de 3 intentos fallidos se bloquea ese correo 60 segundos.
MAX_INTENTOS_LOGIN = 3
SEGUNDOS_BLOQUEO = 60

# La sesion se cierra sola si nadie usa el programa durante este tiempo.
MINUTOS_INACTIVIDAD = 10

# Imagenes que el administrador puede subir.
EXTENSIONES_IMAGEN = (".png", ".gif")
MAX_BYTES_IMAGEN = 2 * 1024 * 1024  # 2 MB
MAX_LADO_IMAGEN = 3000              # pixeles de ancho o alto

# Parte antes del @: letras, numeros y . _ % + -
# Debe empezar y terminar con letra o numero.
_PATRON_USUARIO = re.compile(r"[a-z0-9]([a-z0-9._%+-]*[a-z0-9])?")

# Textos que escribe el admin (rutas, nombres, descripciones).
# Lista blanca: letras (con tilde y ñ), numeros, espacios y algunos signos.
_PATRON_TEXTO = re.compile(r"[\w .,()/+:'!&-]+")
_SIGNOS_TEXTO = ". , ( ) / + - : ' ! &"


class DatoInvalido(ValueError):
    """Error con un mensaje listo para mostrarle al usuario."""


def _miles(numero: int) -> str:
    """450000 -> '450.000'"""
    return f"{numero:,}".replace(",", ".")


class Seguridad:
    # ------------------------- contrasenas -------------------------
    @staticmethod
    def encriptar_password(password_plana: str) -> bytes:
        import bcrypt  # se importa aqui para que las validaciones funcionen sin bcrypt
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password_plana.encode('utf-8'), salt)

    @staticmethod
    def verificar_password(password_plana: str, password_hash: bytes) -> bool:
        import bcrypt
        return bcrypt.checkpw(password_plana.encode('utf-8'), password_hash)

    # --------------------------- correos ---------------------------
    @staticmethod
    def texto_dominios() -> str:
        """Ejemplo: '@gmail.com, @hotmail.com o @yahoo.com'"""
        dominios = ["@" + d for d in DOMINIOS_PERMITIDOS]
        if len(dominios) == 1:
            return dominios[0]
        return ", ".join(dominios[:-1]) + " o " + dominios[-1]

    @staticmethod
    def revisar_email(email: str, permitir_empresa: bool = True) -> str:
        """Devuelve el motivo por el que el correo NO es valido.
        Si el correo esta bien, devuelve "" (texto vacio)."""
        email = email.strip().lower()
        if not email:
            return "Ingresa tu correo."
        if len(email) > LARGO_MAX_EMAIL:
            return f"El correo no puede tener más de {LARGO_MAX_EMAIL} caracteres."
        if email.count("@") != 1:
            return "El correo debe tener un @ (ejemplo: nombre@gmail.com)."

        usuario, dominio = email.split("@")
        if not usuario:
            return "Falta la parte antes del @ (ejemplo: nombre@gmail.com)."
        if not _PATRON_USUARIO.fullmatch(usuario) or ".." in usuario:
            return "Antes del @ solo se permiten letras, números y . _ - +"

        if dominio == DOMINIO_EMPRESA:
            if permitir_empresa:
                return ""
            return f"Los correos @{DOMINIO_EMPRESA} son solo para el personal de la agencia."
        if dominio not in DOMINIOS_PERMITIDOS:
            return f"Solo se aceptan correos {Seguridad.texto_dominios()}."
        return ""

    @staticmethod
    def revisar_password(password: str) -> str:
        """Devuelve el motivo por el que la contrasena NO es valida, o "" si esta bien."""
        if len(password) < LARGO_MIN_PASSWORD:
            return f"La contraseña debe tener al menos {LARGO_MIN_PASSWORD} caracteres."
        if len(password) > LARGO_MAX_PASSWORD or len(password.encode('utf-8')) > 72:
            return f"La contraseña no puede tener más de {LARGO_MAX_PASSWORD} caracteres."
        return ""

    @staticmethod
    def validar_email(email: str) -> bool:
        return Seguridad.revisar_email(email) == ""

    @staticmethod
    def validar_password_segura(password: str) -> bool:
        if Seguridad.revisar_password(password):
            return False
        if not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password) or not re.search(r"\d", password):
            return False
        return True

    # ------------- datos que escribe el admin o el cliente -------------
    # Estas funciones devuelven el dato limpio o lanzan DatoInvalido con el mensaje.

    @staticmethod
    def leer_texto(valor: str, nombre: str, minimo: int, maximo: int) -> str:
        texto = " ".join(str(valor).split())  # quita espacios de sobra
        if not texto:
            raise DatoInvalido(f"Debes completar {nombre[0].lower() + nombre[1:]}.")
        if len(texto) < minimo:
            raise DatoInvalido(f"{nombre} debe tener al menos {minimo} caracteres.")
        if len(texto) > maximo:
            raise DatoInvalido(f"{nombre} no puede tener más de {maximo} caracteres.")
        if not _PATRON_TEXTO.fullmatch(texto):
            raise DatoInvalido(f"{nombre} tiene caracteres no permitidos.\n"
                               f"Usa solo letras, números, espacios y {_SIGNOS_TEXTO}")
        return texto

    @staticmethod
    def leer_entero(valor: str, nombre: str, minimo: int, maximo: int, dinero: bool = False) -> int:
        texto = str(valor).strip()
        if dinero:
            texto = texto.replace("$", "").replace(" ", "")
            if re.fullmatch(r"[0-9]{1,3}(\.[0-9]{3})+", texto):  # acepta 450.000
                texto = texto.replace(".", "")
        if not texto:
            raise DatoInvalido(f"Debes completar {nombre[0].lower() + nombre[1:]}.")
        if not re.fullmatch(r"[0-9]{1,9}", texto):
            raise DatoInvalido(f"{nombre} debe ser un número entero, sin decimales ni letras.")
        numero = int(texto)
        if not minimo <= numero <= maximo:
            raise DatoInvalido(f"{nombre} debe estar entre {_miles(minimo)} y {_miles(maximo)}.")
        return numero

    @staticmethod
    def leer_fecha(valor: str, nombre: str) -> str:
        """Acepta dd/mm/aaaa, desde hoy hasta 2 anos mas. Devuelve la fecha ordenada (01/02/2027)."""
        texto = str(valor).strip()
        try:
            fecha = datetime.strptime(texto, "%d/%m/%Y").date()
        except ValueError:
            raise DatoInvalido(f"{nombre} debe ser una fecha real con formato dd/mm/aaaa "
                               f"(ejemplo: 15/01/2027).") from None
        dias = (fecha - date.today()).days
        if dias < 0:
            raise DatoInvalido(f"{nombre} no puede ser anterior a hoy.")
        if dias > 730:
            raise DatoInvalido(f"{nombre} no puede ser más de 2 años en el futuro.")
        return fecha.strftime("%d/%m/%Y")

    # --------------------------- imagenes ---------------------------
    @staticmethod
    def revisar_imagen(ruta: str) -> str:
        """Revisa una imagen antes de copiarla al programa.
        Devuelve el motivo por el que NO sirve, o "" si esta bien."""
        extension = os.path.splitext(ruta)[1].lower()
        if extension not in EXTENSIONES_IMAGEN:
            return "Solo se aceptan imágenes PNG o GIF."
        try:
            peso = os.path.getsize(ruta)
            with open(ruta, "rb") as archivo:
                cabecera = archivo.read(24)
        except OSError:
            return "No se pudo leer el archivo."
        if peso == 0:
            return "El archivo está vacío."
        if peso > MAX_BYTES_IMAGEN:
            return f"La imagen pesa más de {MAX_BYTES_IMAGEN // (1024 * 1024)} MB."

        # Se mira el contenido real del archivo, no solo su nombre.
        if cabecera.startswith(b"\x89PNG\r\n\x1a\n") and cabecera[12:16] == b"IHDR":
            tipo_real = ".png"
            ancho = int.from_bytes(cabecera[16:20], "big")
            alto = int.from_bytes(cabecera[20:24], "big")
        elif cabecera[:6] in (b"GIF87a", b"GIF89a"):
            tipo_real = ".gif"
            ancho = int.from_bytes(cabecera[6:8], "little")
            alto = int.from_bytes(cabecera[8:10], "little")
        else:
            return "El archivo no es una imagen PNG o GIF válida."

        if tipo_real != extension:
            return "La extensión del archivo no coincide con su contenido."
        if not (1 <= ancho <= MAX_LADO_IMAGEN and 1 <= alto <= MAX_LADO_IMAGEN):
            return f"La imagen debe medir como máximo {MAX_LADO_IMAGEN} x {MAX_LADO_IMAGEN} píxeles."
        return ""

    # ---------------------------- compras ----------------------------
    @staticmethod
    def generar_codigo_compra(usados) -> str:
        """Codigo al azar (ejemplo: VA-3F9A1C) para que no se pueda adivinar el de otra persona."""
        while True:
            codigo = "VA-" + secrets.token_hex(3).upper()
            if codigo not in usados:
                return codigo


class ControlIntentos:
    """Bloquea un correo por unos segundos despues de varios intentos fallidos de inicio de sesion."""

    def __init__(self, maximo: int = MAX_INTENTOS_LOGIN, segundos: int = SEGUNDOS_BLOQUEO):
        self.maximo = maximo
        self.segundos = segundos
        self._fallos = {}
        self._bloqueado_hasta = {}

    def segundos_restantes(self, clave: str) -> int:
        """Cuantos segundos le quedan de bloqueo a ese correo (0 = puede intentar)."""
        restante = self._bloqueado_hasta.get(clave, 0) - time.monotonic()
        if restante <= 0:
            self._bloqueado_hasta.pop(clave, None)
            return 0
        return math.ceil(restante)

    def registrar_fallo(self, clave: str) -> int:
        """Anota un intento fallido. Devuelve cuantos intentos quedan (0 = quedo bloqueado)."""
        fallos = self._fallos.get(clave, 0) + 1
        if fallos >= self.maximo:
            self._fallos.pop(clave, None)
            self._bloqueado_hasta[clave] = time.monotonic() + self.segundos
            return 0
        self._fallos[clave] = fallos
        return self.maximo - fallos

    def reiniciar(self, clave: str) -> None:
        self._fallos.pop(clave, None)
        self._bloqueado_hasta.pop(clave, None)