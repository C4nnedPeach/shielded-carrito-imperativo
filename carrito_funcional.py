# -*- coding: utf-8 -*-
# Carrito Evento Especial "Protegido desde un inicio" - Shielded
# Versión FUNCIONAL.
#
# Cómo se aplica el paradigma funcional en este archivo:
#   - Datos inmutables: cada variante es una dataclass congelada (frozen) y el
#     catálogo es una TUPLA de variantes. Las filas del CSV se leen como vistas
#     de solo lectura (MappingProxyType). Nada se modifica después de crearse.
#   - Funciones puras: reciben datos y devuelven datos nuevos, sin imprimir,
#     sin leer archivos y sin cambiar sus argumentos. Con la misma entrada
#     siempre dan la misma salida.
#   - Funciones de orden superior: map, filter y functools.reduce reemplazan a
#     los ciclos; varias funciones devuelven otras funciones (por ejemplo, el
#     predicado de compatibilidad para un modelo).
#   - Composición: componer(f, g, h) arma una tubería que encadena funciones;
#     la carga del catálogo ya se escribe así, y las 8 reglas del carrito se
#     encadenarán de la misma forma en las próximas etapas.
#   - Efectos aislados: leer archivos e imprimir solo ocurre en la "frontera"
#     (leer_csv y main). Todo lo demás es lógica pura y se puede probar sola.
#
# Etapa 1: carga del catálogo como tupla inmutable de variantes.
#
# Uso:
#   python carrito_funcional.py   -> carga el catálogo y muestra un resumen

import csv
import os
import sys
from dataclasses import dataclass, replace
from functools import reduce
from itertools import accumulate
from operator import attrgetter, itemgetter
from types import MappingProxyType
from typing import Callable, Mapping, NamedTuple, Optional, Tuple

CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RUTA_CSV = os.path.join(CARPETA_SCRIPT, "shielded_productos_shopify.csv")
RUTA_IDS_VARIANTES = os.path.join(CARPETA_SCRIPT, "shielded_variantes_ids.csv")

TIPOS_ACCESORIO = ("protector-cámara", "cable", "cargador", "grip", "correa")
MODELOS_LIGHTNING = ("iPhone 13",)          # el resto de los modelos usa USB-C
CLAVES_MULTIPLES = ("uso", "conector")      # etiquetas que pueden repetirse

Fila = Mapping[str, str]                    # una fila del CSV, de solo lectura
Pares = Tuple[Tuple[str, str], ...]         # "diccionario" inmutable: ((clave, valor), ...)


# ----------------------------------------------------------------------
# Tipos de datos inmutables
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Variante:
    """Una variante vendible (un SKU). frozen=True: cualquier asignación lanza error."""
    handle: str
    producto: str
    coleccion: str
    tipo: str
    nivel_proteccion: int
    estilo: str
    usos: Tuple[str, ...]
    compatibilidad: str
    modelo: Optional[str]
    color: Optional[str]
    conector: Optional[str]
    precio: int
    stock: int
    sku: str
    etiquetas: Tuple[str, ...]
    id_shopify: Optional[str] = None


class ProductoCSV(NamedTuple):
    """Datos del producto, que en el CSV de Shopify solo vienen en su primera fila."""
    handle: str
    titulo: str
    estado: str
    nombres_opciones: Tuple[str, str, str]
    etiquetas: Tuple[str, ...]
    pares: Pares


Catalogo = Tuple[Variante, ...]


# ----------------------------------------------------------------------
# Utilidades funcionales genéricas
# ----------------------------------------------------------------------
def componer(*funciones: Callable) -> Callable:
    """componer(f, g, h)(x) == h(g(f(x))): aplica las funciones de izquierda a derecha."""
    return lambda valor: reduce(lambda acumulado, funcion: funcion(acumulado), funciones, valor)


def buscar(pares: Pares, clave: str, defecto=None):
    """Último valor asociado a la clave (como un diccionario que se sobrescribe)."""
    return reduce(lambda actual, par: par[1] if par[0] == clave else actual, pares, defecto)


def todos(pares: Pares, clave: str) -> Tuple[str, ...]:
    """Todos los valores de una clave repetida, en orden."""
    return tuple(map(itemgetter(1), filter(lambda par: par[0] == clave, pares)))


def a_entero(texto: str) -> int:
    return int(float(texto)) if texto != "" else 0


# ----------------------------------------------------------------------
# Lectura del CSV de Shopify: funciones puras sobre filas ya leídas
# ----------------------------------------------------------------------
def separar_etiquetas(texto: str) -> Tuple[str, ...]:
    """'coleccion:heavy-shield, uso:terreno' -> ('coleccion:heavy-shield', 'uso:terreno')."""
    return tuple(filter(lambda etiqueta: etiqueta != "", map(str.strip, texto.split(","))))


