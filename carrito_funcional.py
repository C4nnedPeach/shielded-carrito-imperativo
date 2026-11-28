# -*- coding: utf-8 -*-
# Carrito Evento Especial "Protegido desde un inicio" - Shielded
# Versión FUNCIONAL: datos inmutables y funciones puras.
#
# Cómo se aplica el paradigma funcional en este archivo. Los comentarios
# marcados "# Funcional · <concepto>:" señalan cada uso concreto.
#   - Inmutabilidad: los datos no cambian después de crearse. Variantes,
#     líneas, reemplazos, clientes y casos son NamedTuple; el estado del
#     carrito y la sesión son dataclass(frozen=True); las colecciones son
#     tuplas. "Cambiar" algo es crear una copia con _replace() o replace().
#   - Funciones puras: cada función calcula su resultado solo a partir de sus
#     argumentos, sin modificarlos, sin leer variables globales mutables y sin
#     imprimir. Con la misma entrada devuelve siempre la misma salida, por eso
#     se pueden probar comparando valores.
#   - Funciones de orden superior: funciones que reciben o devuelven otras
#     funciones (map/filter/reduce, min/max con key, accumulate, funciones que
#     construyen manejadores). Reemplazan a los ciclos con acumuladores.
#   - Composición: el carrito se arma uniendo funciones pequeñas en una sola
#     tubería, componer(regla_1, ..., regla_8), y la regla 7 hace lo mismo con
#     sus tres pasos.
#   - Efectos en los bordes: leer archivos ocurre solo en cargar_catalogo() y
#     cargar_ids(); leer el teclado e imprimir, solo en main(). El resto del
#     programa no tiene efectos secundarios.
#
# Etapa 1: carga del catálogo como una tupla inmutable de variantes.
# Etapa 2: reglas 1 a 4 (nivel, funda, sustitución por stock y mica).
# Etapa 3: reglas 5 a 8 (accesorios, descuento por pack, presupuesto y envío)
#          y la tubería componer(regla_1, ..., regla_8).
# Etapa 4: modo interactivo. Cada acción es una función pura que propone un
#          carrito nuevo y lo revalida; solo main() lee el teclado e imprime.
# Etapa 5: salida final como texto (resumen, decisiones, reemplazos y enlace /cart/).
# Etapa 6: modo --pruebas con los mismos 17 casos de la versión imperativa.
#
# Uso:
#   python carrito_funcional.py            -> arma tu carrito (modo cliente)
#   python carrito_funcional.py --pruebas  -> ejecuta los 17 casos de prueba

import csv
import os
import sys
from dataclasses import dataclass, replace
from functools import reduce
from itertools import accumulate
from types import MappingProxyType
from typing import NamedTuple, Optional, Tuple

CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RUTA_CSV = os.path.join(CARPETA_SCRIPT, "shielded_productos_shopify.csv")
RUTA_IDS_VARIANTES = os.path.join(CARPETA_SCRIPT, "shielded_variantes_ids.csv")
URL_TIENDA = "https://shielded-z8bobsjr.myshopify.com"

# Funcional · Inmutabilidad: las constantes son tuplas o valores simples. NIVEL_POR_USO es un
# dict, pero solo se consulta y nunca se modifica.
CLAVES_MULTIPLES = ("uso", "conector")
NIVEL_POR_USO = {"terreno": 3, "deporte": 3, "estudiante": 2, "diario": 1}
USOS_VALIDOS = tuple(NIVEL_POR_USO)
ESTILOS_VALIDOS = ("minimal", "rugged", "tech", "naturaleza", "gamer")
NIVEL_MAXIMO = 3
PRESUPUESTO_MINIMO = 10000
HANDLE_MICA_PRINCIPAL = "mica-vidrio-templado-9h"
HANDLE_MICA_RESPALDO = "mica-privacidad"
MODELOS_LIGHTNING = ("iPhone 13",)
HANDLE_PROTECTOR = "protector-camara"
HANDLE_CABLE = "cable-carga-1m"
HANDLE_CARGADOR_MAGSAFE = "cargador-magnetico-inalambrico"
HANDLE_CARGADOR_USBC = "cargador-25w-usb-c"
TIPOS_ACCESORIO = ("protector-cámara", "cable", "cargador", "grip", "correa")
PORCENTAJE_DESCUENTO_PACK = 10
UMBRAL_ENVIO_GRATIS = 25000
MARGEN_SUGERENCIA_ENVIO = 3000


# ======================================================================
# Tipos inmutables
# ======================================================================
# Funcional · Inmutabilidad: una Variante es una NamedTuple; sus campos no se pueden reasignar
# (v.stock = 5 da error). Para otro stock se crea una copia con v._replace(stock=...).
class Variante(NamedTuple):
    handle: str
    producto: str
    coleccion: str
    tipo: str
    nivel_proteccion: int
    estilo: str
    uso: Tuple[str, ...]
    compatibilidad: str
    modelo: Optional[str]
    color: Optional[str]
    conector: Optional[str]
    precio: int
    stock: int
    sku: str
    etiquetas: Tuple[str, ...]


class Cliente(NamedTuple):
    modelo: str
    presupuesto: int
    uso: str
    estilo: str = ""


class Linea(NamedTuple):
    variante: Variante
    cantidad: int
    rol: str
    prioridad: int = 0      # solo accesorios: 1 protector, 2 cable, 3 cargador


# Funcional · Inmutabilidad: el resumen del carrito no se actualiza; cada paso del reduce
# crea un Resumen nuevo.
class Resumen(NamedTuple):
    """Lo que se deriva de las líneas en una sola pasada de reduce."""
    subtotal: int = 0
    tiene_funda: bool = False
    tiene_mica: bool = False
    accesorios: int = 0


class Reemplazo(NamedTuple):
    regla: int
    original: Optional[Variante]
    reemplazo: Variante
    motivo: str


# Funcional · Inmutabilidad: frozen=True impide asignar campos. Las reglas devuelven una copia
# con dataclasses.replace() y el estado anterior sigue disponible sin cambios.
@dataclass(frozen=True)
class EstadoCarrito:
    """Todo lo que las reglas necesitan y producen. Ninguna regla lo modifica:
    cada una devuelve una copia con los campos que cambian (dataclasses.replace)."""
    cliente: Cliente
    compatibles: Tuple[Variante, ...]
    magsafe: bool = False
    nivel_requerido: Optional[int] = None
    funda_elegida: Optional[Variante] = None
    elegida_coincide: bool = False
    lineas: Tuple[Linea, ...] = ()
    decisiones: Tuple[str, ...] = ()
    reemplazos: Tuple[Reemplazo, ...] = ()
    presupuesto_alcanza: bool = True
    envio_gratis: bool = False
    falta_envio: int = 0
    sugerencia: Optional[Variante] = None
    total_con_sugerencia: int = 0


# ======================================================================
# Etapa 1: carga del catálogo
# ======================================================================
# Funcional · Función pura: de un texto devuelve dos tuplas nuevas. Usa comprensiones (expresiones)
# en vez de ciclos que agregan elementos a una lista.
def parsear_etiquetas(texto):
    """'clave:valor, ...' -> (etiquetas, pares clave/valor), ambos como tuplas."""
    etiquetas = tuple(e.strip() for e in texto.split(",") if e.strip() != "")
    pares = tuple((p[0].strip(), p[1].strip())
                  for p in (e.split(":", 1) for e in etiquetas if ":" in e))
    return etiquetas, pares


# Funcional · Orden superior: reduce recibe una función (lambda) y la aplica elemento por elemento;
# aquí cada paso descarta el acumulado y se queda con el último elemento.
def ultimo(iterable, defecto=None):
    """Último elemento de un iterable (o 'defecto' si está vacío)."""
    return reduce(lambda _anterior, x: x, iterable, defecto)


def valor_simple(pares, clave, defecto=""):
    # Si una clave simple se repite, vale la última (igual que la versión imperativa).
    return ultimo((v for k, v in pares if k == clave), defecto)


def valores_multiples(pares, clave):
    return tuple(v for k, v in pares if k == clave)


def valor_opcion(nombres, valores, nombre_buscado):
    return ultimo((v for n, v in zip(nombres, valores) if v != "" and n == nombre_buscado))


# Funcional · Función pura: construye la Variante de una sola vez con expresiones condicionales,
# sin variables que se reasignen campo por campo.
def crear_variante(producto, fila, col):
    """Fila de variante + fila del producto (la que trae Title) -> Variante."""
    etiquetas, pares = parsear_etiquetas(producto[col["Tags"]])
    nombres = tuple(producto[col["Option" + str(i) + " Name"]] for i in (1, 2, 3))
    valores = tuple(fila[col["Option" + str(i) + " Value"]] for i in (1, 2, 3))
    conectores = valores_multiples(pares, "conector")
    conector = valor_opcion(nombres, valores, "Conector")
    nivel = valor_simple(pares, "nivel", None)
    texto_precio = fila[col["Variant Price"]]
    texto_stock = fila[col["Variant Inventory Qty"]]
    return Variante(
        handle=producto[col["Handle"]],
        producto=producto[col["Title"]],
        coleccion=valor_simple(pares, "coleccion"),
        tipo=valor_simple(pares, "tipo"),
        nivel_proteccion=int(nivel) if nivel is not None else 0,
        estilo=valor_simple(pares, "estilo"),
        uso=valores_multiples(pares, "uso"),
        compatibilidad=valor_simple(pares, "compat"),
        modelo=valor_opcion(nombres, valores, "Modelo"),
        color=valor_opcion(nombres, valores, "Color"),
        conector=conector if conector is not None else (conectores[0] if conectores else None),
        precio=int(float(texto_precio)) if texto_precio != "" else 0,
        stock=int(texto_stock) if texto_stock != "" else 0,
        sku=fila[col["Variant SKU"]].strip(),
        etiquetas=etiquetas,
    )


