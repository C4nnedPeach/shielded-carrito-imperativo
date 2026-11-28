# -*- coding: utf-8 -*-
# Carrito Evento Especial "Protegido desde un inicio" - Shielded
# Versión ORIENTADA A OBJETOS.
#
# Cómo se aplica el paradigma orientado a objetos en este archivo:
#   - Cada concepto del dominio es una clase con sus datos y su comportamiento:
#     Variante (un producto vendible), Catalogo (el conjunto de variantes) y,
#     en las etapas siguientes, Cliente, Carrito y las reglas.
#   - Encapsulamiento: los atributos son no públicos (prefijo _). Desde fuera
#     solo se leen mediante propiedades de solo lectura, y el único dato que
#     puede cambiar (el stock) se modifica con un método que lo valida.
#   - Responsabilidades: la Variante sabe si es compatible con un modelo o si
#     tiene stock; el Catalogo sabe cargarse desde el CSV y responder
#     consultas (compatibles, modelos, búsqueda por SKU).
#   - Las 8 reglas serán subclases de una clase abstracta Regla y se aplicarán
#     por polimorfismo con aplicar(carrito) (próximas etapas).
#
# Etapa 1: clases Variante y Catalogo (carga de shielded_productos_shopify.csv).
#
# Uso:
#   python carrito_oo.py   -> carga el catálogo y muestra un resumen

import csv
import os
import sys

CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RUTA_CSV = os.path.join(CARPETA_SCRIPT, "shielded_productos_shopify.csv")
RUTA_IDS_VARIANTES = os.path.join(CARPETA_SCRIPT, "shielded_variantes_ids.csv")


class Variante:
    """Una variante vendible del catálogo (un SKU): producto + modelo + color/conector."""

    def __init__(self, handle, producto, coleccion, tipo, nivel_proteccion, estilo, usos,
                 compatibilidad, modelo, color, conector, precio, stock, sku, etiquetas):
        self._handle = handle
        self._producto = producto
        self._coleccion = coleccion
        self._tipo = tipo
        self._nivel_proteccion = nivel_proteccion
        self._estilo = estilo
        self._usos = tuple(usos)            # tuplas: el exterior no puede mutarlas
        self._compatibilidad = compatibilidad
        self._modelo = modelo
        self._color = color
        self._conector = conector
        self._precio = precio
        self._stock = stock
        self._sku = sku
        self._etiquetas = tuple(etiquetas)
        self._id_shopify = None             # se asigna si se carga el archivo de IDs

    # --- Propiedades de solo lectura (encapsulamiento) ------------------
    @property
    def handle(self):
        return self._handle

    @property
    def producto(self):
        return self._producto

    @property
    def coleccion(self):
        return self._coleccion

    @property
    def tipo(self):
        return self._tipo

    @property
    def nivel_proteccion(self):
        return self._nivel_proteccion

    @property
    def estilo(self):
        return self._estilo

    @property
    def usos(self):
        return self._usos

    @property
    def compatibilidad(self):
        return self._compatibilidad

    @property
    def modelo(self):
        return self._modelo

    @property
    def color(self):
        return self._color

    @property
    def conector(self):
        return self._conector

    @property
    def precio(self):
        return self._precio

    @property
    def stock(self):
        return self._stock

    @property
    def sku(self):
        return self._sku

    @property
    def etiquetas(self):
        return self._etiquetas

    @property
    def id_shopify(self):
        return self._id_shopify

    # --- Comportamiento ------------------------------------------------
    def tiene_stock(self, cantidad=1):
        return self._stock >= cantidad

    def es_funda(self):
        return self._tipo == "funda"

    def es_mica(self):
        return self._tipo == "mica"

    def es_cable(self):
        return self._tipo == "cable"

    def es_accesorio(self):
        return self._tipo in Catalogo.TIPOS_ACCESORIO

    def extremo_celular(self):
        """Conector del lado del celular en un cable: 'USB-C a Lightning' -> 'lightning'."""
        if not self.es_cable() or self._conector is None:
            return None
        return self._conector.split(" a ")[-1].strip().lower()

    def es_compatible_con(self, modelo, tiene_magsafe, conector_celular):
        """Indica si la variante sirve para un celular con esas características."""
        if self.es_cable():
            return self.extremo_celular() == conector_celular
        if self._modelo is not None:
            return self._modelo == modelo
        if self._compatibilidad == "magsafe":
            return tiene_magsafe
        return True                         # accesorio universal

    def cambiar_stock(self, nuevo_stock):
        """Único punto por donde cambia el estado de la variante."""
        if nuevo_stock < 0:
            raise ValueError("El stock no puede ser negativo: " + str(nuevo_stock))
        self._stock = nuevo_stock

    def asignar_id_shopify(self, id_shopify):
        if not str(id_shopify).isdigit():
            raise ValueError("ID de variante inválido: " + str(id_shopify))
        self._id_shopify = str(id_shopify)

    def descripcion(self):
        """Nombre legible: producto · color (o · conector en los cables)."""
        if self.es_cable() and self._conector is not None:
            return self._producto + " · " + self._conector
        if self._color is not None:
            return self._producto + " · " + self._color
        return self._producto

    def __repr__(self):
        return "Variante(" + self._sku + ", " + self.descripcion() + ", $" + str(self._precio) \
               + ", stock " + str(self._stock) + ")"