def pares_de_etiquetas(etiquetas: Tuple[str, ...]) -> Pares:
    """('nivel:3', 'uso:terreno') -> (('nivel', '3'), ('uso', 'terreno'))."""
    return tuple(map(lambda etiqueta: tuple(map(str.strip, etiqueta.split(":", 1))),
                     filter(lambda etiqueta: ":" in etiqueta, etiquetas)))


def producto_de_fila(fila: Fila) -> ProductoCSV:
    etiquetas = separar_etiquetas(fila["Tags"])
    return ProductoCSV(handle=fila["Handle"], titulo=fila["Title"], estado=fila["Status"],
                       nombres_opciones=(fila["Option1 Name"], fila["Option2 Name"], fila["Option3 Name"]),
                       etiquetas=etiquetas, pares=pares_de_etiquetas(etiquetas))


def con_producto(anterior: Tuple[Optional[ProductoCSV], Optional[Fila]], fila: Fila):
    """Paso de accumulate: une cada fila con el producto vigente, sin variables mutables.
    Si la fila trae Title empieza un producto nuevo; si no, se hereda el anterior."""
    producto = producto_de_fila(fila) if fila["Title"] != "" else anterior[0]
    return (producto, fila)


def filas_con_producto(filas: Tuple[Fila, ...]) -> Tuple[Tuple[ProductoCSV, Fila], ...]:
    # accumulate arrastra el producto de fila en fila; [1:] quita el valor inicial
    return tuple(accumulate(filas, con_producto, initial=(None, None)))[1:]


def es_fila_de_variante(par: Tuple[Optional[ProductoCSV], Fila]) -> bool:
    """Descarta filas de imagen, productos en borrador y variantes sin SKU."""
    producto, fila = par
    return (producto is not None
            and fila["Handle"] == producto.handle
            and fila["Option1 Value"] != ""
            and producto.estado == "active"
            and fila["Variant SKU"].strip() != "")


def opciones_de(producto: ProductoCSV, fila: Fila) -> Pares:
    """(('Modelo', 'iPhone 13'), ('Color', 'Negro')): nombre de opción -> valor."""
    valores = (fila["Option1 Value"], fila["Option2 Value"], fila["Option3 Value"])
    return tuple(filter(lambda par: par[1] != "", zip(producto.nombres_opciones, valores)))


def variante_de(par: Tuple[ProductoCSV, Fila]) -> Variante:
    producto, fila = par
    opciones = opciones_de(producto, fila)
    conectores = todos(producto.pares, "conector")
    conector = buscar(opciones, "Conector", conectores[0] if len(conectores) > 0 else None)
    return Variante(handle=producto.handle, producto=producto.titulo,
                    coleccion=buscar(producto.pares, "coleccion", ""),
                    tipo=buscar(producto.pares, "tipo", ""),
                    nivel_proteccion=a_entero(buscar(producto.pares, "nivel", "")),
                    estilo=buscar(producto.pares, "estilo", ""),
                    usos=todos(producto.pares, "uso"),
                    compatibilidad=buscar(producto.pares, "compat", ""),
                    modelo=buscar(opciones, "Modelo"), color=buscar(opciones, "Color"),
                    conector=conector, precio=a_entero(fila["Variant Price"]),
                    stock=a_entero(fila["Variant Inventory Qty"]),
                    sku=fila["Variant SKU"].strip(), etiquetas=producto.etiquetas)


# La carga completa es una composición de funciones puras:
#   filas -> (producto, fila) -> solo filas de variante -> Variante -> tupla
cargar_catalogo: Callable[[Tuple[Fila, ...]], Catalogo] = componer(
    filas_con_producto,
    lambda pares: filter(es_fila_de_variante, pares),
    lambda pares: map(variante_de, pares),
    tuple,
)


def ids_desde_filas(filas: Tuple[Fila, ...]) -> Pares:
    """Filas de shielded_variantes_ids.csv -> (('SH-MIC-IP13', '4012...'), ...)."""
    return tuple(filter(lambda par: par[0] != "" and par[1].isdigit(),
                        map(lambda fila: ((fila.get("sku") or "").strip(),
                                          (fila.get("id_variante") or "").strip()), filas)))


def con_ids_shopify(catalogo: Catalogo, ids: Pares) -> Catalogo:
    """Catálogo NUEVO con el ID de Shopify en cada variante que lo tenga."""
    return tuple(map(lambda v: replace(v, id_shopify=buscar(ids, v.sku, v.id_shopify)), catalogo))


# ----------------------------------------------------------------------
# Consultas sobre el catálogo (funciones puras)
# ----------------------------------------------------------------------
def sin_repetir(valores) -> tuple:
    """Elimina repetidos conservando el orden de aparición."""
    return reduce(lambda vistos, valor: vistos if valor in vistos else vistos + (valor,), valores, ())


def modelos(catalogo: Catalogo) -> Tuple[str, ...]:
    return sin_repetir(filter(lambda modelo: modelo is not None, map(attrgetter("modelo"), catalogo)))