def es_fila_valida(producto, fila, col):
    """Misma criba que la versión imperativa: fila del producto actual, con
    opción (no solo imagen), producto activo y SKU no vacío."""
    return (producto is not None
            and fila[col["Handle"]] == producto[col["Handle"]]
            and fila[col["Option1 Value"]] != ""
            and producto[col["Status"]] == "active"
            and fila[col["Variant SKU"]].strip() != "")


def variantes_desde_filas(encabezado, filas):
    """Función pura: (encabezado, filas del CSV) -> tupla de Variante.
    En el CSV de Shopify los datos del producto solo vienen en la primera fila
    de cada Handle; accumulate arrastra esa fila a las siguientes sin variables
    mutables: cada paso produce el par (fila del producto actual, fila)."""
    col = {nombre: i for i, nombre in enumerate(encabezado)}
    # Funcional · Orden superior: accumulate recibe una lambda que, de la fila anterior y la actual,
    # calcula el par (producto actual, fila). Reemplaza a la variable mutable "producto actual" del
    # estilo imperativo.
    pares = accumulate(
        filas,
        lambda anterior, fila: (fila if fila[col["Title"]] != "" else anterior[0], fila),
        initial=(None, None),
    )
    return tuple(crear_variante(producto, fila, col)
                 for producto, fila in pares
                 if fila is not None and es_fila_valida(producto, fila, col))


# Funcional · Efectos en los bordes: esta es una de las pocas funciones que leen un archivo; todo
# el procesamiento se delega en variantes_desde_filas(), que es pura.
def cargar_catalogo(ruta):
    """Borde de E/S: lee el archivo y delega todo el procesamiento en funciones puras.
    Devuelve (catalogo, filas_leidas)."""
    with open(ruta, "r", encoding="utf-8-sig", newline="") as archivo:
        filas = tuple(csv.reader(archivo))
    return variantes_desde_filas(filas[0], filas[1:]), len(filas) - 1


def modelos_del_catalogo(catalogo):
    # dict.fromkeys conserva el orden de aparición y quita repetidos.
    return tuple(dict.fromkeys(v.modelo for v in catalogo if v.modelo is not None))


def modelos_magsafe(catalogo):
    return tuple(m for m in modelos_del_catalogo(catalogo) if m.startswith("iPhone"))


# Funcional · Inmutabilidad: en vez de cambiar el stock y después restaurarlo, se crea un catálogo
# nuevo con copias (_replace) de las variantes ajustadas; el original no se toca.
def simular_stock(catalogo, ajustes):
    """Devuelve un catálogo NUEVO con el stock de algunos SKU cambiado (para los
    casos de prueba) y las decisiones que lo informan. El original no cambia."""
    nuevo = tuple(v._replace(stock=ajustes[v.sku]) if v.sku in ajustes else v for v in catalogo)
    avisos = tuple("Simulación: stock de " + v.sku + " = " + str(v.stock)
                   for v in nuevo if v.sku in ajustes)
    return nuevo, avisos


# ======================================================================
# Cliente y compatibilidad
# ======================================================================
def normalizar_cliente(cliente):
    return cliente._replace(uso=cliente.uso.strip().lower(), estilo=cliente.estilo.strip().lower())


# Funcional · Función pura: los errores se obtienen filtrando una tupla de (condición, mensaje), sin
# una lista de errores que crezca con append.
def validar_cliente(cliente, modelos):
    """Tupla de errores (vacía si el cliente es válido), con los mismos mensajes
    que la versión imperativa."""
    c = normalizar_cliente(cliente)
    chequeos = (
        (c.modelo not in modelos, "El modelo '" + c.modelo + "' no está en el catálogo."),
        (c.presupuesto <= PRESUPUESTO_MINIMO,
         "El presupuesto debe ser mayor que $" + str(PRESUPUESTO_MINIMO) + "."),
        (c.uso not in USOS_VALIDOS,
         "Uso '" + c.uso + "' no válido (diario, estudiante, terreno o deporte)."),
        (c.estilo != "" and c.estilo not in ESTILOS_VALIDOS, "Estilo '" + c.estilo + "' no válido."),
    )
    return tuple(mensaje for falla, mensaje in chequeos if falla)


def conector_del_modelo(modelo):
    return "lightning" if modelo in MODELOS_LIGHTNING else "usb-c"


def es_compatible(variante, modelo, magsafe):
    if variante.tipo == "cable":
        # "USB-C a Lightning": el extremo que va al celular es el último.
        return variante.conector.split(" a ")[-1].strip().lower() == conector_del_modelo(modelo)
    if variante.modelo is not None:
        return variante.modelo == modelo
    if variante.compatibilidad == "magsafe":
        return modelo in magsafe
    return True  # universal


def estado_inicial(cliente, catalogo, decisiones=()):
    c = normalizar_cliente(cliente)
    magsafe = modelos_magsafe(catalogo)
    # Funcional · Orden superior: filter recibe la función que decide qué variantes sirven.
    compatibles = tuple(filter(lambda v: es_compatible(v, c.modelo, magsafe), catalogo))
    return EstadoCarrito(cliente=c, compatibles=compatibles, magsafe=c.modelo in magsafe,
                         decisiones=tuple(decisiones))


def fundas_compatibles(estado):
    return tuple(v for v in estado.compatibles if v.tipo == "funda")


def coincide_estilo(variante, estilo):
    return estilo != "" and variante.estilo == estilo


# Funcional · Orden superior: min recibe una función clave (estilo preferido, precio). La misma
# función se reutiliza en las reglas 2 y 3 en vez de repetir el criterio.
def mejor_por_estilo_y_precio(candidatas, estilo):
    """Primero las del estilo preferido, después la más barata; con empate total
    gana la primera del catálogo (min devuelve la primera mínima)."""
    return min(candidatas, key=lambda v: (not coincide_estilo(v, estilo), v.precio), default=None)


# Funcional · Inmutabilidad: agregar una decisión es crear una tupla nueva (vieja + (texto,)) dentro
# de un estado nuevo; con_reemplazo y con_linea hacen lo mismo.
def con_decision(estado, texto):
    return replace(estado, decisiones=estado.decisiones + (texto,))


def con_reemplazo(estado, reemplazo):
    return replace(estado, reemplazos=estado.reemplazos + (reemplazo,))


def con_linea(estado, linea):
    return replace(estado, lineas=estado.lineas + (linea,))


# ======================================================================
# Etapa 2: reglas 1 a 4 (funciones puras EstadoCarrito -> EstadoCarrito)
# ======================================================================
# Funcional · Función pura: cada regla recibe un EstadoCarrito y devuelve OTRO. No imprime ni
# modifica nada, así que el resultado depende solo del estado recibido.
def regla_nivel_por_uso(estado):
    """Regla 1: el uso define el nivel de protección requerido."""
    uso = estado.cliente.uso
    nivel = NIVEL_POR_USO[uso]
    return con_decision(replace(estado, nivel_requerido=nivel),
                        "Regla 1: uso '" + uso + "' -> nivel " + str(nivel))


def texto_regla_2(funda, coincide, estilo):
    color = funda.color + ", " if funda.color is not None else ""
    base = "Regla 2: " + funda.producto + " (" + color + "$" + str(funda.precio) + ")"
    if coincide:
        return base + ", la más barata del estilo " + estilo
    if estilo != "":
        return base + ", no hay estilo " + estilo + " en el nivel; se toma la más barata"
    return base + ", la más barata del nivel"


def regla_eleccion_funda(estado):
    """Regla 2: funda ideal del nivel (estilo preferido, luego precio). El stock lo resuelve la regla 3."""
    estilo = estado.cliente.estilo
    nivel = estado.nivel_requerido
    funda = mejor_por_estilo_y_precio(
        (v for v in fundas_compatibles(estado) if v.nivel_proteccion == nivel), estilo)
    if funda is None:
        return con_decision(estado, "Regla 2: no hay fundas nivel " + str(nivel)
                            + " para " + estado.cliente.modelo)
    coincide = coincide_estilo(funda, estilo)
    return con_decision(replace(estado, funda_elegida=funda, elegida_coincide=coincide),
                        texto_regla_2(funda, coincide, estilo))