class Catalogo:
    """Conjunto de variantes de la tienda, cargado desde el CSV de exportación de Shopify."""

    TIPOS_ACCESORIO = ("protector-cámara", "cable", "cargador", "grip", "correa")
    MODELOS_LIGHTNING = ("iPhone 13",)      # el resto de los modelos usa USB-C
    _CLAVES_MULTIPLES = ("uso", "conector") # etiquetas que pueden repetirse

    def __init__(self, ruta_csv):
        self._ruta_csv = ruta_csv
        self._variantes = []
        self._por_sku = {}
        self._modelos = []
        self._modelos_magsafe = []
        self._filas_leidas = 0
        self._filas_descartadas = 0
        self._stock_original = {}           # para deshacer simulaciones de inventario
        self._cargar()

    # --- Carga desde el CSV (métodos no públicos) ------------------------
    def _cargar(self):
        if not os.path.isfile(self._ruta_csv):
            raise FileNotFoundError("No se encontró el catálogo: " + self._ruta_csv)

        with open(self._ruta_csv, "r", encoding="utf-8-sig", newline="") as archivo:
            producto = None                 # datos del producto de la fila anterior
            for fila in csv.DictReader(archivo):
                self._filas_leidas += 1
                # En el CSV de Shopify los datos del producto solo vienen en la
                # primera fila de cada Handle; las demás filas son variantes.
                if fila["Title"] != "":
                    producto = self._leer_producto(fila)
                variante = self._crear_variante(fila, producto)
                if variante is None:
                    self._filas_descartadas += 1
                else:
                    self._agregar(variante)

    @classmethod
    def _leer_producto(cls, fila):
        etiquetas, datos = cls._procesar_etiquetas(fila["Tags"])
        return {"handle": fila["Handle"], "titulo": fila["Title"], "estado": fila["Status"],
                "opciones": (fila["Option1 Name"], fila["Option2 Name"], fila["Option3 Name"]),
                "etiquetas": etiquetas, "datos": datos}

    @classmethod
    def _procesar_etiquetas(cls, texto):
        """'coleccion:heavy-shield, uso:terreno, ...' -> (lista cruda, diccionario clave/valor)."""
        etiquetas = []
        datos = {clave: [] for clave in cls._CLAVES_MULTIPLES}
        for etiqueta in texto.split(","):
            etiqueta = etiqueta.strip()
            if etiqueta == "":
                continue
            etiquetas.append(etiqueta)
            if ":" in etiqueta:
                clave, valor = etiqueta.split(":", 1)
                clave, valor = clave.strip(), valor.strip()
                if clave in cls._CLAVES_MULTIPLES:
                    datos[clave].append(valor)
                else:
                    datos[clave] = valor
        return etiquetas, datos

    @staticmethod
    def _crear_variante(fila, producto):
        """Devuelve la Variante de la fila, o None si la fila se descarta."""
        if producto is None or fila["Handle"] != producto["handle"]:
            return None
        if fila["Option1 Value"] == "":                     # fila solo de imagen
            return None
        sku = fila["Variant SKU"].strip()
        if producto["estado"] != "active" or sku == "":     # borrador o sin SKU
            return None

        valores = (fila["Option1 Value"], fila["Option2 Value"], fila["Option3 Value"])
        opciones = {}
        for nombre, valor in zip(producto["opciones"], valores):
            if valor != "":
                opciones[nombre] = valor

        datos = producto["datos"]
        conector = opciones.get("Conector")
        if conector is None and len(datos["conector"]) > 0:
            conector = datos["conector"][0]

        precio = int(float(fila["Variant Price"])) if fila["Variant Price"] != "" else 0
        stock = int(fila["Variant Inventory Qty"]) if fila["Variant Inventory Qty"] != "" else 0
        nivel = int(datos["nivel"]) if "nivel" in datos else 0

        return Variante(handle=producto["handle"], producto=producto["titulo"],
                        coleccion=datos.get("coleccion", ""), tipo=datos.get("tipo", ""),
                        nivel_proteccion=nivel, estilo=datos.get("estilo", ""),
                        usos=datos["uso"], compatibilidad=datos.get("compat", ""),
                        modelo=opciones.get("Modelo"), color=opciones.get("Color"),
                        conector=conector, precio=precio, stock=stock, sku=sku,
                        etiquetas=producto["etiquetas"])

    def _agregar(self, variante):
        self._variantes.append(variante)
        self._por_sku[variante.sku] = variante
        modelo = variante.modelo
        if modelo is not None and modelo not in self._modelos:
            self._modelos.append(modelo)
            if modelo.startswith("iPhone"):     # los iPhone del catálogo tienen MagSafe
                self._modelos_magsafe.append(modelo)

    # --- IDs de variante de Shopify (para el enlace /cart/) ----------------
    def cargar_ids_shopify(self, ruta_ids):
        """Lee sku,id_variante y asigna el ID a cada variante. Devuelve cuántos asignó."""
        if not os.path.isfile(ruta_ids):
            return 0
        asignados = 0
        with open(ruta_ids, "r", encoding="utf-8-sig", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                variante = self._por_sku.get((fila.get("sku") or "").strip())
                id_variante = (fila.get("id_variante") or "").strip()
                if variante is not None and id_variante.isdigit():
                    variante.asignar_id_shopify(id_variante)
                    asignados += 1
        return asignados

    # --- Consultas ------------------------------------------------------
    @property
    def filas_leidas(self):
        return self._filas_leidas

    @property
    def filas_descartadas(self):
        return self._filas_descartadas

    @property
    def modelos(self):
        return tuple(self._modelos)

    @property
    def modelos_magsafe(self):
        return tuple(self._modelos_magsafe)

    def variantes(self):
        """Copia de la lista: quien la reciba no puede alterar el catálogo."""
        return tuple(self._variantes)

    def tiene_modelo(self, modelo):
        return modelo in self._modelos

    def tiene_magsafe(self, modelo):
        return modelo in self._modelos_magsafe

    def conector_de(self, modelo):
        return "lightning" if modelo in self.MODELOS_LIGHTNING else "usb-c"

    def buscar_por_sku(self, sku):
        return self._por_sku.get(sku)

    def compatibles_con(self, modelo):
        """Variantes que sirven para el modelo (por modelo, MagSafe y conector del cable)."""
        tiene_magsafe = self.tiene_magsafe(modelo)
        conector = self.conector_de(modelo)
        return [v for v in self._variantes if v.es_compatible_con(modelo, tiene_magsafe, conector)]

    def contar_por(self, atributo):
        """Cantidad de variantes por valor de un atributo, p. ej. 'coleccion' o 'tipo'."""
        conteo = {}
        for variante in self._variantes:
            valor = getattr(variante, atributo)
            conteo[valor] = conteo.get(valor, 0) + 1
        return conteo

    # --- Simulación de inventario (para casos de prueba) -------------------
    def simular_stock(self, ajustes):
        """Cambia el stock de algunos SKU; restaurar_stock() lo deja como estaba."""
        for sku, stock in ajustes.items():
            variante = self._por_sku.get(sku)
            if variante is None:
                raise KeyError("SKU inexistente en el catálogo: " + sku)
            if sku not in self._stock_original:
                self._stock_original[sku] = variante.stock
            variante.cambiar_stock(stock)

    def restaurar_stock(self):
        for sku, stock in self._stock_original.items():
            self._por_sku[sku].cambiar_stock(stock)
        self._stock_original = {}

    def __len__(self):
        return len(self._variantes)

    def __iter__(self):
        return iter(self._variantes)


# ----------------------------------------------------------------------
# Programa principal (etapa 1): cargar el catálogo y mostrar un resumen
# ----------------------------------------------------------------------
if __name__ == "__main__":
    try:
        catalogo = Catalogo(RUTA_CSV)
    except FileNotFoundError as error:
        print(error)
        print("Deja shielded_productos_shopify.csv en la misma carpeta que este script.")
        sys.exit(1)

    print("Catálogo:", len(catalogo), "variantes cargadas,",
          catalogo.filas_descartadas, "filas descartadas de", catalogo.filas_leidas)
    ids = catalogo.cargar_ids_shopify(RUTA_IDS_VARIANTES)
    print("IDs de variante de Shopify:", ids if ids > 0 else "no disponibles")
    print("Modelos:", len(catalogo.modelos), "| con MagSafe:", len(catalogo.modelos_magsafe))

    print("\nVariantes por colección:")
    for coleccion, cantidad in catalogo.contar_por("coleccion").items():
        print("  ", coleccion, cantidad)

    print("\nVariantes por tipo:")
    for tipo, cantidad in catalogo.contar_por("tipo").items():
        print("  ", tipo, cantidad)

    modelo_muestra = "iPhone 18 Pro"
    print("\nMuestra - variantes compatibles con", modelo_muestra + ":")
    for variante in catalogo.compatibles_con(modelo_muestra):
        print("  ", variante.descripcion(), "| nivel", variante.nivel_proteccion,
              "| $" + str(variante.precio), "| stock", variante.stock, "|", variante.sku)