def modelos_magsafe(catalogo: Catalogo) -> Tuple[str, ...]:
    """Los iPhone del catálogo tienen MagSafe."""
    return tuple(filter(lambda modelo: modelo.startswith("iPhone"), modelos(catalogo)))


def conector_de(modelo: str) -> str:
    return "lightning" if modelo in MODELOS_LIGHTNING else "usb-c"


def extremo_celular(variante: Variante) -> Optional[str]:
    """Conector del lado del celular en un cable: 'USB-C a Lightning' -> 'lightning'."""
    if variante.tipo != "cable" or variante.conector is None:
        return None
    return variante.conector.split(" a ")[-1].strip().lower()


def es_compatible_con(modelo: str, tiene_magsafe: bool, conector: str) -> Callable[[Variante], bool]:
    """Función de orden superior: devuelve el predicado de compatibilidad para un celular."""
    def predicado(variante: Variante) -> bool:
        if variante.tipo == "cable":
            return extremo_celular(variante) == conector
        if variante.modelo is not None:
            return variante.modelo == modelo
        if variante.compatibilidad == "magsafe":
            return tiene_magsafe
        return True                                     # accesorio universal
    return predicado


def compatibles_con(catalogo: Catalogo, modelo: str) -> Catalogo:
    predicado = es_compatible_con(modelo, modelo in modelos_magsafe(catalogo), conector_de(modelo))
    return tuple(filter(predicado, catalogo))


def buscar_por_sku(catalogo: Catalogo, sku: str) -> Optional[Variante]:
    return next(filter(lambda v: v.sku == sku, catalogo), None)


def contar_por(catalogo: Catalogo, campo: str) -> Pares:
    """((valor, cantidad), ...) en orden de aparición, sin diccionarios mutables."""
    valores = tuple(map(attrgetter(campo), catalogo))
    return tuple(map(lambda valor: (valor, valores.count(valor)), sin_repetir(valores)))


def con_stock(catalogo: Catalogo, ajustes: Pares) -> Catalogo:
    """Catálogo NUEVO con el stock simulado; el original no cambia (no hay que restaurarlo)."""
    return tuple(map(lambda v: replace(v, stock=buscar(ajustes, v.sku, v.stock)), catalogo))


def descripcion(variante: Variante) -> str:
    if variante.tipo == "cable" and variante.conector is not None:
        return variante.producto + " · " + variante.conector
    if variante.color is not None:
        return variante.producto + " · " + variante.color
    return variante.producto


def linea_variante(variante: Variante) -> str:
    return ("   " + descripcion(variante) + " | nivel " + str(variante.nivel_proteccion)
            + " | $" + str(variante.precio) + " | stock " + str(variante.stock) + " | " + variante.sku)


def texto_resumen(catalogo: Catalogo, filas_leidas: int, ids_cargados: int, modelo_muestra: str) -> str:
    """Arma todo el informe como texto; main solo lo imprime."""
    lineas = (
        ("Catálogo: " + str(len(catalogo)) + " variantes cargadas, "
         + str(filas_leidas - len(catalogo)) + " filas descartadas de " + str(filas_leidas)),
        "IDs de variante de Shopify: " + (str(ids_cargados) if ids_cargados > 0 else "no disponibles"),
        ("Modelos: " + str(len(modelos(catalogo))) + " | con MagSafe: "
         + str(len(modelos_magsafe(catalogo)))),
        "",
        "Variantes por colección:",
    ) + tuple(map(lambda par: "   " + par[0] + " " + str(par[1]), contar_por(catalogo, "coleccion"))) + (
        "",
        "Variantes por tipo:",
    ) + tuple(map(lambda par: "   " + par[0] + " " + str(par[1]), contar_por(catalogo, "tipo"))) + (
        "",
        "Muestra - variantes compatibles con " + modelo_muestra + ":",
    ) + tuple(map(linea_variante, compatibles_con(catalogo, modelo_muestra)))
    return "\n".join(lineas)


# ----------------------------------------------------------------------
# Frontera de efectos: lectura de archivos y consola
# ----------------------------------------------------------------------
def leer_csv(ruta: str) -> Tuple[Fila, ...]:
    """ÚNICA función que lee archivos. Devuelve filas de solo lectura."""
    with open(ruta, "r", encoding="utf-8-sig", newline="") as archivo:
        return tuple(map(MappingProxyType, csv.DictReader(archivo)))


def main() -> int:
    if not os.path.isfile(RUTA_CSV):
        print("No se encontró el catálogo:", RUTA_CSV)
        print("Deja shielded_productos_shopify.csv en la misma carpeta que este script.")
        return 1

    filas = leer_csv(RUTA_CSV)
    ids = ids_desde_filas(leer_csv(RUTA_IDS_VARIANTES)) if os.path.isfile(RUTA_IDS_VARIANTES) else ()
    catalogo = con_ids_shopify(cargar_catalogo(filas), ids)

    print(texto_resumen(catalogo, len(filas), len(ids), "iPhone 18 Pro"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