def otro_color_con_stock(estado):
    """Paso 3.1: otro color del mismo producto, el de mayor stock (empate: el primero)."""
    elegida = estado.funda_elegida
    return max((v for v in fundas_compatibles(estado)
                if v.handle == elegida.handle and v.sku != elegida.sku and v.stock > 0),
               key=lambda v: v.stock, default=None)


def mejor_en_nivel(estado, nivel):
    """Pasos 3.2 y 3.3: mejor funda con stock de un nivel, excluyendo el producto elegido."""
    elegida = estado.funda_elegida
    return mejor_por_estilo_y_precio(
        (v for v in fundas_compatibles(estado)
         if v.nivel_proteccion == nivel and v.stock > 0
         and not (elegida is not None and v.handle == elegida.handle)),
        estado.cliente.estilo)


# Funcional · Orden superior: filter(None, ...) descarta los niveles sin funda y next() toma la
# primera; como el generador es perezoso, los niveles siguientes ni se calculan.
def primera_por_nivel(estado):
    """Recorre los niveles desde el requerido hasta el máximo y devuelve la primera
    funda encontrada (o None). next() corta en cuanto hay una."""
    niveles = range(estado.nivel_requerido, NIVEL_MAXIMO + 1)
    return next(filter(None, (mejor_en_nivel(estado, n) for n in niveles)), None)


def motivo_sustitucion(estado, funda):
    elegida = estado.funda_elegida
    nivel = estado.nivel_requerido
    estilo = estado.cliente.estilo
    if elegida is None:
        motivo = "no hay fundas nivel " + str(nivel) + " para el modelo"
    elif funda.nivel_proteccion == nivel:
        motivo = (elegida.producto + " agotada en todos sus colores; se cambia por otra funda nivel "
                  + str(nivel))
    else:
        motivo = ("no quedan fundas nivel " + str(nivel) + " con stock; se sube a nivel "
                  + str(funda.nivel_proteccion))
    return motivo + (" (mismo estilo " + estilo + ")" if coincide_estilo(funda, estilo) else "")


# Funcional · Función pura: la cadena de sustitución (otro color, otra funda, nivel superior) es una
# serie de returns anticipados, sin una variable "funda_final" que se reasigne.
def regla_sustitucion_stock(estado):
    """Regla 3: si la funda elegida no tiene stock, se reemplaza por otro color,
    luego por otra funda del mismo nivel y luego por un nivel superior."""
    elegida = estado.funda_elegida
    if elegida is not None and elegida.stock > 0:
        return con_linea(con_decision(estado, "Regla 3: la funda elegida tiene stock ("
                                      + str(elegida.stock) + "), sin reemplazo"),
                         Linea(elegida, 1, "funda"))

    color = otro_color_con_stock(estado) if elegida is not None else None
    if color is not None:
        motivo = ("color " + str(elegida.color) + " agotado; se usa " + str(color.color)
                  + " (quedan " + str(color.stock) + ")")
        return con_linea(con_reemplazo(estado, Reemplazo(3, elegida, color, motivo)),
                         Linea(color, 1, "funda"))

    otra = primera_por_nivel(estado)
    if otra is not None:
        return con_linea(con_reemplazo(estado, Reemplazo(3, elegida, otra, motivo_sustitucion(estado, otra))),
                         Linea(otra, 1, "funda"))

    return con_decision(estado, "Regla 3: no hay ninguna funda con stock de nivel "
                        + str(estado.nivel_requerido) + " o superior para " + estado.cliente.modelo)


def regla_mica(estado):
    """Regla 4: mica obligatoria; la 9H y, si está agotada, la de Privacidad."""
    modelo = estado.cliente.modelo
    principal = ultimo(v for v in estado.compatibles if v.handle == HANDLE_MICA_PRINCIPAL)
    respaldo = ultimo(v for v in estado.compatibles if v.handle == HANDLE_MICA_RESPALDO)
    if principal is not None and principal.stock > 0:
        return con_linea(con_decision(estado, "Regla 4: " + principal.producto + " con stock ("
                                      + str(principal.stock) + ")"),
                         Linea(principal, 1, "mica"))
    if respaldo is not None and respaldo.stock > 0:
        motivo = ("la Mica Vidrio Templado 9H no existe para " + modelo if principal is None
                  else "Mica Vidrio Templado 9H agotada; se ofrece la Mica Privacidad")
        return con_linea(con_reemplazo(estado, Reemplazo(4, principal, respaldo, motivo)),
                         Linea(respaldo, 1, "mica"))
    return con_decision(estado, "Regla 4: no hay mica con stock para " + modelo)


# ======================================================================
# Cálculos del carrito con reduce (sin variables mutables)
# ======================================================================
# Funcional · Función pura: es la función que reduce aplica en cada paso (acumulado, línea) ->
# acumulado nuevo.
def sumar_linea(resumen, linea):
    """Paso del reduce: devuelve un Resumen NUEVO con la línea ya contada."""
    return Resumen(subtotal=resumen.subtotal + linea.variante.precio * linea.cantidad,
                   tiene_funda=resumen.tiene_funda or linea.rol == "funda",
                   tiene_mica=resumen.tiene_mica or linea.rol == "mica",
                   accesorios=resumen.accesorios + (1 if linea.rol == "accesorio" else 0))


# Funcional · Orden superior: reduce(sumar_linea, lineas, Resumen()) calcula subtotal, funda,
# mica y accesorios en una pasada, sin variables mutables. El presupuesto, el descuento y el
# envío gratis se derivan de este resumen.
def resumir(lineas):
    return reduce(sumar_linea, lineas, Resumen())


def forma_pack(resumen):
    return resumen.tiene_funda and resumen.tiene_mica and resumen.accesorios >= 1


# Funcional · Función pura: el descuento no se guarda en ninguna variable; se calcula cada vez
# desde las líneas, así nunca queda desactualizado.
def descuento_de(resumen):
    # Aritmética entera, igual que la versión imperativa (subtotal * 10 // 100).
    return resumen.subtotal * PORCENTAJE_DESCUENTO_PACK // 100 if forma_pack(resumen) else 0


def total_de(resumen):
    return resumen.subtotal - descuento_de(resumen)


def subtotal(estado):
    return resumir(estado.lineas).subtotal


def descuento(estado):
    return descuento_de(resumir(estado.lineas))


def total(estado):
    return total_de(resumir(estado.lineas))


# Funcional · Función pura: calcula el total hipotético sobre un Resumen nuevo; el carrito real
# no se toca para "probar" un accesorio.
def total_si_agrega(estado, variante):
    """Total proyectado si se agregara la variante como accesorio (con el
    descuento de pack que tendría ese carrito). No cambia el estado."""
    return total_de(sumar_linea(resumir(estado.lineas), Linea(variante, 1, "accesorio")))


def con_campos(estado, **cambios):
    return replace(estado, **cambios)


# ======================================================================
# Etapa 3: reglas 5 a 8
# ======================================================================
def prioridad_accesorios(estado):
    cargador = HANDLE_CARGADOR_MAGSAFE if estado.magsafe else HANDLE_CARGADOR_USBC
    return (HANDLE_PROTECTOR, HANDLE_CABLE, cargador)


def nombre_accesorio(variante):
    if variante.conector is not None and variante.tipo == "cable":
        return variante.producto + ", " + variante.conector
    return variante.producto


def considerar_accesorio(estado, prioridad, handle):
    """Paso del reduce de la regla 5: decide un accesorio y devuelve el estado siguiente."""
    accesorio = next((v for v in estado.compatibles if v.handle == handle), None)
    if accesorio is None:
        return con_decision(estado, "Regla 5: no hay " + handle + " compatible con " + estado.cliente.modelo)
    nombre = nombre_accesorio(accesorio)
    if accesorio.stock <= 0:
        return con_decision(estado, "Regla 5: " + nombre + " agotado, se omite")
    proyectado = total_si_agrega(estado, accesorio)
    if proyectado <= estado.cliente.presupuesto:
        return con_decision(con_linea(estado, Linea(accesorio, 1, "accesorio", prioridad)),
                            "Regla 5: se agrega " + nombre + " ($" + str(accesorio.precio)
                            + "), total con descuento $" + str(proyectado))
    return con_decision(estado, "Regla 5: " + nombre + " ($" + str(accesorio.precio)
                        + ") se descarta: el total sería $" + str(proyectado) + " y supera el presupuesto")


# Funcional · Orden superior: reduce lleva el estado de un accesorio al siguiente; cada paso lo
# decide considerar_accesorio y devuelve un estado nuevo.
def regla_accesorios(estado):
    """Regla 5: protector, cable y cargador, en ese orden, mientras el total
    con el descuento de pack quepa en el presupuesto."""
    return reduce(lambda e, par: considerar_accesorio(e, par[0], par[1]),
                  enumerate(prioridad_accesorios(estado), start=1), estado)


def regla_descuento_pack(estado):
    """Regla 6: 10% si el carrito tiene funda + mica + al menos un accesorio.
    El descuento no se guarda: se deriva de las líneas con reduce cada vez."""
    resumen = resumir(estado.lineas)
    if forma_pack(resumen):
        return con_decision(estado, "Regla 6: funda + mica + " + str(resumen.accesorios) + " accesorio(s) -> "
                            + str(PORCENTAJE_DESCUENTO_PACK) + "% de descuento (-$"
                            + str(descuento_de(resumen)) + ")")
    return con_decision(estado, "Regla 6: el carrito no forma un pack, sin descuento")


def excede(estado):
    return total(estado) > estado.cliente.presupuesto


def quitar_si_excede(estado, linea):
    """Paso del reduce del 7.1: quita el accesorio solo si el total aún excede."""
    if not excede(estado):
        return estado
    sin_linea = replace(estado, lineas=tuple(l for l in estado.lineas if l is not linea))
    return con_decision(sin_linea, "Regla 7: se quita " + linea.variante.producto
                        + " por exceder el presupuesto; total $" + str(total(sin_linea)))


# Funcional · Orden superior: sorted con key ordena los accesorios por prioridad, y reduce los
# recorre quitando mientras el total siga excediendo el presupuesto.
def quitar_accesorios(estado):
    """Paso 7.1: recorre los accesorios desde el de menor prioridad (número mayor)."""
    accesorios = sorted((l for l in estado.lineas if l.rol == "accesorio"),
                        key=lambda l: l.prioridad, reverse=True)
    return reduce(quitar_si_excede, accesorios, estado)


def funda_mas_barata(estado):
    """Paso 7.2: si funda + mica superan el presupuesto, la funda más barata del nivel."""
    if not excede(estado):
        return estado
    linea_funda = ultimo(l for l in estado.lineas if l.rol == "funda")
    if linea_funda is None:
        return estado
    actual = linea_funda.variante
    barata = min((v for v in fundas_compatibles(estado)
                  if v.nivel_proteccion == actual.nivel_proteccion and v.stock > 0),
                 key=lambda v: v.precio, default=None)
    if barata is None or barata.precio >= actual.precio:
        return con_decision(estado, "Regla 7: " + actual.producto + " ya es la funda más barata del nivel "
                            + str(actual.nivel_proteccion) + " con stock; no hay cambio posible")
    cambiado = replace(estado, lineas=tuple(l._replace(variante=barata) if l is linea_funda else l
                                            for l in estado.lineas))
    motivo = ("funda + mica superan el presupuesto; se cambia a la funda más barata del nivel "
              + str(actual.nivel_proteccion) + " (total $" + str(total(cambiado)) + ")")
    return con_reemplazo(cambiado, Reemplazo(7, actual, barata, motivo))


def informar_presupuesto(estado):
    """Paso 7.3: informa si el total cabe o cuál es el presupuesto mínimo."""
    t = total(estado)
    presupuesto = estado.cliente.presupuesto
    if t > presupuesto:
        return con_decision(con_campos(estado, presupuesto_alcanza=False),
                            "Regla 7: el presupuesto no alcanza; se necesitan al menos $" + str(t)
                            + " (faltan $" + str(t - presupuesto) + ")")
    return con_decision(con_campos(estado, presupuesto_alcanza=True),
                        "Regla 7: el total $" + str(t) + " cabe en el presupuesto de $" + str(presupuesto))


# Funcional · Composición: los tres pasos de la regla 7 se encadenan con reduce; la salida de
# cada paso es la entrada del siguiente.
def regla_tope_presupuesto(estado):
    """Regla 7: sus tres pasos también se encadenan con reduce."""
    return reduce(lambda e, paso: paso(e), (quitar_accesorios, funda_mas_barata, informar_presupuesto), estado)


# Funcional · Función pura: paso del reduce que elige la sugerencia de envío gratis (regla 8).
def mas_barata(mejor, variante):
    """Paso del reduce de la sugerencia: se queda con la más barata (empate: la primera)."""
    return variante if mejor is None or variante.precio < mejor.precio else mejor


def candidatas_envio(estado):
    skus = tuple(l.variante.sku for l in estado.lineas)
    return (v for v in estado.compatibles
            if v.tipo in TIPOS_ACCESORIO and v.stock > 0 and v.sku not in skus
            and UMBRAL_ENVIO_GRATIS <= total_si_agrega(estado, v) <= estado.cliente.presupuesto)


def regla_envio_gratis(estado):
    """Regla 8: envío gratis desde $25.000; si faltan menos de $3.000, se sugiere
    el accesorio más barato que llega al umbral sin pasar el presupuesto."""
    t = total(estado)
    falta = UMBRAL_ENVIO_GRATIS - t
    if t >= UMBRAL_ENVIO_GRATIS:
        return con_decision(con_campos(estado, envio_gratis=True, falta_envio=falta),
                            "Regla 8: el total supera $" + str(UMBRAL_ENVIO_GRATIS) + " -> envío gratis")
    base = con_campos(estado, envio_gratis=False, falta_envio=falta, sugerencia=None, total_con_sugerencia=0)
    if falta >= MARGEN_SUGERENCIA_ENVIO:
        return con_decision(base, "Regla 8: faltan $" + str(falta) + " para el envío gratis (más de $"
                            + str(MARGEN_SUGERENCIA_ENVIO) + "), no se sugiere accesorio")
    sugerencia = reduce(mas_barata, candidatas_envio(estado), None)
    if sugerencia is None:
        return con_decision(base, "Regla 8: faltan $" + str(falta)
                            + " para el envío gratis, pero ningún accesorio lo alcanza dentro del presupuesto")
    con_sug = total_si_agrega(estado, sugerencia)
    color = " " + sugerencia.color if sugerencia.color is not None else ""
    return con_decision(con_campos(base, sugerencia=sugerencia, total_con_sugerencia=con_sug),
                        "Regla 8: faltan $" + str(falta) + " para el envío gratis; se sugiere "
                        + sugerencia.producto + color + " ($" + str(sugerencia.precio)
                        + "), el total quedaría en $" + str(con_sug))


# ======================================================================
# Tubería: componer() encadena las 8 reglas en una sola función
# ======================================================================
# Funcional · Composición y orden superior: componer recibe funciones y DEVUELVE una función
# nueva. reduce va envolviendo cada función en la siguiente: x -> f8(...f2(f1(x))).
def componer(*funciones):
    """componer(f, g, h)(x) == h(g(f(x))): aplica las funciones en el orden en
    que se escriben, como una tubería. Se construye con reduce."""
    return reduce(lambda anterior, siguiente: lambda x: siguiente(anterior(x)), funciones, lambda x: x)


# Funcional · Composición: las 8 reglas forman una sola tubería. armar_carrito es una función
# más; para agregar o quitar una regla basta con cambiar esta lista.
armar_carrito = componer(
    regla_nivel_por_uso,      # 1
    regla_eleccion_funda,     # 2
    regla_sustitucion_stock,  # 3
    regla_mica,               # 4
    regla_accesorios,         # 5
    regla_descuento_pack,     # 6
    regla_tope_presupuesto,   # 7
    regla_envio_gratis,       # 8
)


# ======================================================================
# Etapa 4: modo interactivo
# Cada acción del cliente es una función pura que propone un carrito nuevo;
# aplicar_cambio() lo revalida con las reglas y devuelve (estado, textos).
# La sesión es una máquina de estados inmutable: paso(sesion, entrada)
# devuelve (sesion_nueva, textos). Nada aquí lee el teclado ni imprime.
# ======================================================================
# Funcional · Inmutabilidad: un cambio del cliente es un valor (las líneas propuestas y su
# descripción), no una modificación del carrito.
class CambioPropuesto(NamedTuple):
    lineas: Tuple[Linea, ...]
    descripcion: str
    es_quitar: bool = False


# Funcional · Inmutabilidad: la sesión interactiva también es inmutable; cada entrada produce una
# sesión nueva en vez de cambiar una variable "estado_menu".
@dataclass(frozen=True)
class Sesion:
    estado: EstadoCarrito
    modo: str = "menu"          # menu, quitar, color_item, color_variante, funda, agregar
    opciones: Tuple[Variante, ...] = ()
    indice_item: int = -1
    terminada: bool = False


MENU = ("\n¿Qué quieres hacer?",
        "  1) Ver carrito",
        "  2) Quitar un producto",
        "  3) Cambiar el color de un producto",
        "  4) Cambiar la funda",
        "  5) Agregar un accesorio o mica",
        "  6) Finalizar")
NUMERO_NO_VALIDO = ("Número no válido (0 = volver).",)


def detalle(variante):
    if variante.tipo == "cable":
        return " · " + variante.conector
    return " · " + variante.color if variante.color is not None else ""


def numerar(textos):
    return tuple("  " + str(n) + ") " + t for n, t in enumerate(textos, start=1))


def skus_de(lineas):
    return tuple(l.variante.sku for l in lineas)


def indice_funda(lineas):
    """Posición de la (última) línea de funda, o None."""
    return ultimo((i for i, l in enumerate(lineas) if l.rol == "funda"), None)


# --- Acciones del cliente (funciones puras: estado -> CambioPropuesto) ---
# Funcional · Función pura: las acciones construyen tuplas nuevas con cortes y comprensiones
# (sin pop, insert ni asignaciones por índice).
def accion_quitar(estado, indice):
    linea = estado.lineas[indice]
    return CambioPropuesto(estado.lineas[:indice] + estado.lineas[indice + 1:],
                           "quitar " + linea.variante.producto, es_quitar=True)


def accion_cambiar_color(estado, indice, variante):
    anterior = estado.lineas[indice].variante
    lineas = tuple(l._replace(variante=variante) if i == indice else l for i, l in enumerate(estado.lineas))
    return CambioPropuesto(lineas, "cambiar " + anterior.producto + " de " + str(anterior.color)
                           + " a " + str(variante.color))


def accion_cambiar_funda(estado, variante):
    i = indice_funda(estado.lineas)
    if i is None:
        return CambioPropuesto((Linea(variante, 1, "funda"),) + estado.lineas,
                               "agregar funda " + variante.producto)
    lineas = tuple(l._replace(variante=variante) if j == i else l for j, l in enumerate(estado.lineas))
    return CambioPropuesto(lineas, "cambiar la funda " + estado.lineas[i].variante.producto
                           + " por " + variante.producto)


def accion_agregar(estado, variante):
    rol = "mica" if variante.tipo == "mica" else "accesorio"
    linea = Linea(variante, 1, rol, len(prioridad_accesorios(estado)) + 1)
    return CambioPropuesto(estado.lineas + (linea,), "agregar " + variante.producto)


# --- Revalidación del carrito propuesto ---
def problemas_de_linea(estado, lineas, i, linea):
    v = linea.variante
    compatibles = frozenset(c.sku for c in estado.compatibles)
    chequeos = (
        (v.sku not in compatibles, v.producto + " no es compatible con " + estado.cliente.modelo),
        (v.stock < linea.cantidad, v.producto + " no tiene stock suficiente (quedan " + str(v.stock) + ")"),
        (v.sku in skus_de(lineas[:i]), v.producto + " ya está en el carrito"),
    )
    return tuple(m for falla, m in chequeos if falla)


# Funcional · Función pura: la revalidación devuelve los problemas como una tupla; no hay una
# copia de trabajo del carrito que se modifique.
def problemas_de(estado, lineas):
    por_linea = tuple(m for i, l in enumerate(lineas) for m in problemas_de_linea(estado, lineas, i, l))
    contar = lambda rol: sum(1 for l in lineas if l.rol == rol)
    return (por_linea
            + (("el carrito solo puede llevar una funda",) if contar("funda") > 1 else ())
            + (("el carrito solo puede llevar una mica",) if contar("mica") > 1 else ()))


# Funcional · Función pura: los avisos salen de comparar el estado actual con el propuesto, ambos
# sin modificarse.
def avisos_de(estado, lineas):
    """Compara el carrito actual con el propuesto y avisa qué reglas se rompen o se recuperan."""
    cliente = estado.cliente
    antes, despues = resumir(estado.lineas), resumir(lineas)
    i_antes, i_despues = indice_funda(estado.lineas), indice_funda(lineas)
    sku_antes = estado.lineas[i_antes].variante.sku if i_antes is not None else None
    nueva = lineas[i_despues].variante if i_despues is not None else None
    d_antes, d_despues = descuento_de(antes), descuento_de(despues)
    t = total_de(despues)
    gratis = t >= UMBRAL_ENVIO_GRATIS
    falta = UMBRAL_ENVIO_GRATIS - t
    cambia_funda = nueva is not None and nueva.sku != sku_antes
    candidatos = (
        (nueva is None, "Regla 2: el carrito queda sin funda"),
        (cambia_funda and nueva.nivel_proteccion < estado.nivel_requerido,
         "Regla 1: la funda es nivel " + str(nueva.nivel_proteccion if nueva else 0) + ", menor al nivel "
         + str(estado.nivel_requerido) + " recomendado para uso " + cliente.uso),
        (cambia_funda and cliente.estilo != "" and nueva.estilo != cliente.estilo,
         "Aviso: la funda es estilo " + (nueva.estilo if nueva else "") + ", no " + cliente.estilo),
        (antes.tiene_mica and not despues.tiene_mica, "Regla 4: el carrito queda sin mica (la mica es obligatoria)"),
        (not antes.tiene_mica and despues.tiene_mica, "Regla 4: el carrito vuelve a tener mica"),
        (d_antes > 0 and d_despues == 0, "Regla 6: se pierde el descuento por pack (era -$" + str(d_antes) + ")"),
        (d_antes == 0 and d_despues > 0, "Regla 6: se activa el descuento por pack (-$" + str(d_despues) + ")"),
        (t > cliente.presupuesto, "Regla 7: el total $" + str(t) + " supera tu presupuesto de $"
         + str(cliente.presupuesto)),
        (estado.envio_gratis and not gratis, "Regla 8: se pierde el envío gratis (faltan $" + str(falta) + ")"),
        (not estado.envio_gratis and gratis, "Regla 8: ahora el envío es gratis"),
        (estado.envio_gratis == gratis and not gratis and falta < MARGEN_SUGERENCIA_ENVIO,
         "Regla 8: faltan $" + str(falta) + " para el envío gratis"),
    )
    return tuple(texto for aplica, texto in candidatos if aplica)


# Funcional · Función pura: devuelve (estado nuevo, textos). Si el cambio se rechaza, el "estado
# nuevo" es el mismo carrito con una decisión más; nada se imprime aquí.
def aplicar_cambio(estado, cambio):
    """Vuelve a pasar el carrito propuesto por las reglas (compatibilidad, stock,
    una funda y una mica, descuento de la regla 6, tope de la regla 7 y envío de
    la regla 8). Devuelve (estado nuevo, textos para mostrar)."""
    cabecera = ("\nCambio solicitado: " + cambio.descripcion,)
    problemas = problemas_de(estado, cambio.lineas)
    if problemas:
        return (con_decision(estado, "Cliente: " + cambio.descripcion + " -> rechazado ("
                             + "; ".join(problemas) + ")"),
                cabecera + ("  RECHAZADO:",) + tuple("   - " + p for p in problemas))
    resumen = resumir(cambio.lineas)
    t = total_de(resumen)
    presupuesto = estado.cliente.presupuesto
    if t > presupuesto and not cambio.es_quitar:
        return (con_decision(estado, "Cliente: " + cambio.descripcion + " -> rechazado (regla 7: el total sería $"
                             + str(t) + ")"),
                cabecera + ("  RECHAZADO: el total quedaría en $" + str(t) + " y supera tu presupuesto de $"
                            + str(presupuesto) + " por $" + str(t - presupuesto) + " (regla 7)",))
    avisos = avisos_de(estado, cambio.lineas)
    nuevo = con_campos(estado, lineas=cambio.lineas, presupuesto_alcanza=t <= presupuesto,
                       envio_gratis=t >= UMBRAL_ENVIO_GRATIS, falta_envio=UMBRAL_ENVIO_GRATIS - t,
                       sugerencia=None)   # la sugerencia de la regla 8 era para el carrito anterior
    decision = "Cliente: " + cambio.descripcion + " -> aplicado, total $" + str(t) + "".join(". " + a for a in avisos)
    return (con_decision(nuevo, decision),
            cabecera + ("  APLICADO. Total $" + str(t) + " (subtotal $" + str(resumen.subtotal)
                        + ", descuento -$" + str(descuento_de(resumen)) + "), presupuesto $" + str(presupuesto),)
            + tuple("   ! " + a for a in avisos))


# --- Máquina de estados de la sesión ---
def iniciar_sesion(estado):
    """Devuelve la sesión inicial y el texto de bienvenida con la propuesta automática."""
    productos = tuple("  [" + l.rol + "] " + l.variante.producto + detalle(l.variante)
                      + " | $" + str(l.variante.precio) for l in estado.lineas)
    sugerencia = (("  Sugerencia: agrega " + estado.sugerencia.producto + " y el envío queda gratis",)
                  if estado.sugerencia is not None else ())
    return Sesion(estado), (("\n" + "-" * 70, "MODO INTERACTIVO: revisa y ajusta tu carrito", "-" * 70,
                             "Propuesta automática:") + productos
                            + ("  Total $" + str(total(estado)) + " (descuento -$" + str(descuento(estado))
                               + ") | presupuesto $" + str(estado.cliente.presupuesto),)
                            + sugerencia)


def texto_antes_de_leer(sesion):
    return MENU if sesion.modo == "menu" else ()


def entrada_por_defecto(sesion):
    """Lo que vale una entrada vacía al final del guion o del teclado (EOF)."""
    return "6" if sesion.modo == "menu" else "0"


def listado_carrito(estado):
    vacio = ("El carrito está vacío.",) if not estado.lineas else ()
    return vacio + numerar("[" + l.rol + "] " + l.variante.producto + detalle(l.variante)
                           + " | $" + str(l.variante.precio) + " | stock " + str(l.variante.stock)
                           for l in estado.lineas)


def menu_ver(sesion):
    e = sesion.estado
    return sesion, listado_carrito(e) + ("  Subtotal $" + str(subtotal(e)) + " | descuento -$" + str(descuento(e))
                                         + " | total $" + str(total(e)) + " | presupuesto $"
                                         + str(e.cliente.presupuesto),)


# Funcional · Orden superior: esta función DEVUELVE una función (un manejador del menú). Así las
# opciones 2 y 3 comparten el código y solo cambian el modo y la pregunta (clausura).
def menu_elegir_item(modo, pregunta):
    def manejar(sesion):
        if not sesion.estado.lineas:
            return sesion, listado_carrito(sesion.estado)
        return replace(sesion, modo=modo), listado_carrito(sesion.estado) + (pregunta,)
    return manejar


def menu_funda(sesion):
    e = sesion.estado
    opciones = tuple(v for v in fundas_compatibles(e) if v.stock > 0 and v.sku not in skus_de(e.lineas))
    return (replace(sesion, modo="funda", opciones=opciones),
            ("Fundas disponibles para " + e.cliente.modelo + " (nivel recomendado: " + str(e.nivel_requerido) + "):",)
            + numerar(v.producto + detalle(v) + " | nivel " + str(v.nivel_proteccion) + " | estilo " + v.estilo
                      + " | $" + str(v.precio) + " | stock " + str(v.stock) for v in opciones)
            + ("¿Cuál eliges? (número, 0 = volver)",))


def menu_agregar(sesion):
    e = sesion.estado
    tiene_mica = resumir(e.lineas).tiene_mica
    opciones = tuple(v for v in e.compatibles
                     if v.stock > 0 and v.sku not in skus_de(e.lineas)
                     and (v.tipo in TIPOS_ACCESORIO or (v.tipo == "mica" and not tiene_mica)))
    if not opciones:
        return replace(sesion, opciones=()), ("No hay más accesorios compatibles con stock.",)
    return (replace(sesion, modo="agregar", opciones=opciones),
            ("Accesorios disponibles para " + e.cliente.modelo + ":",)
            + numerar(v.producto + detalle(v) + " | $" + str(v.precio) + " | stock " + str(v.stock) for v in opciones)
            + ("¿Cuál agregas? (número, 0 = volver)",))


# Funcional · Orden superior: el menú es una tabla opción -> función. En vez de un if/elif, paso()
# busca la función y la llama. La tabla no se modifica nunca.
OPCIONES_MENU = {
    "1": menu_ver,
    "2": menu_elegir_item("quitar", "¿Qué producto quitas? (número, 0 = volver)"),
    "3": menu_elegir_item("color_item", "¿A qué producto le cambias el color? (número, 0 = volver)"),
    "4": menu_funda,
    "5": menu_agregar,
    "6": lambda sesion: (replace(sesion, terminada=True), ()),
}


def con_cambio(sesion, cambio):
    """Aplica un cambio propuesto (revalidado) y vuelve al menú."""
    estado, textos = aplicar_cambio(sesion.estado, cambio)
    return replace(sesion, estado=estado, modo="menu"), textos


def en_quitar(sesion, numero):
    if not 1 <= numero <= len(sesion.estado.lineas):
        return sesion, NUMERO_NO_VALIDO
    return con_cambio(sesion, accion_quitar(sesion.estado, numero - 1))


def en_color_item(sesion, numero):
    e = sesion.estado
    if not 1 <= numero <= len(e.lineas):
        return sesion, NUMERO_NO_VALIDO
    actual = e.lineas[numero - 1].variante
    opciones = tuple(v for v in e.compatibles
                     if v.handle == actual.handle and v.sku != actual.sku and v.stock > 0)
    if not opciones:
        return (replace(sesion, modo="menu", opciones=opciones),
                (actual.producto + " no tiene otros colores con stock para " + e.cliente.modelo + ".",))
    return (replace(sesion, modo="color_variante", opciones=opciones, indice_item=numero - 1),
            ("Colores disponibles de " + actual.producto + ":",)
            + numerar(str(v.color) + " | stock " + str(v.stock) for v in opciones)
            + ("¿Cuál eliges? (número, 0 = volver)",))


# Funcional · Orden superior: recibe una acción (función) y devuelve el manejador del listado que
# la aplica a la opción elegida.
def elegir_opcion(accion):
    """Manejador de un listado: valida el número y aplica la acción con la opción elegida."""
    def manejar(sesion, numero):
        if not 1 <= numero <= len(sesion.opciones):
            return sesion, NUMERO_NO_VALIDO
        return con_cambio(sesion, accion(sesion, sesion.opciones[numero - 1]))
    return manejar


MANEJADORES_LISTADO = {
    "quitar": en_quitar,
    "color_item": en_color_item,
    "color_variante": elegir_opcion(lambda s, v: accion_cambiar_color(s.estado, s.indice_item, v)),
    "funda": elegir_opcion(lambda s, v: accion_cambiar_funda(s.estado, v)),
    "agregar": elegir_opcion(lambda s, v: accion_agregar(s.estado, v)),
}


# Funcional · Función pura: la máquina de estados es una función (sesión, entrada) -> (sesión
# nueva, textos). No lee el teclado ni imprime; eso lo hace main().
def paso(sesion, entrada):
    """Una línea de entrada -> (sesión nueva, textos). Función pura."""
    texto = entrada.strip().lower()
    if sesion.modo == "menu":
        manejar = OPCIONES_MENU.get(texto, lambda s: (s, ("Opción no válida, elige un número del 1 al 6.",)))
        return manejar(sesion)
    numero = int(texto) if texto.isdigit() else -1
    if numero == 0:
        return replace(sesion, modo="menu"), ()
    return MANEJADORES_LISTADO[sesion.modo](sesion, numero)


# Funcional · Función pura: la recursión reemplaza al ciclo while; cada llamada procesa una
# entrada y pasa la sesión nueva a la siguiente.
def correr_guion(sesion, acciones):
    """Ejecuta una lista de entradas (casos de prueba) de forma recursiva y pura.
    Cuando se acaba el guion, se usa la entrada por defecto ("6" o "0").
    Devuelve (sesión final, todos los textos que se habrían mostrado)."""
    if sesion.terminada:
        return sesion, ()
    entrada = acciones[0] if acciones else entrada_por_defecto(sesion)
    siguiente, textos = paso(sesion, entrada)
    final, resto = correr_guion(siguiente, acciones[1:])
    return final, texto_antes_de_leer(sesion) + ("> " + entrada,) + textos + resto


# --- Datos del cliente: interpretación pura de lo que se escribe ---
def interpretar_modelo(texto, modelos):
    t = texto.strip()
    if t.isdigit() and 1 <= int(t) <= len(modelos):
        return modelos[int(t) - 1]
    return ultimo((m for m in modelos if m.lower() == t.lower()), None)


def interpretar_presupuesto(texto):
    t = texto.replace("$", "").replace(".", "").strip()
    return int(t) if t.isdigit() and int(t) > PRESUPUESTO_MINIMO else None


def interpretar_uso(texto):
    t = texto.strip().lower()
    return t if t in USOS_VALIDOS else None


def interpretar_estilo(texto):
    t = texto.strip().lower()
    return t if t == "" or t in ESTILOS_VALIDOS else None


def texto_entrada(cliente):
    return ("Entrada: " + cliente.modelo + " | presupuesto $" + str(cliente.presupuesto) + " | uso " + cliente.uso
            + " | estilo " + (cliente.estilo or "(sin preferencia)"))


# ======================================================================
# Etapa 5: salida final (funciones puras que devuelven el texto)
# ======================================================================
# Funcional · Inmutabilidad: MappingProxyType entrega el diccionario de IDs como solo lectura.
def ids_desde_filas(filas):
    """Filas de shielded_variantes_ids.csv (sku,id_variante) -> mapa inmutable SKU -> ID.
    Se salta el encabezado y las filas incompletas o con ID no numérico."""
    pares = ((f[0].strip(), f[1].strip()) for f in filas[1:] if len(f) >= 2)
    return MappingProxyType({sku: id_v for sku, id_v in pares if sku != "" and id_v.isdigit()})


def cargar_ids(ruta):
    """Borde de E/S: devuelve el mapa SKU -> ID, o None si el archivo no existe."""
    try:
        with open(ruta, "r", encoding="utf-8-sig", newline="") as archivo:
            return ids_desde_filas(tuple(csv.reader(archivo)))
    except FileNotFoundError:
        return None


def texto_carga_ids(ids, ruta):
    if ids is None:
        return "IDs de variante: no se encontró " + ruta + " (el enlace de carrito no estará disponible)"
    return "IDs de variante: " + str(len(ids)) + " cargados desde " + ruta


# Funcional · Función pura: el enlace /cart/ se arma con ",".join(...) sobre un generador, sin un
# texto acumulado que crezca dentro de un ciclo.
def enlace_carrito(estado, ids):
    """(enlace o None, SKU sin ID). El enlace es /cart/<id>:<cantidad>,... con ','.join."""
    sin_id = tuple(l.variante.sku for l in estado.lineas if l.variante.sku not in ids)
    if not estado.lineas or sin_id:
        return None, sin_id
    return URL_TIENDA + "/cart/" + ",".join(ids[l.variante.sku] + ":" + str(l.cantidad) for l in estado.lineas), ()


def con_color(variante):
    return variante.producto + (" " + variante.color if variante.color is not None else "")


def texto_productos(estado):
    vacio = ("  (el carrito está vacío)",) if not estado.lineas else ()
    return ("\nProductos:",) + vacio + tuple(
        "  [" + l.rol + "] " + l.variante.producto + detalle(l.variante) + " | " + l.variante.sku
        + " | $" + str(l.variante.precio) + " x " + str(l.cantidad) for l in estado.lineas)


def texto_totales(estado):
    presupuesto = estado.cliente.presupuesto
    d, t = descuento(estado), total(estado)
    linea_descuento = ("  Descuento:   -$" + str(d) + " (pack " + str(PORCENTAJE_DESCUENTO_PACK) + "%)" if d > 0
                       else "  Descuento:    $0 (sin pack: requiere funda + mica + al menos un accesorio)")
    linea_presupuesto = ("  Presupuesto:  $" + str(presupuesto) + " (alcanza, sobran $" + str(presupuesto - t) + ")"
                         if estado.presupuesto_alcanza else
                         "  Presupuesto:  $" + str(presupuesto) + " (NO alcanza: se necesitan al menos $" + str(t) + ")")
    if estado.envio_gratis:
        envio = ("  Envío:        GRATIS (total sobre $" + str(UMBRAL_ENVIO_GRATIS) + ")",)
    else:
        sugerencia = (("                Sugerencia: agrega " + estado.sugerencia.producto + " ($"
                       + str(estado.sugerencia.precio) + ") y el total queda en $"
                       + str(estado.total_con_sugerencia) + " con envío gratis",)
                      if estado.sugerencia is not None else ())
        envio = ("  Envío:        con costo (faltan $" + str(estado.falta_envio) + " para el envío gratis de $"
                 + str(UMBRAL_ENVIO_GRATIS) + ")",) + sugerencia
    return ("\nTotales:", "  Subtotal:     $" + str(subtotal(estado)), linea_descuento,
            "  Total:        $" + str(t), linea_presupuesto) + envio


def texto_decisiones(estado):
    return ("\nDecisiones tomadas:",) + tuple("  " + str(n) + ". " + d
                                              for n, d in enumerate(estado.decisiones, start=1))


def texto_reemplazos(estado):
    if not estado.reemplazos:
        return ()
    return ("\nReemplazos:",) + tuple(texto for r in estado.reemplazos for texto in (
        "  - Regla " + str(r.regla) + ": " + (con_color(r.original) if r.original is not None else "(sin producto)")
        + " -> " + con_color(r.reemplazo),
        "    Motivo: " + r.motivo))


def texto_enlace(estado, ids, ruta_ids):
    enlace, sin_id = enlace_carrito(estado, ids)
    if not estado.lineas:
        cuerpo = ("  No hay productos en el carrito.",)
    elif sin_id:
        cuerpo = (("  No disponible: faltan los ID de variante de " + str(len(sin_id)) + " producto(s):",)
                  + tuple("   - " + sku for sku in sin_id)
                  + ("  Genera " + ruta_ids + " con: python3 obtener_ids_variantes.py",))
    else:
        cuerpo = ("  " + enlace,) + (() if estado.presupuesto_alcanza
                                     else ("  Atención: el total supera tu presupuesto.",))
    return ("\nEnlace para pagar:",) + cuerpo


# Funcional · Composición: la salida final es la concatenación de tuplas producidas por funciones
# puras más pequeñas (productos, totales, decisiones, reemplazos y enlace).
def salida_final(estado, ids=None, ruta_ids=RUTA_IDS_VARIANTES):
    """Texto completo del resumen final, con el mismo formato que la versión
    imperativa. Función pura: no imprime; main() decide qué hacer con el texto.
    ids es el mapa SKU -> ID de variante (None o vacío = sin enlace)."""
    ids = ids if ids is not None else MappingProxyType({})
    c = estado.cliente
    cabecera = ("\n" + "#" * 70, "RESUMEN FINAL - Shielded from Day One", "#" * 70,
                "Cliente: " + c.modelo + " | uso " + c.uso + " (nivel " + str(estado.nivel_requerido) + ")"
                + " | estilo " + (c.estilo or "(sin preferencia)") + " | presupuesto $" + str(c.presupuesto))
    return (cabecera + texto_productos(estado) + texto_totales(estado) + texto_decisiones(estado)
            + texto_reemplazos(estado) + texto_enlace(estado, ids, ruta_ids))


# ======================================================================
# Etapa 6: casos de prueba (--pruebas)
# Cada caso es un dato inmutable; ejecutar_caso() es una función pura que
# devuelve el texto del caso y si pasó. main() solo imprime ese texto.
# ======================================================================
# Funcional · Inmutabilidad: los casos de prueba son datos inmutables; el stock simulado es una
# tupla de pares, no un diccionario que se pueda modificar.
class CasoPrueba(NamedTuple):
    nombre: str
    modelo: str
    presupuesto: int
    uso: str
    estilo: str = ""
    ajustes_stock: Tuple[Tuple[str, int], ...] = ()   # (SKU, stock) simulado solo durante el caso
    acciones: Optional[Tuple[str, ...]] = None        # entradas del modo interactivo (None = sin sesión)
    esperado: Optional[Tuple[str, ...]] = None        # SKU del carrito final (None = entrada inválida)
    total_esperado: Optional[int] = None
    alcanza_esperado: Optional[bool] = None
    sugerencia_esperada: Optional[str] = None


CASOS_PRUEBA = (
    CasoPrueba(nombre='Ejemplo de la propuesta (navy con 2 unidades)',
               modelo='iPhone 18 Pro',
               presupuesto=35000,
               uso='terreno',
               estilo='rugged',
               ajustes_stock=(('SH-HVM-IP18P-NAV', 2),),
               esperado=('SH-HVM-IP18P-NAV', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=32364,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Mismo cliente con el stock real del CSV',
               modelo='iPhone 18 Pro',
               presupuesto=35000,
               uso='terreno',
               estilo='rugged',
               esperado=('SH-HVG-IP18P-NEG', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=34164,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Sin funda del estilo y Mica 9H agotada',
               modelo='Redmi 14C',
               presupuesto=30000,
               uso='deporte',
               estilo='naturaleza',
               esperado=('SH-HVC-RM14C-TRA', 'SH-MPR-RM14C', 'SH-PCA-RM14C'),
               total_esperado=25173,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Funda del estilo agotada -> otra del mismo nivel',
               modelo='Redmi 14C',
               presupuesto=30000,
               uso='estudiante',
               estilo='naturaleza',
               esperado=('SH-CSN-RM14C', 'SH-MPR-RM14C', 'SH-PCA-RM14C'),
               total_esperado=26973,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Nivel 1 completo agotado -> nivel superior',
               modelo='Galaxy A06',
               presupuesto=30000,
               uso='diario',
               estilo='minimal',
               ajustes_stock=(('SH-LSC-GA06-TRA', 0), ('SH-LSS-GA06-NEG', 0), ('SH-LSS-GA06-NAV', 0), ('SH-LSS-GA06-BLA', 0), ('SH-LSS-GA06-CEL', 0)),
               esperado=('SH-CSN-GA06', 'SH-MIC-GA06', 'SH-PCA-GA06'),
               total_esperado=25173,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='iPhone 13: cable Lightning',
               modelo='iPhone 13',
               presupuesto=26000,
               uso='diario',
               estilo='',
               esperado=('SH-LSC-IP13-TRA', 'SH-MIC-IP13', 'SH-PCA-IP13', 'SH-CAB-L'),
               total_esperado=25164,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Funda + mica superan el presupuesto -> funda más barata',
               modelo='iPhone 16',
               presupuesto=21000,
               uso='terreno',
               estilo='rugged',
               esperado=('SH-HVC-IP16-TRA', 'SH-MIC-IP16'),
               total_esperado=20980,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Presupuesto insuficiente -> informar mínimo',
               modelo='iPhone 16',
               presupuesto=15000,
               uso='terreno',
               estilo='rugged',
               esperado=('SH-HVC-IP16-TRA', 'SH-MIC-IP16'),
               total_esperado=20980,
               alcanza_esperado=False,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Cerca del envío gratis -> sugerir accesorio',
               modelo='Galaxy S26 Ultra',
               presupuesto=27000,
               uso='terreno',
               estilo='rugged',
               esperado=('SH-HVM-GS26U-NEG', 'SH-MIC-GS26U'),
               total_esperado=23980,
               alcanza_esperado=True,
               sugerencia_esperada='SH-GRP-NEG'),
    CasoPrueba(nombre='Entrada inválida',
               modelo='iPhone 12',
               presupuesto=5000,
               uso='oficina',
               estilo='retro',
               esperado=None),
    CasoPrueba(nombre='iPhone 13 estudiante gamer: nivel 2 con cable Lightning',
               modelo='iPhone 13',
               presupuesto=32000,
               uso='estudiante',
               estilo='gamer',
               esperado=('SH-CSN-IP13', 'SH-MIC-IP13', 'SH-PCA-IP13', 'SH-CAB-L'),
               total_esperado=31464,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Presupuesto insuficiente con la funda más barata del nivel',
               modelo='Galaxy A06',
               presupuesto=12000,
               uso='diario',
               estilo='',
               esperado=('SH-LSC-GA06-TRA', 'SH-MIC-GA06'),
               total_esperado=15980,
               alcanza_esperado=False,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Sugerencia de envío gratis con descuento de pack activo',
               modelo='Galaxy A16',
               presupuesto=29000,
               uso='terreno',
               estilo='minimal',
               esperado=('SH-HVC-GA16-TRA', 'SH-MIC-GA16', 'SH-PCA-GA16'),
               total_esperado=23373,
               alcanza_esperado=True,
               sugerencia_esperada='SH-GRP-NEG'),
    CasoPrueba(nombre='Interactivo: quitar la mica rompe la regla 4 y elimina el descuento',
               modelo='iPhone 18 Pro',
               presupuesto=35000,
               uso='terreno',
               estilo='rugged',
               ajustes_stock=(('SH-HVM-IP18P-NAV', 2),),
               acciones=('2', '2', '6'),
               esperado=('SH-HVM-IP18P-NAV', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=29970,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Interactivo: cargador rechazado por presupuesto, grip aceptado',
               modelo='Galaxy S26 Ultra',
               presupuesto=27000,
               uso='terreno',
               estilo='rugged',
               acciones=('5', '1', '5', '3', '6'),
               esperado=('SH-HVM-GS26U-NEG', 'SH-MIC-GS26U', 'SH-GRP-NEG'),
               total_esperado=26973,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Interactivo: cambiar el color de la funda',
               modelo='iPhone 18 Pro',
               presupuesto=35000,
               uso='terreno',
               estilo='rugged',
               acciones=('3', '1', '1', '6'),
               esperado=('SH-HVG-IP18P-STL', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=34164,
               alcanza_esperado=True,
               sugerencia_esperada=None),
    CasoPrueba(nombre='Interactivo: opción inválida y funda de nivel menor al requerido',
               modelo='iPhone 18 Pro',
               presupuesto=35000,
               uso='terreno',
               estilo='rugged',
               ajustes_stock=(('SH-HVM-IP18P-NAV', 2),),
               acciones=('9', '4', '7', '6'),
               esperado=('SH-LSC-IP18P-TRA', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=25164,
               alcanza_esperado=True,
               sugerencia_esperada=None),
)


def fallas_del_caso(caso, estado):
    """Diferencias entre el carrito final y lo esperado (mismos textos que la versión imperativa)."""
    skus = list(skus_de(estado.lineas))
    t = total(estado)
    sugerencia = estado.sugerencia.sku if estado.sugerencia is not None else None
    esperado = list(caso.esperado)
    chequeos = (
        (skus != esperado, "SKU esperados " + str(esperado) + ", obtenidos " + str(skus)),
        (t != caso.total_esperado, "total esperado $" + str(caso.total_esperado) + ", obtenido $" + str(t)),
        (estado.presupuesto_alcanza != caso.alcanza_esperado,
         "alcanza esperado " + str(caso.alcanza_esperado) + ", obtenido " + str(estado.presupuesto_alcanza)),
        (sugerencia != caso.sugerencia_esperada,
         "sugerencia esperada " + str(caso.sugerencia_esperada) + ", obtenida " + str(sugerencia)),
    )
    return tuple(m for falla, m in chequeos if falla)


# Funcional · Función pura: un caso de prueba es una función de sus datos. Como no hay estado
# global que restaurar, los casos no se afectan entre sí.
def ejecutar_caso(catalogo, ids, caso):
    """Caso -> (textos, pasó). Valida la entrada, arma el carrito con la tubería
    de 8 reglas, corre la sesión si el caso trae acciones y compara el resultado."""
    cliente = normalizar_cliente(Cliente(caso.modelo, caso.presupuesto, caso.uso, caso.estilo))
    cabecera = ("\n" + "=" * 70, "CASO: " + caso.nombre, "=" * 70, texto_entrada(cliente))
    errores = validar_cliente(cliente, modelos_del_catalogo(catalogo))
    if errores:
        ok = caso.esperado is None
        return (cabecera + ("Entrada rechazada:",) + tuple("  - " + e for e in errores)
                + ("RESULTADO: OK (se esperaba rechazo)" if ok else "RESULTADO: FALLA (no se esperaba rechazo)",)), ok
    catalogo_caso, avisos = simular_stock(catalogo, dict(caso.ajustes_stock))
    estado = armar_carrito(estado_inicial(cliente, catalogo_caso, avisos))
    if caso.acciones is not None:
        sesion, bienvenida = iniciar_sesion(estado)
        final, textos_sesion = correr_guion(sesion, caso.acciones)
        estado, textos_sesion = final.estado, bienvenida + textos_sesion
    else:
        textos_sesion = ()
    fallas = fallas_del_caso(caso, estado)
    resultado = ("RESULTADO: OK",) if not fallas else ("RESULTADO: FALLA",) + tuple("  - " + f for f in fallas)
    return cabecera + textos_sesion + salida_final(estado, ids) + resultado, not fallas


def ejecutar_pruebas(catalogo, ids, casos=CASOS_PRUEBA):
    """Todos los casos -> (textos, cantidad OK, cantidad con falla). El conteo usa reduce."""
    resultados = tuple(ejecutar_caso(catalogo, ids, caso) for caso in casos)
    # Funcional · Orden superior: el conteo de casos OK es un reduce, sin un contador mutable.
    correctos = reduce(lambda n, r: n + (1 if r[1] else 0), resultados, 0)
    textos = tuple(t for textos_caso, _ in resultados for t in textos_caso)
    return (textos + ("\n" + "=" * 70, "Casos OK: " + str(correctos) + " | Casos con falla: "
                      + str(len(resultados) - correctos))), correctos, len(resultados) - correctos


# ======================================================================
# Programa principal: el ÚNICO lugar que lee el teclado e imprime
# ======================================================================
# Funcional · Efectos en los bordes: main() es el único lugar que lee el teclado e imprime. Aquí
# sí hay un ciclo y una variable que se reasigna (sesion): es el borde imperativo que conecta las
# funciones puras con el mundo exterior. Aun así, cada sesión anterior no se modifica.
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not os.path.isfile(RUTA_CSV):
        print("No se encontró el catálogo:", RUTA_CSV)
        print("Deja shielded_productos_shopify.csv en la misma carpeta que este script.")
        return 1
    catalogo, filas_leidas = cargar_catalogo(RUTA_CSV)
    modelos = modelos_del_catalogo(catalogo)
    print("Catálogo:", len(catalogo), "variantes cargadas,",
          filas_leidas - len(catalogo), "filas descartadas de", filas_leidas)
    ids = cargar_ids(RUTA_IDS_VARIANTES)
    print(texto_carga_ids(ids, RUTA_IDS_VARIANTES))

    if len(argv) > 0 and argv[0] == "--pruebas":
        textos, _correctos, con_falla = ejecutar_pruebas(catalogo, ids)
        print("\n".join(textos))
        return 0 if con_falla == 0 else 1

    # Funcional · Orden superior: preguntar recibe la función que interpreta la respuesta; las cuatro
    # preguntas reutilizan el mismo ciclo de lectura.
    def preguntar(pregunta, interpretar, error):
        valor = interpretar(input(pregunta))
        while valor is None:
            print(error)
            valor = interpretar(input(pregunta))
        return valor

    print("\nShielded from Day One - protege tu celular nuevo desde el primer día")
    print("\nModelos disponibles:")
    print("\n".join("  " + str(n) + ") " + m for n, m in enumerate(modelos, start=1)))
    try:
        cliente = Cliente(
            preguntar("Modelo de tu celular (número o nombre): ",
                      lambda t: interpretar_modelo(t, modelos), "  Modelo no válido."),
            preguntar("Presupuesto máximo en CLP (mayor que $" + str(PRESUPUESTO_MINIMO) + "): ",
                      interpretar_presupuesto, "  Presupuesto no válido."),
            preguntar("Tipo de uso (diario, estudiante, terreno, deporte): ", interpretar_uso, "  Uso no válido."),
            preguntar("Estilo preferido (minimal, rugged, tech, naturaleza, gamer; Enter = ninguno): ",
                      interpretar_estilo, "  Estilo no válido."))
    except (EOFError, KeyboardInterrupt):
        print("\nEntrada terminada.")
        return 0

    print("\n" + "=" * 70)
    print("CASO: Tu carrito Shielded from Day One")
    print("=" * 70)
    print(texto_entrada(cliente))

    sesion, textos = iniciar_sesion(armar_carrito(estado_inicial(cliente, catalogo)))
    print("\n".join(textos))
    while not sesion.terminada:
        if texto_antes_de_leer(sesion):
            print("\n".join(texto_antes_de_leer(sesion)))
        try:
            entrada = input("> ")
        except (EOFError, KeyboardInterrupt):
            entrada = entrada_por_defecto(sesion)
        sesion, textos = paso(sesion, entrada)
        if textos:
            print("\n".join(textos))

    print("\n".join(salida_final(sesion.estado, ids)))
    print("\nGracias por armar tu kit Shielded from Day One.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
