# -*- coding: utf-8 -*-
# Carrito Evento Especial "Protegido desde un inicio" - Shielded
# Versión ORIENTADA A OBJETOS.
#
# Cómo se aplican los cuatro pilares de la POO en este archivo
# (cada parte del código lleva un comentario "OO · <pilar>" que lo explica):
#
#   - ABSTRACCIÓN: cada concepto del dominio es una clase que muestra solo lo
#     esencial (Variante, Catalogo, Cliente, Carrito, Regla...). Quien usa un
#     Carrito pide total() sin saber cómo se guardan las líneas. Regla es una
#     clase abstracta (abc.ABC) que define QUÉ hace una regla (aplicar) sin
#     decir CÓMO; no se puede instanciar.
#   - ENCAPSULAMIENTO: los atributos son no públicos (prefijo _). Se leen con
#     propiedades de solo lectura y solo cambian mediante métodos que validan
#     (Carrito.agregar, Variante.cambiar_stock, ContextoCarrito.fijar_*). Las
#     colecciones se entregan como tuplas o copias para que nadie las altere.
#   - HERENCIA: las 8 reglas heredan de Regla; reutilizan su criterio común
#     _mejor_por_estilo_y_precio y sobrescriben numero, nombre y aplicar().
#     ClienteInvalidoError hereda de ValueError.
#   - POLIMORFISMO: MotorReglas recorre la lista de reglas y llama
#     regla.aplicar(carrito, contexto) sin saber qué regla concreta es cada una;
#     cada subclase responde a su manera. También se usa con métodos especiales
#     (__len__, __repr__) y al inyectar funciones de entrada/salida.
#
# Etapa 1: Variante y Catalogo (base de datos de las reglas).
# Etapa 2: Cliente, Carrito, Regla abstracta y reglas 1 a 4.
# Etapa 3: reglas 5 a 8 y MotorReglas, que las aplica en orden por polimorfismo.
# Etapa 4: SesionInteractiva, que revalida las reglas después de cada cambio.
# Etapa 5: SuitePruebas con los mismos 17 casos de la versión imperativa.
# Etapa 6: ResumenFinal con el enlace /cart/ (IdsVariantes y EnlaceCarrito).
#
# Uso:
#   python carrito_oo.py            -> arma tu carrito (modo cliente con menú interactivo)
#   python carrito_oo.py --pruebas  -> los 17 casos de prueba de la versión imperativa

import csv
import os
import sys
from abc import ABC, abstractmethod
from contextlib import contextmanager

CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RUTA_CSV = os.path.join(CARPETA_SCRIPT, "shielded_productos_shopify.csv")
RUTA_IDS_VARIANTES = os.path.join(CARPETA_SCRIPT, "shielded_variantes_ids.csv")


# ======================================================================
# Variante y Catalogo
# ======================================================================
# OO · Abstracción: una Variante representa un SKU vendible con sus datos y
# las preguntas que sabe responder (¿tiene stock?, ¿es compatible?).
class Variante:
    """Una variante vendible del catálogo (un SKU)."""

    TIPOS_ACCESORIO = ("protector-cámara", "cable", "cargador", "grip", "correa")

    # OO · Encapsulamiento: el constructor guarda todo en atributos no públicos
    # (_handle, _precio, _stock...). Usos y etiquetas se guardan como tuplas para
    # que no puedan modificarse desde fuera.
    def __init__(self, handle, producto, coleccion, tipo, nivel_proteccion, estilo, usos,
                 compatibilidad, modelo, color, conector, precio, stock, sku, etiquetas):
        self._handle = handle
        self._producto = producto
        self._coleccion = coleccion
        self._tipo = tipo
        self._nivel_proteccion = nivel_proteccion
        self._estilo = estilo
        self._usos = tuple(usos)
        self._compatibilidad = compatibilidad
        self._modelo = modelo
        self._color = color
        self._conector = conector
        self._precio = precio
        self._stock = stock
        self._sku = sku
        self._etiquetas = tuple(etiquetas)

    # OO · Encapsulamiento: propiedades de solo lectura. 'variante.precio' se puede
    # leer, pero 'variante.precio = 0' lanza AttributeError.
    handle = property(lambda self: self._handle)
    producto = property(lambda self: self._producto)
    coleccion = property(lambda self: self._coleccion)
    tipo = property(lambda self: self._tipo)
    nivel_proteccion = property(lambda self: self._nivel_proteccion)
    estilo = property(lambda self: self._estilo)
    usos = property(lambda self: self._usos)
    compatibilidad = property(lambda self: self._compatibilidad)
    modelo = property(lambda self: self._modelo)
    color = property(lambda self: self._color)
    conector = property(lambda self: self._conector)
    precio = property(lambda self: self._precio)
    stock = property(lambda self: self._stock)
    sku = property(lambda self: self._sku)
    etiquetas = property(lambda self: self._etiquetas)

    def tiene_stock(self):
        return self._stock > 0

    def es_funda(self):
        return self._tipo == "funda"

    def es_cable(self):
        return self._tipo == "cable"

    def es_accesorio(self):
        return self._tipo in self.TIPOS_ACCESORIO

    def extremo_celular(self):
        """Conector del lado del celular en un cable: 'USB-C a Lightning' -> 'lightning'."""
        if not self.es_cable() or self._conector is None:
            return None
        return self._conector.split(" a ")[-1].strip().lower()

    # OO · Abstracción: la regla de compatibilidad (modelo, MagSafe, conector del
    # cable) vive dentro de la Variante; quien pregunta no necesita conocerla.
    def es_compatible_con(self, modelo, tiene_magsafe, conector_celular):
        if self.es_cable():
            return self.extremo_celular() == conector_celular
        if self._modelo is not None:
            return self._modelo == modelo
        if self._compatibilidad == "magsafe":
            return tiene_magsafe
        return True                                     # accesorio universal

    # OO · Encapsulamiento: único punto por donde cambia el estado de una variante,
    # y valida el dato antes de aceptarlo.
    def cambiar_stock(self, nuevo_stock):
        if nuevo_stock < 0:
            raise ValueError("El stock no puede ser negativo: " + str(nuevo_stock))
        self._stock = nuevo_stock

    def descripcion(self):
        if self.es_cable() and self._conector is not None:
            return self._producto + " · " + self._conector
        if self._color is not None:
            return self._producto + " · " + self._color
        return self._producto

    # OO · Polimorfismo: __repr__ sobrescribe el método de object; print() y la
    # consola muestran cada clase a su manera sin saber cuál es.
    def __repr__(self):
        return "Variante(" + self._sku + ", $" + str(self._precio) + ", stock " + str(self._stock) + ")"


# OO · Abstracción: el Catalogo oculta cómo se lee el CSV de Shopify y ofrece
# consultas de alto nivel (compatibles_con, buscar_por_sku, modelos).
class Catalogo:
    """Variantes de la tienda, cargadas desde el CSV de exportación de Shopify."""

    MODELOS_LIGHTNING = ("iPhone 13",)                  # el resto usa USB-C
    _CLAVES_MULTIPLES = ("uso", "conector")             # etiquetas que se repiten

    def __init__(self, ruta_csv):
        self._variantes = []
        self._por_sku = {}
        self._modelos = []
        self._modelos_magsafe = []
        self._filas_leidas = 0
        self._cargar(ruta_csv)

    # OO · Encapsulamiento: los métodos de carga son no públicos (_cargar,
    # _leer_producto, _crear_variante, _agregar): son detalles internos que pueden
    # cambiar sin afectar a quien usa el catálogo.
    def _cargar(self, ruta_csv):
        if not os.path.isfile(ruta_csv):
            raise FileNotFoundError("No se encontró el catálogo: " + ruta_csv)
        with open(ruta_csv, "r", encoding="utf-8-sig", newline="") as archivo:
            producto = None
            for fila in csv.DictReader(archivo):
                self._filas_leidas += 1
                # Los datos del producto solo vienen en la primera fila de cada Handle
                if fila["Title"] != "":
                    producto = self._leer_producto(fila)
                variante = self._crear_variante(fila, producto)
                if variante is not None:
                    self._agregar(variante)

    @classmethod
    def _leer_producto(cls, fila):
        etiquetas = []
        datos = {clave: [] for clave in cls._CLAVES_MULTIPLES}
        for etiqueta in fila["Tags"].split(","):
            etiqueta = etiqueta.strip()
            if etiqueta == "":
                continue
            etiquetas.append(etiqueta)
            if ":" in etiqueta:
                clave, valor = (parte.strip() for parte in etiqueta.split(":", 1))
                if clave in cls._CLAVES_MULTIPLES:
                    datos[clave].append(valor)
                else:
                    datos[clave] = valor
        return {"handle": fila["Handle"], "titulo": fila["Title"], "estado": fila["Status"],
                "opciones": (fila["Option1 Name"], fila["Option2 Name"], fila["Option3 Name"]),
                "etiquetas": etiquetas, "datos": datos}

    @staticmethod
    def _crear_variante(fila, producto):
        """La Variante de la fila, o None si es de imagen, borrador o sin SKU."""
        sku = fila["Variant SKU"].strip()
        if (producto is None or fila["Handle"] != producto["handle"] or fila["Option1 Value"] == ""
                or producto["estado"] != "active" or sku == ""):
            return None
        valores = (fila["Option1 Value"], fila["Option2 Value"], fila["Option3 Value"])
        opciones = {nombre: valor for nombre, valor in zip(producto["opciones"], valores) if valor != ""}
        datos = producto["datos"]
        conector = opciones.get("Conector")
        if conector is None and len(datos["conector"]) > 0:
            conector = datos["conector"][0]
        return Variante(
            handle=producto["handle"], producto=producto["titulo"],
            coleccion=datos.get("coleccion", ""), tipo=datos.get("tipo", ""),
            nivel_proteccion=int(datos["nivel"]) if "nivel" in datos else 0,
            estilo=datos.get("estilo", ""), usos=datos["uso"], compatibilidad=datos.get("compat", ""),
            modelo=opciones.get("Modelo"), color=opciones.get("Color"), conector=conector,
            precio=int(float(fila["Variant Price"])) if fila["Variant Price"] != "" else 0,
            stock=int(fila["Variant Inventory Qty"]) if fila["Variant Inventory Qty"] != "" else 0,
            sku=sku, etiquetas=producto["etiquetas"])

    def _agregar(self, variante):
        self._variantes.append(variante)
        self._por_sku[variante.sku] = variante
        if variante.modelo is not None and variante.modelo not in self._modelos:
            self._modelos.append(variante.modelo)
            if variante.modelo.startswith("iPhone"):    # los iPhone tienen MagSafe
                self._modelos_magsafe.append(variante.modelo)

    # OO · Encapsulamiento: las listas internas se entregan como tuplas (copias
    # inmutables), así el exterior no puede agregar ni quitar modelos.
    filas_leidas = property(lambda self: self._filas_leidas)
    modelos = property(lambda self: tuple(self._modelos))
    modelos_magsafe = property(lambda self: tuple(self._modelos_magsafe))

    def tiene_magsafe(self, modelo):
        return modelo in self._modelos_magsafe

    def conector_de(self, modelo):
        return "lightning" if modelo in self.MODELOS_LIGHTNING else "usb-c"

    def buscar_por_sku(self, sku):
        return self._por_sku.get(sku)

    def compatibles_con(self, modelo):
        tiene_magsafe = self.tiene_magsafe(modelo)
        conector = self.conector_de(modelo)
        return [v for v in self._variantes if v.es_compatible_con(modelo, tiene_magsafe, conector)]

    # OO · Encapsulamiento: la simulación de stock cambia el estado y lo restaura
    # sola al salir del 'with', incluso si hay un error. Quien la usa no maneja
    # los valores originales.
    @contextmanager
    def stock_simulado(self, ajustes):
        """Cambia el stock de algunos SKU solo dentro del bloque 'with' y luego lo restaura."""
        originales = {}
        try:
            for sku, stock in ajustes.items():
                variante = self._por_sku[sku]
                originales[sku] = variante.stock
                variante.cambiar_stock(stock)
            yield self
        finally:
            for sku, stock in originales.items():
                self._por_sku[sku].cambiar_stock(stock)

    def avisos_simulacion(self, ajustes):
        """Decisiones "Simulación: stock de <SKU> = <n>" en el orden del catálogo,
        igual que la versión imperativa."""
        return [("Simulación: stock de " + v.sku + " = " + str(v.stock)) for v in self._variantes if v.sku in ajustes]

    # OO · Polimorfismo: len(catalogo) funciona como con una lista porque la clase
    # implementa el protocolo __len__.
    def __len__(self):
        return len(self._variantes)


# ======================================================================
# Cliente
# ======================================================================
# OO · Herencia: es un ValueError especializado; se puede capturar como
# ClienteInvalidoError o como ValueError, y además lleva la lista de errores.
class ClienteInvalidoError(ValueError):
    """Se lanza con TODOS los problemas de la entrada, no solo el primero."""

    def __init__(self, errores):
        super().__init__("; ".join(errores))
        self._errores = tuple(errores)

    errores = property(lambda self: self._errores)


# OO · Abstracción: el Cliente representa los datos de entrada del evento.
# OO · Encapsulamiento: valida todo en el constructor; si algo falla lanza
# ClienteInvalidoError y el objeto nunca existe en un estado inválido. Una vez
# creado es de solo lectura.
class Cliente:
    """Datos de entrada del evento: el celular nuevo, el presupuesto y la preferencia de uso."""

    USOS_VALIDOS = ("diario", "estudiante", "terreno", "deporte")
    ESTILOS_VALIDOS = ("minimal", "rugged", "tech", "naturaleza", "gamer")
    PRESUPUESTO_MINIMO = 10000

    def __init__(self, modelo, presupuesto, uso, estilo="", modelos_validos=()):
        modelo = str(modelo).strip()
        uso = str(uso).strip().lower()
        estilo = "" if estilo is None else str(estilo).strip().lower()

        errores = []
        if modelo not in modelos_validos:
            errores.append("El modelo '" + modelo + "' no está en el catálogo.")
        if isinstance(presupuesto, bool) or not isinstance(presupuesto, int) \
                or presupuesto <= self.PRESUPUESTO_MINIMO:
            errores.append("El presupuesto debe ser mayor que $" + str(self.PRESUPUESTO_MINIMO) + ".")
        if uso not in self.USOS_VALIDOS:
            errores.append("Uso '" + uso + "' no válido (diario, estudiante, terreno o deporte).")
        if estilo != "" and estilo not in self.ESTILOS_VALIDOS:
            errores.append("Estilo '" + estilo + "' no válido.")
        if len(errores) > 0:
            raise ClienteInvalidoError(errores)

        self._modelo = modelo
        self._presupuesto = presupuesto
        self._uso = uso
        self._estilo = estilo

    modelo = property(lambda self: self._modelo)
    presupuesto = property(lambda self: self._presupuesto)
    uso = property(lambda self: self._uso)
    estilo = property(lambda self: self._estilo)

    def tiene_estilo(self):
        return self._estilo != ""

    # OO · Abstracción: las reglas preguntan 'cliente.prefiere(v)' en vez de
    # comparar estilos por su cuenta.
    def prefiere(self, variante):
        """True si la variante es del estilo que el cliente indicó."""
        return self.tiene_estilo() and variante.estilo == self._estilo

    def __repr__(self):
        return ("Cliente(" + self._modelo + ", $" + str(self._presupuesto) + ", " + self._uso
                + ", " + (self._estilo or "sin estilo") + ")")


# ======================================================================
# Carrito
# ======================================================================
# OO · Encapsulamiento: una línea valida su rol y su cantidad al crearse y
# solo permite cambiar la variante mediante cambiar_variante().
class LineaCarrito:
    """Una línea del carrito: qué variante, cuántas unidades y con qué rol."""

    ROLES = ("funda", "mica", "accesorio")

    def __init__(self, variante, rol, cantidad=1, prioridad=0):
        if rol not in self.ROLES:
            raise ValueError("Rol de línea no válido: " + str(rol))
        if cantidad < 1:
            raise ValueError("La cantidad debe ser al menos 1")
        self._variante = variante
        self._rol = rol
        self._cantidad = cantidad
        self._prioridad = prioridad                     # orden de los accesorios (regla 5)

    variante = property(lambda self: self._variante)
    rol = property(lambda self: self._rol)
    cantidad = property(lambda self: self._cantidad)
    prioridad = property(lambda self: self._prioridad)

    def subtotal(self):
        return self._variante.precio * self._cantidad

    def cambiar_variante(self, variante):
        self._variante = variante


# OO · Abstracción: el Carrito se usa por lo que hace (agregar, quitar, total)
# y no por cómo guarda las líneas.
# OO · Encapsulamiento: '_lineas' es privada; agregar() impide SKU repetidos y
# una segunda funda o mica, y los montos se calculan en cada consulta, así
# que nunca quedan desactualizados.
class Carrito:
    """Líneas de productos y sus montos. El descuento se fija con aplicar_descuento (regla 6)."""

    def __init__(self):
        self._lineas = []
        self._porcentaje_descuento = 0

    # OO · Encapsulamiento: devuelve una tupla; modificarla no altera el carrito.
    def lineas(self):
        return tuple(self._lineas)                      # copia: el exterior no altera la lista

    def agregar(self, variante, rol, cantidad=1, prioridad=0, al_inicio=False):
        if any(linea.variante.sku == variante.sku for linea in self._lineas):
            raise ValueError(variante.producto + " ya está en el carrito")
        if rol in ("funda", "mica") and self.linea_de(rol) is not None:
            raise ValueError("el carrito solo puede llevar una " + rol)
        linea = LineaCarrito(variante, rol, cantidad, prioridad)
        if al_inicio:
            self._lineas.insert(0, linea)
        else:
            self._lineas.append(linea)
        return linea

    # OO · Encapsulamiento: copia() y adoptar() acceden a '_lineas' de otro Carrito.
    # Es válido porque pertenece a la misma clase, y permite probar un cambio
    # en una copia sin exponer la lista interna.
    def copia(self):
        """Carrito independiente con las mismas líneas: los cambios se prueban en él."""
        otro = Carrito()
        otro._lineas = [LineaCarrito(l.variante, l.rol, l.cantidad, l.prioridad) for l in self._lineas]
        otro._porcentaje_descuento = self._porcentaje_descuento
        return otro

    def adoptar(self, otro):
        """Toma el contenido de otro carrito (aplica un cambio ya validado)."""
        self._lineas = [LineaCarrito(l.variante, l.rol, l.cantidad, l.prioridad) for l in otro._lineas]
        self._porcentaje_descuento = otro._porcentaje_descuento

    def quitar(self, linea):
        self._lineas.remove(linea)

    def linea_de(self, rol):
        """Primera línea con ese rol, o None."""
        for linea in self._lineas:
            if linea.rol == rol:
                return linea
        return None

    def tiene(self, rol):
        return self.linea_de(rol) is not None

    def cantidad_accesorios(self):
        return sum(1 for linea in self._lineas if linea.rol == "accesorio")

    def skus(self):
        return [linea.variante.sku for linea in self._lineas]

    # OO · Encapsulamiento: el descuento solo se fija por este método, que valida
    # el rango; subtotal(), descuento() y total() lo usan para calcular.
    def aplicar_descuento(self, porcentaje):
        if not 0 <= porcentaje <= 100:
            raise ValueError("Porcentaje de descuento fuera de rango: " + str(porcentaje))
        self._porcentaje_descuento = porcentaje

    porcentaje_descuento = property(lambda self: self._porcentaje_descuento)

    def subtotal(self):
        return sum(linea.subtotal() for linea in self._lineas)

    def descuento(self):
        return self.subtotal() * self._porcentaje_descuento // 100

    def total(self):
        return self.subtotal() - self.descuento()

    def esta_vacio(self):
        return len(self._lineas) == 0

    def __len__(self):
        return len(self._lineas)


# ======================================================================
# Contexto: lo que las reglas comparten mientras se arma el carrito
# ======================================================================
# OO · Abstracción: un reemplazo es un objeto con nombre propio (regla,
# original, reemplazo, motivo) en vez de un diccionario suelto.
class Reemplazo:
    def __init__(self, regla, original, reemplazo, motivo):
        self._regla = regla
        self._original = original
        self._reemplazo = reemplazo
        self._motivo = motivo

    regla = property(lambda self: self._regla)
    original = property(lambda self: self._original)
    reemplazo = property(lambda self: self._reemplazo)
    motivo = property(lambda self: self._motivo)


# OO · Encapsulamiento: lo que las reglas comparten (nivel requerido, funda
# elegida, resultados de presupuesto y envío) solo se escribe con métodos
# fijar_*() y se lee con propiedades; las decisiones se entregan como tuplas.
class ContextoCarrito:
    """Cliente, catálogo, resultados intermedios de las reglas y registro de decisiones."""

    def __init__(self, cliente, catalogo):
        self._cliente = cliente
        self._catalogo = catalogo
        self._compatibles = tuple(catalogo.compatibles_con(cliente.modelo))
        self._nivel_requerido = None
        self._funda_elegida = None
        self._elegida_coincide = False
        self._presupuesto_alcanza = None
        self._envio_gratis = None
        self._falta_envio = None
        self._sugerencia = None
        self._total_con_sugerencia = 0
        self._decisiones = []
        self._reemplazos = []

    cliente = property(lambda self: self._cliente)
    catalogo = property(lambda self: self._catalogo)
    compatibles = property(lambda self: self._compatibles)

    def fundas_compatibles(self):
        return tuple(v for v in self._compatibles if v.es_funda())

    # Resultado de la regla 1
    # OO · Encapsulamiento: esta propiedad además protege el orden de las reglas:
    # leer el nivel antes de que la regla 1 lo fije lanza un error claro.
    @property
    def nivel_requerido(self):
        if self._nivel_requerido is None:
            raise RuntimeError("El nivel requerido aún no se calcula (regla 1)")
        return self._nivel_requerido

    def fijar_nivel_requerido(self, nivel):
        self._nivel_requerido = nivel

    # Resultado de la regla 2
    funda_elegida = property(lambda self: self._funda_elegida)
    elegida_coincide = property(lambda self: self._elegida_coincide)

    def fijar_funda_elegida(self, funda, coincide_estilo):
        self._funda_elegida = funda
        self._elegida_coincide = coincide_estilo

    # Resultado de la regla 7
    presupuesto_alcanza = property(lambda self: self._presupuesto_alcanza)

    def fijar_presupuesto_alcanza(self, alcanza):
        self._presupuesto_alcanza = alcanza

    # Resultado de la regla 8
    envio_gratis = property(lambda self: self._envio_gratis)
    falta_envio = property(lambda self: self._falta_envio)
    sugerencia = property(lambda self: self._sugerencia)
    total_con_sugerencia = property(lambda self: self._total_con_sugerencia)

    def fijar_envio(self, envio_gratis, falta_envio, sugerencia=None, total_con_sugerencia=0):
        self._envio_gratis = envio_gratis
        self._falta_envio = falta_envio
        self._sugerencia = sugerencia
        self._total_con_sugerencia = total_con_sugerencia

    # Registro
    def registrar(self, decision):
        self._decisiones.append(decision)

    def registrar_reemplazo(self, regla, original, reemplazo, motivo):
        self._reemplazos.append(Reemplazo(regla, original, reemplazo, motivo))

    def decisiones(self):
        return tuple(self._decisiones)

    def reemplazos(self):
        return tuple(self._reemplazos)


# ======================================================================
# Reglas: clase abstracta y subclases (polimorfismo con aplicar)
# ======================================================================
# OO · Abstracción: Regla es una clase abstracta. Define la interfaz común
# (aplicar) que toda regla debe cumplir, pero no se puede instanciar.
# OO · Herencia: las 8 reglas heredan de ella sus atributos numero/nombre, el
# criterio _mejor_por_estilo_y_precio y __repr__.
class Regla(ABC):
    """Una regla del carrito. Cada subclase define su propio aplicar()."""

    numero = 0
    nombre = ""

    # OO · Abstracción: @abstractmethod obliga a cada subclase a implementar
    # aplicar(); una subclase que no lo haga tampoco se puede instanciar.
    @abstractmethod
    def aplicar(self, carrito, contexto):
        """Modifica el carrito y/o el contexto según la regla."""

    @staticmethod
    # OO · Herencia: comportamiento común definido una sola vez en la clase base;
    # lo heredan y reutilizan las reglas 2 y 3 (en la versión imperativa estaba
    # escrito dos veces).
    def _mejor_por_estilo_y_precio(candidatas, cliente):
        """Criterio común de las reglas 2 y 3: primero el estilo preferido y, si hay
        empate, el menor precio; ante un empate total gana la primera del catálogo.
        Devuelve (mejor, coincide_estilo)."""
        mejor = None
        mejor_coincide = False
        for variante in candidatas:
            coincide = cliente.prefiere(variante)
            if (mejor is None
                    or (coincide and not mejor_coincide)
                    or (coincide == mejor_coincide and variante.precio < mejor.precio)):
                mejor = variante
                mejor_coincide = coincide
        return mejor, mejor_coincide

    def __repr__(self):
        return "Regla " + str(self.numero) + ": " + self.nombre


# OO · Herencia: subclase de Regla que sobrescribe numero, nombre y aplicar().
# OO · Polimorfismo: su aplicar() fija el nivel requerido en el contexto.
class ReglaNivelPorUso(Regla):
    numero = 1
    nombre = "nivel de protección según el uso"
    NIVEL_POR_USO = {"terreno": 3, "deporte": 3, "estudiante": 2, "diario": 1}

    def aplicar(self, carrito, contexto):
        uso = contexto.cliente.uso
        nivel = self.NIVEL_POR_USO[uso]
        contexto.fijar_nivel_requerido(nivel)
        contexto.registrar("Regla 1: uso '" + uso + "' -> nivel " + str(nivel))


# OO · Herencia: reutiliza _mejor_por_estilo_y_precio de la clase base.
# OO · Polimorfismo: su aplicar() elige la funda ideal del nivel requerido.
class ReglaEleccionFunda(Regla):
    """Elige la funda ideal del nivel requerido aunque esté agotada:
    la regla 3 se encarga de que lo que entre al carrito tenga stock."""
    numero = 2
    nombre = "elección de la funda"

    def aplicar(self, carrito, contexto):
        cliente = contexto.cliente
        nivel = contexto.nivel_requerido
        candidatas = [v for v in contexto.fundas_compatibles() if v.nivel_proteccion == nivel]
        funda, coincide = self._mejor_por_estilo_y_precio(candidatas, cliente)
        contexto.fijar_funda_elegida(funda, coincide)

        if funda is None:
            contexto.registrar("Regla 2: no hay fundas nivel " + str(nivel) + " para " + cliente.modelo)
            return
        texto = "Regla 2: " + funda.producto + " ("
        if funda.color is not None:
            texto += funda.color + ", "
        texto += "$" + str(funda.precio) + ")"
        if coincide:
            texto += ", la más barata del estilo " + cliente.estilo
        elif cliente.tiene_estilo():
            texto += ", no hay estilo " + cliente.estilo + " en el nivel; se toma la más barata"
        else:
            texto += ", la más barata del nivel"
        contexto.registrar(texto)


# OO · Polimorfismo: su aplicar() resuelve la falta de stock.
# OO · Abstracción: la cadena de sustitución se divide en métodos no públicos
# con nombre propio (_otro_color, _otra_funda); aplicar() se lee como el
# enunciado de la regla.
class ReglaSustitucionStock(Regla):
    """Si la funda elegida está agotada: otro color del mismo producto, luego otra
    funda del mismo nivel y, como último recurso, una de nivel superior."""
    numero = 3
    nombre = "sustitución por stock"
    NIVEL_MAXIMO = 3

    def aplicar(self, carrito, contexto):
        elegida = contexto.funda_elegida
        if elegida is not None and elegida.tiene_stock():
            contexto.registrar("Regla 3: la funda elegida tiene stock (" + str(elegida.stock) + "), sin reemplazo")
            carrito.agregar(elegida, "funda")
            return

        final = self._otro_color(elegida, contexto)
        if final is None:
            final = self._otra_funda(elegida, contexto)
        if final is not None:
            carrito.agregar(final, "funda")

    def _otro_color(self, elegida, contexto):
        """Paso 3.1: el color con más stock del mismo producto."""
        if elegida is None:
            return None
        mejor = None
        for v in contexto.fundas_compatibles():
            if v.handle == elegida.handle and v.sku != elegida.sku and v.tiene_stock():
                if mejor is None or v.stock > mejor.stock:
                    mejor = v
        if mejor is not None:
            contexto.registrar_reemplazo(self.numero, elegida, mejor,
                                         "color " + str(elegida.color) + " agotado; se usa "
                                         + str(mejor.color) + " (quedan " + str(mejor.stock) + ")")
        return mejor

    def _otra_funda(self, elegida, contexto):
        """Pasos 3.2 y 3.3: otra funda del mismo nivel y luego de niveles superiores."""
        cliente = contexto.cliente
        nivel_requerido = contexto.nivel_requerido
        final, coincide = None, False
        nivel = nivel_requerido
        while final is None and nivel <= self.NIVEL_MAXIMO:
            candidatas = [v for v in contexto.fundas_compatibles()
                          if v.nivel_proteccion == nivel and v.tiene_stock()
                          and (elegida is None or v.handle != elegida.handle)]
            final, coincide = self._mejor_por_estilo_y_precio(candidatas, cliente)
            nivel += 1

        if final is None:
            contexto.registrar("Regla 3: no hay ninguna funda con stock de nivel "
                               + str(nivel_requerido) + " o superior para " + cliente.modelo)
            return None

        if elegida is None:
            motivo = "no hay fundas nivel " + str(nivel_requerido) + " para el modelo"
        elif final.nivel_proteccion == nivel_requerido:
            motivo = (elegida.producto + " agotada en todos sus colores; se cambia por otra funda nivel "
                      + str(nivel_requerido))
        else:
            motivo = ("no quedan fundas nivel " + str(nivel_requerido) + " con stock; se sube a nivel "
                      + str(final.nivel_proteccion))
        if coincide:
            motivo += " (mismo estilo " + cliente.estilo + ")"
        contexto.registrar_reemplazo(self.numero, elegida, final, motivo)
        return final


# OO · Polimorfismo: su aplicar() agrega la mica 9H o la de respaldo.
# OO · Encapsulamiento: los handles de las micas son constantes de la propia
# regla; ninguna otra parte del programa necesita conocerlos.
class ReglaMica(Regla):
    """Siempre se agrega la Mica Vidrio Templado 9H; si está agotada, la Mica Privacidad."""
    numero = 4
    nombre = "mica obligatoria"
    HANDLE_PRINCIPAL = "mica-vidrio-templado-9h"
    HANDLE_RESPALDO = "mica-privacidad"

    def aplicar(self, carrito, contexto):
        modelo = contexto.cliente.modelo
        principal = self._buscar(contexto, self.HANDLE_PRINCIPAL)
        respaldo = self._buscar(contexto, self.HANDLE_RESPALDO)

        if principal is not None and principal.tiene_stock():
            carrito.agregar(principal, "mica")
            contexto.registrar("Regla 4: " + principal.producto + " con stock (" + str(principal.stock) + ")")
        elif respaldo is not None and respaldo.tiene_stock():
            carrito.agregar(respaldo, "mica")
            if principal is None:
                motivo = "la Mica Vidrio Templado 9H no existe para " + modelo
            else:
                motivo = "Mica Vidrio Templado 9H agotada; se ofrece la Mica Privacidad"
            contexto.registrar_reemplazo(self.numero, principal, respaldo, motivo)
        else:
            contexto.registrar("Regla 4: no hay mica con stock para " + modelo)

    @staticmethod
    def _buscar(contexto, handle):
        encontrada = None
        for variante in contexto.compatibles:
            if variante.handle == handle:
                encontrada = variante
        return encontrada


# OO · Polimorfismo: su aplicar() agrega accesorios por prioridad.
# OO · Abstracción: prioridades() es pública porque la sesión interactiva
# también la necesita; así el orden de prioridad se define en un solo lugar.
class ReglaAccesorios(Regla):
    """Agrega protector de cámara, cable y cargador, en ese orden, mientras quepan.
    Para saber si cabe se usa el total que quedaría CON el descuento por pack,
    porque el presupuesto se compara con el total descontado."""
    numero = 5
    nombre = "accesorios por prioridad"
    HANDLE_PROTECTOR = "protector-camara"
    HANDLE_CABLE = "cable-carga-1m"
    HANDLE_CARGADOR_MAGSAFE = "cargador-magnetico-inalambrico"
    HANDLE_CARGADOR_USBC = "cargador-25w-usb-c"

    def prioridades(self, contexto):
        """Handles en orden de prioridad; el cargador depende de si el modelo tiene MagSafe."""
        if contexto.catalogo.tiene_magsafe(contexto.cliente.modelo):
            cargador = self.HANDLE_CARGADOR_MAGSAFE
        else:
            cargador = self.HANDLE_CARGADOR_USBC
        return (self.HANDLE_PROTECTOR, self.HANDLE_CABLE, cargador)

    def aplicar(self, carrito, contexto):
        modelo = contexto.cliente.modelo
        presupuesto = contexto.cliente.presupuesto
        for prioridad, handle in enumerate(self.prioridades(contexto), start=1):
            # 'compatibles' ya está filtrado por modelo, MagSafe y conector del cable
            accesorio = next((v for v in contexto.compatibles if v.handle == handle), None)
            if accesorio is None:
                contexto.registrar("Regla 5: no hay " + handle + " compatible con " + modelo)
                continue

            nombre = accesorio.producto
            if accesorio.conector is not None and accesorio.es_cable():
                nombre += ", " + accesorio.conector

            if not accesorio.tiene_stock():
                contexto.registrar("Regla 5: " + nombre + " agotado, se omite")
                continue

            nuevo_total = ReglaDescuentoPack.total_si_agrega(carrito, accesorio)
            if nuevo_total <= presupuesto:
                carrito.agregar(accesorio, "accesorio", prioridad=prioridad)
                contexto.registrar("Regla 5: se agrega " + nombre + " ($" + str(accesorio.precio)
                                   + "), total con descuento $" + str(nuevo_total))
            else:
                contexto.registrar("Regla 5: " + nombre + " ($" + str(accesorio.precio)
                                   + ") se descarta: el total sería $" + str(nuevo_total)
                                   + " y supera el presupuesto")


# OO · Polimorfismo: su aplicar() fija el descuento del pack.
# OO · Abstracción: además expone el criterio del pack como métodos de clase
# (forma_pack, actualizar, total_si_agrega). Las reglas 5, 7 y 8 y la sesión
# interactiva los reutilizan en vez de repetir el cálculo del 10%.
class ReglaDescuentoPack(Regla):
    """10% de descuento si el carrito tiene funda + mica + al menos un accesorio.
    También expone el criterio del pack para que otras reglas lo reutilicen."""
    numero = 6
    nombre = "descuento por pack"
    PORCENTAJE = 10

    @staticmethod
    def forma_pack(carrito):
        return carrito.tiene("funda") and carrito.tiene("mica") and carrito.cantidad_accesorios() >= 1

    @classmethod
    def actualizar(cls, carrito):
        """Fija el descuento del carrito según si forma pack (lo usan las reglas 6 y 7)."""
        carrito.aplicar_descuento(cls.PORCENTAJE if cls.forma_pack(carrito) else 0)

    @classmethod
    def total_si_agrega(cls, carrito, accesorio):
        """Total que tendría el carrito si se le agrega ese accesorio, sin modificarlo.
        Con el accesorio, funda + mica ya formarían pack."""
        nuevo_subtotal = carrito.subtotal() + accesorio.precio
        if carrito.tiene("funda") and carrito.tiene("mica"):
            return nuevo_subtotal - nuevo_subtotal * cls.PORCENTAJE // 100
        return nuevo_subtotal

    def aplicar(self, carrito, contexto):
        self.actualizar(carrito)
        if carrito.porcentaje_descuento > 0:
            contexto.registrar("Regla 6: funda + mica + " + str(carrito.cantidad_accesorios())
                               + " accesorio(s) -> " + str(self.PORCENTAJE) + "% de descuento (-$"
                               + str(carrito.descuento()) + ")")
        else:
            contexto.registrar("Regla 6: el carrito no forma un pack, sin descuento")


# OO · Polimorfismo: su aplicar() ajusta el carrito al presupuesto.
# OO · Abstracción: los pasos 7.1 y 7.2 son métodos no públicos con nombre.
class ReglaTopePresupuesto(Regla):
    """Si el total supera el presupuesto: quita accesorios desde el de menor prioridad,
    luego cambia a la funda más barata del mismo nivel y, si aun así no alcanza,
    informa el presupuesto mínimo."""
    numero = 7
    nombre = "tope de presupuesto"

    def aplicar(self, carrito, contexto):
        presupuesto = contexto.cliente.presupuesto
        self._quitar_accesorios(carrito, contexto, presupuesto)
        if carrito.total() > presupuesto and carrito.tiene("funda"):
            self._funda_mas_barata(carrito, contexto)

        alcanza = carrito.total() <= presupuesto
        contexto.fijar_presupuesto_alcanza(alcanza)
        if alcanza:
            contexto.registrar("Regla 7: el total $" + str(carrito.total()) + " cabe en el presupuesto de $"
                               + str(presupuesto))
        else:
            contexto.registrar("Regla 7: el presupuesto no alcanza; se necesitan al menos $"
                               + str(carrito.total()) + " (faltan $" + str(carrito.total() - presupuesto) + ")")

    def _quitar_accesorios(self, carrito, contexto, presupuesto):
        """Paso 7.1: mientras se pase, quita el accesorio de menor prioridad (número mayor)."""
        while carrito.total() > presupuesto and carrito.cantidad_accesorios() > 0:
            accesorios = [linea for linea in carrito.lineas() if linea.rol == "accesorio"]
            quitada = accesorios[0]
            for linea in accesorios:
                if linea.prioridad > quitada.prioridad:
                    quitada = linea
            carrito.quitar(quitada)
            ReglaDescuentoPack.actualizar(carrito)
            contexto.registrar("Regla 7: se quita " + quitada.variante.producto
                               + " por exceder el presupuesto; total $" + str(carrito.total()))

    def _funda_mas_barata(self, carrito, contexto):
        """Paso 7.2: funda + mica solas superan el presupuesto."""
        linea_funda = carrito.linea_de("funda")
        actual = linea_funda.variante
        barata = None
        for v in contexto.fundas_compatibles():
            if v.nivel_proteccion == actual.nivel_proteccion and v.tiene_stock():
                if barata is None or v.precio < barata.precio:
                    barata = v

        if barata is not None and barata.precio < actual.precio:
            linea_funda.cambiar_variante(barata)
            ReglaDescuentoPack.actualizar(carrito)
            contexto.registrar_reemplazo(self.numero, actual, barata,
                                         "funda + mica superan el presupuesto; se cambia a la funda más barata"
                                         + " del nivel " + str(actual.nivel_proteccion)
                                         + " (total $" + str(carrito.total()) + ")")
        else:
            contexto.registrar("Regla 7: " + actual.producto + " ya es la funda más barata del nivel "
                               + str(actual.nivel_proteccion) + " con stock; no hay cambio posible")


# OO · Polimorfismo: su aplicar() calcula el envío gratis y la sugerencia.
# OO · Encapsulamiento: el umbral y el margen son constantes de la regla que
# la sesión interactiva lee desde aquí en vez de duplicarlas.
class ReglaEnvioGratis(Regla):
    """Envío gratis desde $25.000. Si faltan menos de $3.000, sugiere el accesorio más
    barato que alcance el umbral sin pasarse del presupuesto (no lo agrega)."""
    numero = 8
    nombre = "envío gratis"
    UMBRAL = 25000
    MARGEN_SUGERENCIA = 3000

    def aplicar(self, carrito, contexto):
        total = carrito.total()
        falta = self.UMBRAL - total
        if total >= self.UMBRAL:
            contexto.fijar_envio(True, falta)
            contexto.registrar("Regla 8: el total supera $" + str(self.UMBRAL) + " -> envío gratis")
            return
        if falta >= self.MARGEN_SUGERENCIA:
            contexto.fijar_envio(False, falta)
            contexto.registrar("Regla 8: faltan $" + str(falta) + " para el envío gratis (más de $"
                               + str(self.MARGEN_SUGERENCIA) + "), no se sugiere accesorio")
            return

        sugerencia, total_sugerencia = self._buscar_sugerencia(carrito, contexto)
        contexto.fijar_envio(False, falta, sugerencia, total_sugerencia)
        if sugerencia is not None:
            color = " " + sugerencia.color if sugerencia.color is not None else ""
            contexto.registrar("Regla 8: faltan $" + str(falta) + " para el envío gratis; se sugiere "
                               + sugerencia.producto + color + " ($" + str(sugerencia.precio)
                               + "), el total quedaría en $" + str(total_sugerencia))
        else:
            contexto.registrar("Regla 8: faltan $" + str(falta)
                               + " para el envío gratis, pero ningún accesorio lo alcanza dentro del presupuesto")

    def _buscar_sugerencia(self, carrito, contexto):
        presupuesto = contexto.cliente.presupuesto
        en_carrito = carrito.skus()
        mejor, total_mejor = None, 0
        for v in contexto.compatibles:
            if not v.es_accesorio() or not v.tiene_stock() or v.sku in en_carrito:
                continue
            nuevo_total = ReglaDescuentoPack.total_si_agrega(carrito, v)
            if nuevo_total < self.UMBRAL or nuevo_total > presupuesto:
                continue
            if mejor is None or v.precio < mejor.precio:
                mejor, total_mejor = v, nuevo_total
        return mejor, total_mejor


# ======================================================================
# Motor de reglas: aplica cada regla en orden por polimorfismo
# ======================================================================
# OO · Polimorfismo: el motor no conoce las reglas concretas; solo sabe que
# todas son Regla y responden a aplicar(). Agregar una regla nueva no
# requiere cambiar el motor.
class MotorReglas:
    """Recorre las reglas y llama aplicar() en cada una, sin conocer su clase concreta."""

    # OO · Abstracción: el motor acepta cualquier subclase de Regla y rechaza
    # objetos que no lo sean (isinstance).
    def __init__(self, reglas):
        reglas = tuple(reglas)
        for regla in reglas:
            if not isinstance(regla, Regla):
                raise TypeError("MotorReglas solo acepta instancias de Regla: " + repr(regla))
        self._reglas = reglas

    reglas = property(lambda self: self._reglas)

    @classmethod
    def estandar(cls):
        """Las 8 reglas de la propuesta, en el orden en que deben aplicarse."""
        return cls((ReglaNivelPorUso(), ReglaEleccionFunda(), ReglaSustitucionStock(), ReglaMica(),
                    ReglaAccesorios(), ReglaDescuentoPack(), ReglaTopePresupuesto(), ReglaEnvioGratis()))

    # OO · Polimorfismo: la misma llamada 'regla.aplicar(...)' ejecuta un código
    # distinto según la clase de cada regla (despacho dinámico).
    def aplicar(self, carrito, contexto):
        for regla in self._reglas:
            regla.aplicar(carrito, contexto)            # polimorfismo
        return carrito

    def armar(self, cliente, catalogo, avisos=()):
        """Crea un carrito vacío y su contexto, registra los avisos previos (por
        ejemplo, el stock simulado de un caso de prueba) y aplica todas las reglas."""
        carrito = Carrito()
        contexto = ContextoCarrito(cliente, catalogo)
        for aviso in avisos:
            contexto.registrar(aviso)
        self.aplicar(carrito, contexto)
        return carrito, contexto


# ======================================================================
# Modo interactivo
# ======================================================================
# OO · Abstracción: un cambio pedido por el cliente es un objeto (carrito
# propuesto, descripción, si es quitar) que se valida antes de aplicarse.
class CambioPropuesto:
    """Un cambio pedido por el cliente, probado sobre una copia del carrito."""

    def __init__(self, carrito, descripcion, es_quitar=False):
        self._carrito = carrito
        self._descripcion = descripcion
        self._es_quitar = es_quitar

    carrito = property(lambda self: self._carrito)
    descripcion = property(lambda self: self._descripcion)
    es_quitar = property(lambda self: self._es_quitar)


# OO · Abstracción: la sesión es una máquina de estados con un método por
# estado; ejecutar() es la única entrada pública.
# OO · Encapsulamiento: el estado del menú, las opciones mostradas y el
# contador de cambios son privados; el carrito solo cambia en _procesar().
class SesionInteractiva:
    """Menú para que el cliente ajuste el carrito automático.

    Es una máquina de estados: cada vuelta lee UNA línea y el estado actual
    (menú, quitar, color, funda, agregar) decide qué método la interpreta.
    Cada cambio se prueba sobre una copia del carrito y se revalida
    (compatibilidad, stock, presupuesto y descuento) antes de aplicarse.

    La entrada se inyecta: con 'acciones' se usa un guion (pruebas) y sin él
    se lee del teclado. La salida usa la función 'escribir' (print por defecto).
    """

    OPCIONES_MENU = ("Ver carrito", "Quitar un producto", "Cambiar el color de un producto",
                     "Cambiar la funda", "Agregar un accesorio o mica", "Finalizar")

    # OO · Polimorfismo: 'escribir' y 'leer' se inyectan. Cualquier objeto que se
    # pueda llamar como una función sirve (print, input, list.append...); así la
    # misma sesión funciona con el teclado o con un guion de pruebas.
    def __init__(self, carrito, contexto, acciones=None, escribir=print, leer=input):
        self._carrito = carrito
        self._contexto = contexto
        self._acciones = None if acciones is None else list(acciones)
        self._indice_accion = 0
        self._escribir = escribir
        self._leer = leer
        self._estado = "menu"
        self._opciones = []                 # variantes del listado que se está mostrando
        self._indice_color = -1             # línea a la que se le cambia el color
        self._cambios_aplicados = 0
        self._terminada = False
        self._skus_compatibles = {v.sku for v in contexto.compatibles}
        # OO · Polimorfismo: el diccionario asocia cada estado a un método. ejecutar()
        # llama al manejador del estado actual sin preguntar cuál es.
        self._manejadores = {               # estado -> método que interpreta la entrada
            "menu": self._en_menu,
            "quitar": self._en_quitar,
            "color_item": self._en_color_item,
            "color_variante": self._en_color_variante,
            "funda": self._en_funda,
            "agregar": self._en_agregar,
        }

    carrito = property(lambda self: self._carrito)
    cambios_aplicados = property(lambda self: self._cambios_aplicados)

    # --- Ciclo principal ------------------------------------------------
    def ejecutar(self):
        self._mostrar_encabezado()
        while not self._terminada:
            if self._estado == "menu":
                self._mostrar_menu()
            entrada = self._leer_linea()
            if self._estado != "menu" and entrada.isdigit() and int(entrada) == 0:
                self._estado = "menu"                       # 0 = volver
                continue
            cambio = self._manejadores[self._estado](entrada)
            if cambio is not None:
                self._procesar(cambio)
        return self._carrito

    def _leer_linea(self):
        if self._acciones is not None:
            if self._indice_accion < len(self._acciones):
                entrada = self._acciones[self._indice_accion]
                self._indice_accion += 1
            else:                                           # guion terminado: salir
                entrada = "6" if self._estado == "menu" else "0"
            self._escribir("> " + entrada)
        else:
            try:
                entrada = self._leer("> ")
            except (EOFError, KeyboardInterrupt):
                entrada = "6" if self._estado == "menu" else "0"
        return entrada.strip().lower()

    # --- Presentación ---------------------------------------------------
    def _mostrar_encabezado(self):
        escribir = self._escribir
        escribir("\n" + "-" * 70)
        escribir("MODO INTERACTIVO: revisa y ajusta tu carrito")
        escribir("-" * 70)
        escribir("Propuesta automática:")
        for linea in self._carrito.lineas():
            escribir("  [" + linea.rol + "] " + linea.variante.descripcion() + " | $" + str(linea.variante.precio))
        escribir("  Total $" + str(self._carrito.total()) + " (descuento -$" + str(self._carrito.descuento())
                 + ") | presupuesto $" + str(self._contexto.cliente.presupuesto))
        if self._contexto.sugerencia is not None:
            escribir("  Sugerencia: agrega " + self._contexto.sugerencia.producto + " y el envío queda gratis")

    def _mostrar_menu(self):
        self._escribir("\n¿Qué quieres hacer?")
        for numero, texto in enumerate(self.OPCIONES_MENU, start=1):
            self._escribir("  " + str(numero) + ") " + texto)

    def _mostrar_lineas_numeradas(self):
        if self._carrito.esta_vacio():
            self._escribir("El carrito está vacío.")
        for numero, linea in enumerate(self._carrito.lineas(), start=1):
            v = linea.variante
            self._escribir("  " + str(numero) + ") [" + linea.rol + "] " + v.descripcion()
                           + " | $" + str(v.precio) + " | stock " + str(v.stock))

    def _numero_valido(self, entrada, maximo):
        """Número de 1 a maximo, o None (y avisa)."""
        if entrada.isdigit() and 1 <= int(entrada) <= maximo:
            return int(entrada)
        self._escribir("Número no válido (0 = volver).")
        return None

    # --- Estados de la máquina -------------------------------------------
    def _en_menu(self, entrada):
        carrito, contexto = self._carrito, self._contexto
        if entrada in ("1", "2", "3"):
            self._mostrar_lineas_numeradas()

        if entrada == "1":
            self._escribir("  Subtotal $" + str(carrito.subtotal()) + " | descuento -$" + str(carrito.descuento())
                           + " | total $" + str(carrito.total()) + " | presupuesto $"
                           + str(contexto.cliente.presupuesto))
        elif entrada == "2":
            if not carrito.esta_vacio():
                self._escribir("¿Qué producto quitas? (número, 0 = volver)")
                self._estado = "quitar"
        elif entrada == "3":
            if not carrito.esta_vacio():
                self._escribir("¿A qué producto le cambias el color? (número, 0 = volver)")
                self._estado = "color_item"
        elif entrada == "4":
            en_carrito = carrito.skus()
            self._opciones = [v for v in contexto.fundas_compatibles()
                              if v.tiene_stock() and v.sku not in en_carrito]
            self._escribir("Fundas disponibles para " + contexto.cliente.modelo + " (nivel recomendado: "
                           + str(contexto.nivel_requerido) + "):")
            for numero, v in enumerate(self._opciones, start=1):
                detalle = " · " + v.color if v.color is not None else ""
                self._escribir("  " + str(numero) + ") " + v.producto + detalle + " | nivel "
                               + str(v.nivel_proteccion) + " | estilo " + v.estilo + " | $" + str(v.precio)
                               + " | stock " + str(v.stock))
            self._escribir("¿Cuál eliges? (número, 0 = volver)")
            self._estado = "funda"
        elif entrada == "5":
            en_carrito = carrito.skus()
            tiene_mica = carrito.tiene("mica")
            self._opciones = [v for v in contexto.compatibles
                              if v.tiene_stock() and v.sku not in en_carrito
                              and (v.es_accesorio() or (v.tipo == "mica" and not tiene_mica))]
            if len(self._opciones) == 0:
                self._escribir("No hay más accesorios compatibles con stock.")
            else:
                self._escribir("Accesorios disponibles para " + contexto.cliente.modelo + ":")
                for numero, v in enumerate(self._opciones, start=1):
                    self._escribir("  " + str(numero) + ") " + v.descripcion() + " | $" + str(v.precio)
                                   + " | stock " + str(v.stock))
                self._escribir("¿Cuál agregas? (número, 0 = volver)")
                self._estado = "agregar"
        elif entrada == "6":
            self._terminada = True
        else:
            self._escribir("Opción no válida, elige un número del 1 al 6.")
        return None

    def _en_quitar(self, entrada):
        numero = self._numero_valido(entrada, len(self._carrito))
        if numero is None:
            return None
        propuesta = self._carrito.copia()
        quitada = propuesta.lineas()[numero - 1]
        propuesta.quitar(quitada)
        self._estado = "menu"
        return CambioPropuesto(propuesta, "quitar " + quitada.variante.producto, es_quitar=True)

    def _en_color_item(self, entrada):
        numero = self._numero_valido(entrada, len(self._carrito))
        if numero is None:
            return None
        actual = self._carrito.lineas()[numero - 1].variante
        self._opciones = [v for v in self._contexto.compatibles
                          if v.handle == actual.handle and v.sku != actual.sku and v.tiene_stock()]
        if len(self._opciones) == 0:
            self._escribir(actual.producto + " no tiene otros colores con stock para "
                           + self._contexto.cliente.modelo + ".")
            self._estado = "menu"
            return None
        self._indice_color = numero - 1
        self._escribir("Colores disponibles de " + actual.producto + ":")
        for numero_opcion, v in enumerate(self._opciones, start=1):
            self._escribir("  " + str(numero_opcion) + ") " + str(v.color) + " | stock " + str(v.stock))
        self._escribir("¿Cuál eliges? (número, 0 = volver)")
        self._estado = "color_variante"
        return None

    def _en_color_variante(self, entrada):
        numero = self._numero_valido(entrada, len(self._opciones))
        if numero is None:
            return None
        propuesta = self._carrito.copia()
        linea = propuesta.lineas()[self._indice_color]
        anterior, nueva = linea.variante, self._opciones[numero - 1]
        linea.cambiar_variante(nueva)
        self._estado = "menu"
        return CambioPropuesto(propuesta, "cambiar " + anterior.producto + " de " + str(anterior.color)
                               + " a " + str(nueva.color))

    def _en_funda(self, entrada):
        numero = self._numero_valido(entrada, len(self._opciones))
        if numero is None:
            return None
        nueva = self._opciones[numero - 1]
        propuesta = self._carrito.copia()
        linea_funda = propuesta.linea_de("funda")
        if linea_funda is None:
            propuesta.agregar(nueva, "funda", al_inicio=True)
            descripcion = "agregar funda " + nueva.producto
        else:
            descripcion = "cambiar la funda " + linea_funda.variante.producto + " por " + nueva.producto
            linea_funda.cambiar_variante(nueva)
        self._estado = "menu"
        return CambioPropuesto(propuesta, descripcion)

    def _en_agregar(self, entrada):
        numero = self._numero_valido(entrada, len(self._opciones))
        if numero is None:
            return None
        nuevo = self._opciones[numero - 1]
        propuesta = self._carrito.copia()
        rol = "mica" if nuevo.tipo == "mica" else "accesorio"
        prioridad = len(ReglaAccesorios().prioridades(self._contexto)) + 1   # después de los automáticos
        propuesta.agregar(nuevo, rol, prioridad=prioridad)
        self._estado = "menu"
        return CambioPropuesto(propuesta, "agregar " + nuevo.producto)

    # --- Revalidación y aplicación del cambio ----------------------------
    def _problemas(self, propuesta):
        """Compatibilidad, stock y unicidad de cada línea del carrito propuesto."""
        problemas = []
        vistos = []
        modelo = self._contexto.cliente.modelo
        for linea in propuesta.lineas():
            v = linea.variante
            if v.sku not in self._skus_compatibles:
                problemas.append(v.producto + " no es compatible con " + modelo)
            if v.stock < linea.cantidad:
                problemas.append(v.producto + " no tiene stock suficiente (quedan " + str(v.stock) + ")")
            if v.sku in vistos:
                problemas.append(v.producto + " ya está en el carrito")
            vistos.append(v.sku)
        if sum(1 for l in propuesta.lineas() if l.rol == "funda") > 1:
            problemas.append("el carrito solo puede llevar una funda")
        if sum(1 for l in propuesta.lineas() if l.rol == "mica") > 1:
            problemas.append("el carrito solo puede llevar una mica")
        return problemas

    def _avisos(self, propuesta):
        """Reglas que el cambio rompe o vuelve a cumplir (comparando antes y después)."""
        actual, contexto, cliente = self._carrito, self._contexto, self._contexto.cliente
        avisos = []
        funda_antes = actual.linea_de("funda")
        funda_nueva = propuesta.linea_de("funda")
        if funda_nueva is None:
            avisos.append("Regla 2: el carrito queda sin funda")
        elif funda_antes is None or funda_nueva.variante.sku != funda_antes.variante.sku:
            nueva = funda_nueva.variante
            if nueva.nivel_proteccion < contexto.nivel_requerido:
                avisos.append("Regla 1: la funda es nivel " + str(nueva.nivel_proteccion) + ", menor al nivel "
                              + str(contexto.nivel_requerido) + " recomendado para uso " + cliente.uso)
            if cliente.tiene_estilo() and nueva.estilo != cliente.estilo:
                avisos.append("Aviso: la funda es estilo " + nueva.estilo + ", no " + cliente.estilo)

        if actual.tiene("mica") and not propuesta.tiene("mica"):
            avisos.append("Regla 4: el carrito queda sin mica (la mica es obligatoria)")
        elif not actual.tiene("mica") and propuesta.tiene("mica"):
            avisos.append("Regla 4: el carrito vuelve a tener mica")

        if actual.descuento() > 0 and propuesta.descuento() == 0:
            avisos.append("Regla 6: se pierde el descuento por pack (era -$" + str(actual.descuento()) + ")")
        elif actual.descuento() == 0 and propuesta.descuento() > 0:
            avisos.append("Regla 6: se activa el descuento por pack (-$" + str(propuesta.descuento()) + ")")

        if propuesta.total() > cliente.presupuesto:
            avisos.append("Regla 7: el total $" + str(propuesta.total()) + " supera tu presupuesto de $"
                          + str(cliente.presupuesto))

        umbral = ReglaEnvioGratis.UMBRAL
        envio_nuevo = propuesta.total() >= umbral
        falta_nueva = umbral - propuesta.total()
        if contexto.envio_gratis and not envio_nuevo:
            avisos.append("Regla 8: se pierde el envío gratis (faltan $" + str(falta_nueva) + ")")
        elif not contexto.envio_gratis and envio_nuevo:
            avisos.append("Regla 8: ahora el envío es gratis")
        elif not envio_nuevo and falta_nueva < ReglaEnvioGratis.MARGEN_SUGERENCIA:
            avisos.append("Regla 8: faltan $" + str(falta_nueva) + " para el envío gratis")
        return avisos

    # OO · Encapsulamiento: aquí se revalida el carrito propuesto y, si pasa,
    # el carrito real lo adopta. Nada más modifica el carrito durante la sesión.
    def _procesar(self, cambio):
        propuesta, contexto = cambio.carrito, self._contexto
        presupuesto = contexto.cliente.presupuesto
        ReglaDescuentoPack.actualizar(propuesta)                # regla 6 sobre el carrito propuesto

        self._escribir("\nCambio solicitado: " + cambio.descripcion)
        problemas = self._problemas(propuesta)
        if len(problemas) > 0:
            self._escribir("  RECHAZADO:")
            for problema in problemas:
                self._escribir("   - " + problema)
            contexto.registrar("Cliente: " + cambio.descripcion + " -> rechazado (" + "; ".join(problemas) + ")")
            return

        if propuesta.total() > presupuesto and not cambio.es_quitar:     # regla 7
            self._escribir("  RECHAZADO: el total quedaría en $" + str(propuesta.total())
                           + " y supera tu presupuesto de $" + str(presupuesto) + " por $"
                           + str(propuesta.total() - presupuesto) + " (regla 7)")
            contexto.registrar("Cliente: " + cambio.descripcion + " -> rechazado (regla 7: el total sería $"
                               + str(propuesta.total()) + ")")
            return

        avisos = self._avisos(propuesta)
        self._carrito.adoptar(propuesta)
        total = self._carrito.total()
        contexto.fijar_presupuesto_alcanza(total <= presupuesto)
        # la sugerencia de la regla 8 era para el carrito anterior
        contexto.fijar_envio(total >= ReglaEnvioGratis.UMBRAL, ReglaEnvioGratis.UMBRAL - total)
        self._cambios_aplicados += 1

        contexto.registrar("Cliente: " + cambio.descripcion + " -> aplicado, total $" + str(total)
                           + "".join(". " + aviso for aviso in avisos))
        self._escribir("  APLICADO. Total $" + str(total) + " (subtotal $" + str(self._carrito.subtotal())
                       + ", descuento -$" + str(self._carrito.descuento()) + "), presupuesto $" + str(presupuesto))
        for aviso in avisos:
            self._escribir("   ! " + aviso)


# ======================================================================
# Salida final: IdsVariantes, EnlaceCarrito y ResumenFinal
# ======================================================================
# OO · Abstracción: IdsVariantes representa el archivo shielded_variantes_ids.csv
# (sku,id_variante). Quien lo usa pregunta id_de(sku) sin saber cómo se leyó.
# OO · Encapsulamiento: el diccionario interno no se expone; si el archivo no
# existe, el objeto queda vacío y lo informa con existe().
class IdsVariantes:
    """ID numérico de Shopify de cada variante, necesario para el enlace /cart/."""

    def __init__(self, ruta):
        self._ruta = ruta
        self._ids = {}
        self._existe = os.path.isfile(ruta)
        if self._existe:
            self._cargar()

    def _cargar(self):
        with open(self._ruta, "r", encoding="utf-8-sig", newline="") as archivo:
            filas = csv.reader(archivo)
            next(filas, None)                       # encabezado
            for fila in filas:
                if len(fila) < 2:
                    continue
                sku, id_variante = fila[0].strip(), fila[1].strip()
                if sku != "" and id_variante.isdigit():
                    self._ids[sku] = id_variante

    ruta = property(lambda self: self._ruta)

    def existe(self):
        return self._existe

    def id_de(self, sku):
        return self._ids.get(sku)

    # OO · Polimorfismo: 'sku in ids' y len(ids) funcionan porque la clase
    # implementa los protocolos __contains__ y __len__.
    def __contains__(self, sku):
        return sku in self._ids

    def __len__(self):
        return len(self._ids)

    def descripcion_carga(self):
        if not self._existe:
            return ("IDs de variante: no se encontró " + self._ruta
                    + " (el enlace de carrito no estará disponible)")
        return "IDs de variante: " + str(len(self)) + " cargados desde " + self._ruta


# OO · Abstracción: el enlace de Shopify es un objeto con una sola
# responsabilidad: traducir un carrito a /cart/<id>:<cantidad>,...
class EnlaceCarrito:
    """Enlace de pago de Shopify para un carrito."""

    URL_TIENDA = "https://shielded-z8bobsjr.myshopify.com"

    def __init__(self, carrito, ids):
        self._carrito = carrito
        self._ids = ids

    def skus_sin_id(self):
        return [linea.variante.sku for linea in self._carrito.lineas() if linea.variante.sku not in self._ids]

    def disponible(self):
        return not self._carrito.esta_vacio() and len(self.skus_sin_id()) == 0

    def url(self):
        """El enlace, o None si el carrito está vacío o falta algún ID."""
        if not self.disponible():
            return None
        items = [self._ids.id_de(linea.variante.sku) + ":" + str(linea.cantidad) for linea in self._carrito.lineas()]
        return self.URL_TIENDA + "/cart/" + ",".join(items)


# OO · Abstracción: ResumenFinal arma el texto final (cliente, productos,
# totales, decisiones, reemplazos y enlace) con el mismo formato que la versión
# imperativa. lineas() devuelve el texto y mostrar() lo escribe.
# OO · Encapsulamiento: cada sección es un método no público (_productos,
# _totales...); desde fuera solo se ve el resumen completo.
# OO · Polimorfismo: 'escribir' puede ser print o cualquier función que reciba
# una línea (la suite de pruebas usa la misma clase).
class ResumenFinal:
    """Resumen final del carrito: lo que el cliente ve al terminar."""

    def __init__(self, carrito, contexto, ids):
        self._carrito = carrito
        self._contexto = contexto
        self._ids = ids

    def lineas(self):
        return (self._cabecera() + self._productos() + self._totales() + self._decisiones()
                + self._reemplazos() + self._enlace())

    def mostrar(self, escribir=print):
        for linea in self.lineas():
            escribir(linea)

    @staticmethod
    def _detalle(variante):
        if variante.es_cable():
            return " · " + variante.conector
        return " · " + variante.color if variante.color is not None else ""

    @staticmethod
    def _con_color(variante):
        if variante is None:
            return "(sin producto)"
        return variante.producto + (" " + variante.color if variante.color is not None else "")

    def _cabecera(self):
        cliente = self._contexto.cliente
        return ["\n" + "#" * 70, "RESUMEN FINAL - Shielded from Day One", "#" * 70,
                "Cliente: " + cliente.modelo + " | uso " + cliente.uso
                + " (nivel " + str(self._contexto.nivel_requerido) + ")"
                + " | estilo " + (cliente.estilo or "(sin preferencia)")
                + " | presupuesto $" + str(cliente.presupuesto)]

    def _productos(self):
        lineas = ["\nProductos:"]
        if self._carrito.esta_vacio():
            lineas.append("  (el carrito está vacío)")
        for linea in self._carrito.lineas():
            v = linea.variante
            lineas.append("  [" + linea.rol + "] " + v.producto + self._detalle(v) + " | " + v.sku
                          + " | $" + str(v.precio) + " x " + str(linea.cantidad))
        return lineas

    def _totales(self):
        carrito, contexto = self._carrito, self._contexto
        presupuesto = contexto.cliente.presupuesto
        total, descuento = carrito.total(), carrito.descuento()
        lineas = ["\nTotales:", "  Subtotal:     $" + str(carrito.subtotal())]
        if descuento > 0:
            lineas.append("  Descuento:   -$" + str(descuento) + " (pack " + str(ReglaDescuentoPack.PORCENTAJE) + "%)")
        else:
            lineas.append("  Descuento:    $0 (sin pack: requiere funda + mica + al menos un accesorio)")
        lineas.append("  Total:        $" + str(total))
        if contexto.presupuesto_alcanza:
            lineas.append("  Presupuesto:  $" + str(presupuesto) + " (alcanza, sobran $" + str(presupuesto - total) + ")")
        else:
            lineas.append("  Presupuesto:  $" + str(presupuesto) + " (NO alcanza: se necesitan al menos $"
                          + str(total) + ")")
        if contexto.envio_gratis:
            lineas.append("  Envío:        GRATIS (total sobre $" + str(ReglaEnvioGratis.UMBRAL) + ")")
        else:
            lineas.append("  Envío:        con costo (faltan $" + str(contexto.falta_envio)
                          + " para el envío gratis de $" + str(ReglaEnvioGratis.UMBRAL) + ")")
            if contexto.sugerencia is not None:
                lineas.append("                Sugerencia: agrega " + contexto.sugerencia.producto
                              + " ($" + str(contexto.sugerencia.precio) + ") y el total queda en $"
                              + str(contexto.total_con_sugerencia) + " con envío gratis")
        return lineas

    def _decisiones(self):
        return ["\nDecisiones tomadas:"] + ["  " + str(n) + ". " + d
                                            for n, d in enumerate(self._contexto.decisiones(), start=1)]

    def _reemplazos(self):
        reemplazos = self._contexto.reemplazos()
        if len(reemplazos) == 0:
            return []
        lineas = ["\nReemplazos:"]
        for r in reemplazos:
            lineas.append("  - Regla " + str(r.regla) + ": " + self._con_color(r.original)
                          + " -> " + self._con_color(r.reemplazo))
            lineas.append("    Motivo: " + r.motivo)
        return lineas

    def _enlace(self):
        enlace = EnlaceCarrito(self._carrito, self._ids)
        lineas = ["\nEnlace para pagar:"]
        if self._carrito.esta_vacio():
            lineas.append("  No hay productos en el carrito.")
        elif not enlace.disponible():
            sin_id = enlace.skus_sin_id()
            lineas.append("  No disponible: faltan los ID de variante de " + str(len(sin_id)) + " producto(s):")
            lineas += ["   - " + sku for sku in sin_id]
            lineas.append("  Genera " + self._ids.ruta + " con: python3 obtener_ids_variantes.py")
        else:
            lineas.append("  " + enlace.url())
            if not self._contexto.presupuesto_alcanza:
                lineas.append("  Atención: el total supera tu presupuesto.")
        return lineas


# ======================================================================
# Pruebas: CasoPrueba, ResultadoCaso y SuitePruebas
# ======================================================================
# OO · Abstracción y encapsulamiento: un caso de prueba es un objeto de solo
# lectura con sus datos de entrada y sus resultados esperados.
class CasoPrueba:
    """Datos de entrada de un caso y lo que se espera del carrito resultante."""

    def __init__(self, nombre, modelo, presupuesto, uso, estilo="", ajustes_stock=None, acciones=None,
                 esperado=None, total_esperado=None, alcanza_esperado=None, sugerencia_esperada=None):
        self._nombre = nombre
        self._modelo = modelo
        self._presupuesto = presupuesto
        self._uso = uso
        self._estilo = estilo
        self._ajustes_stock = dict(ajustes_stock or {})
        self._acciones = None if acciones is None else tuple(acciones)
        self._esperado = None if esperado is None else tuple(esperado)
        self._total_esperado = total_esperado
        self._alcanza_esperado = alcanza_esperado
        self._sugerencia_esperada = sugerencia_esperada

    nombre = property(lambda self: self._nombre)
    modelo = property(lambda self: self._modelo)
    presupuesto = property(lambda self: self._presupuesto)
    uso = property(lambda self: self._uso)
    estilo = property(lambda self: self._estilo)
    ajustes_stock = property(lambda self: dict(self._ajustes_stock))
    acciones = property(lambda self: self._acciones)
    esperado = property(lambda self: self._esperado)
    total_esperado = property(lambda self: self._total_esperado)
    alcanza_esperado = property(lambda self: self._alcanza_esperado)
    sugerencia_esperada = property(lambda self: self._sugerencia_esperada)

    def espera_rechazo(self):
        return self._esperado is None

    def es_interactivo(self):
        return self._acciones is not None


# OO · Encapsulamiento: el resultado se compara con lo esperado al crearse
# (_comparar) y expone solo ok() y la tupla de fallas.
class ResultadoCaso:
    """Lo que produjo el carrito para un caso y en qué difiere de lo esperado."""

    def __init__(self, caso, rechazado, skus=(), total=None, alcanza=None, sugerencia=None):
        self._caso = caso
        self._rechazado = rechazado
        self._skus = tuple(skus)
        self._total = total
        self._alcanza = alcanza
        self._sugerencia = sugerencia
        self._fallas = tuple(self._comparar())

    caso = property(lambda self: self._caso)
    rechazado = property(lambda self: self._rechazado)
    skus = property(lambda self: self._skus)
    total = property(lambda self: self._total)
    alcanza = property(lambda self: self._alcanza)
    sugerencia = property(lambda self: self._sugerencia)
    fallas = property(lambda self: self._fallas)

    def ok(self):
        return len(self._fallas) == 0

    def _comparar(self):
        caso = self._caso
        if caso.espera_rechazo() or self._rechazado:
            if caso.espera_rechazo() and self._rechazado:
                return []
            return ["no se esperaba rechazo"] if self._rechazado else ["se esperaba rechazo"]
        fallas = []
        if self._skus != caso.esperado:
            fallas.append("SKU esperados " + str(list(caso.esperado)) + ", obtenidos " + str(list(self._skus)))
        if self._total != caso.total_esperado:
            fallas.append("total esperado $" + str(caso.total_esperado) + ", obtenido $" + str(self._total))
        if self._alcanza != caso.alcanza_esperado:
            fallas.append("alcanza esperado " + str(caso.alcanza_esperado) + ", obtenido " + str(self._alcanza))
        if self._sugerencia != caso.sugerencia_esperada:
            fallas.append("sugerencia esperada " + str(caso.sugerencia_esperada) + ", obtenida "
                          + str(self._sugerencia))
        return fallas


# OO · Abstracción: la suite reúne catálogo, motor y casos; ejecutar() arma
# cada carrito con las mismas clases que el modo cliente.
class SuitePruebas:
    """Ejecuta los casos con el motor de reglas (y la sesión interactiva si el caso
    trae acciones) y compara cada resultado con lo esperado."""

    def __init__(self, catalogo, motor, casos, ids):
        self._catalogo = catalogo
        self._motor = motor
        self._casos = tuple(casos)
        self._ids = ids

    casos = property(lambda self: self._casos)

    def ejecutar_caso(self, caso, escribir=print):
        escribir(texto_entrada(caso.modelo, caso.presupuesto, caso.uso, caso.estilo))
        try:
            cliente = Cliente(caso.modelo, caso.presupuesto, caso.uso, caso.estilo, self._catalogo.modelos)
        except ClienteInvalidoError as error:
            escribir("Entrada rechazada:")
            for mensaje in error.errores:
                escribir("  - " + mensaje)
            return ResultadoCaso(caso, rechazado=True)

        with self._catalogo.stock_simulado(caso.ajustes_stock):
            avisos = self._catalogo.avisos_simulacion(caso.ajustes_stock)
            carrito, contexto = self._motor.armar(cliente, self._catalogo, avisos)
            if caso.es_interactivo():
                SesionInteractiva(carrito, contexto, acciones=caso.acciones, escribir=escribir).ejecutar()
            ResumenFinal(carrito, contexto, self._ids).mostrar(escribir)
            sugerencia = contexto.sugerencia.sku if contexto.sugerencia is not None else None
            return ResultadoCaso(caso, rechazado=False, skus=carrito.skus(), total=carrito.total(),
                                 alcanza=contexto.presupuesto_alcanza, sugerencia=sugerencia)

    def ejecutar(self, escribir=print):
        """Corre todos los casos, informa OK/FALLA y devuelve la lista de resultados."""
        resultados = []
        for caso in self._casos:
            escribir("\n" + "=" * 70)
            escribir("CASO: " + caso.nombre)
            escribir("=" * 70)
            resultado = self.ejecutar_caso(caso, escribir)
            if resultado.rechazado:
                escribir("RESULTADO: OK (se esperaba rechazo)" if resultado.ok()
                         else "RESULTADO: FALLA (no se esperaba rechazo)")
            elif resultado.ok():
                escribir("RESULTADO: OK")
            else:
                escribir("RESULTADO: FALLA")
                for falla in resultado.fallas:
                    escribir("  - " + falla)
            resultados.append(resultado)
        correctos = sum(1 for r in resultados if r.ok())
        escribir("\n" + "=" * 70)
        escribir("Casos OK: " + str(correctos) + " | Casos con falla: " + str(len(resultados) - correctos))
        return resultados


# Los 17 casos de carrito_imperativo.py, con los mismos datos y resultados esperados.
# esperado=None indica que la entrada debe rechazarse. En los casos interactivos lo
# esperado es el carrito FINAL; un cambio aplicado anula la sugerencia de la regla 8.
CASOS_PRUEBA = (
    CasoPrueba('Ejemplo de la propuesta (navy con 2 unidades)',
               modelo='iPhone 18 Pro', presupuesto=35000, uso='terreno', estilo='rugged',
               ajustes_stock={'SH-HVM-IP18P-NAV': 2},
               esperado=('SH-HVM-IP18P-NAV', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=32364, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Mismo cliente con el stock real del CSV',
               modelo='iPhone 18 Pro', presupuesto=35000, uso='terreno', estilo='rugged',
               esperado=('SH-HVG-IP18P-NEG', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=34164, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Sin funda del estilo y Mica 9H agotada',
               modelo='Redmi 14C', presupuesto=30000, uso='deporte', estilo='naturaleza',
               esperado=('SH-HVC-RM14C-TRA', 'SH-MPR-RM14C', 'SH-PCA-RM14C'),
               total_esperado=25173, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Funda del estilo agotada -> otra del mismo nivel',
               modelo='Redmi 14C', presupuesto=30000, uso='estudiante', estilo='naturaleza',
               esperado=('SH-CSN-RM14C', 'SH-MPR-RM14C', 'SH-PCA-RM14C'),
               total_esperado=26973, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Nivel 1 completo agotado -> nivel superior',
               modelo='Galaxy A06', presupuesto=30000, uso='diario', estilo='minimal',
               ajustes_stock={'SH-LSC-GA06-TRA': 0, 'SH-LSS-GA06-NEG': 0, 'SH-LSS-GA06-NAV': 0, 'SH-LSS-GA06-BLA': 0, 'SH-LSS-GA06-CEL': 0},
               esperado=('SH-CSN-GA06', 'SH-MIC-GA06', 'SH-PCA-GA06'),
               total_esperado=25173, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('iPhone 13: cable Lightning',
               modelo='iPhone 13', presupuesto=26000, uso='diario', estilo='',
               esperado=('SH-LSC-IP13-TRA', 'SH-MIC-IP13', 'SH-PCA-IP13', 'SH-CAB-L'),
               total_esperado=25164, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Funda + mica superan el presupuesto -> funda más barata',
               modelo='iPhone 16', presupuesto=21000, uso='terreno', estilo='rugged',
               esperado=('SH-HVC-IP16-TRA', 'SH-MIC-IP16'),
               total_esperado=20980, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Presupuesto insuficiente -> informar mínimo',
               modelo='iPhone 16', presupuesto=15000, uso='terreno', estilo='rugged',
               esperado=('SH-HVC-IP16-TRA', 'SH-MIC-IP16'),
               total_esperado=20980, alcanza_esperado=False, sugerencia_esperada=None),
    CasoPrueba('Cerca del envío gratis -> sugerir accesorio',
               modelo='Galaxy S26 Ultra', presupuesto=27000, uso='terreno', estilo='rugged',
               esperado=('SH-HVM-GS26U-NEG', 'SH-MIC-GS26U'),
               total_esperado=23980, alcanza_esperado=True, sugerencia_esperada='SH-GRP-NEG'),
    CasoPrueba('Entrada inválida',
               modelo='iPhone 12', presupuesto=5000, uso='oficina', estilo='retro',
               esperado=None),
    CasoPrueba('iPhone 13 estudiante gamer: nivel 2 con cable Lightning',
               modelo='iPhone 13', presupuesto=32000, uso='estudiante', estilo='gamer',
               esperado=('SH-CSN-IP13', 'SH-MIC-IP13', 'SH-PCA-IP13', 'SH-CAB-L'),
               total_esperado=31464, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Presupuesto insuficiente con la funda más barata del nivel',
               modelo='Galaxy A06', presupuesto=12000, uso='diario', estilo='',
               esperado=('SH-LSC-GA06-TRA', 'SH-MIC-GA06'),
               total_esperado=15980, alcanza_esperado=False, sugerencia_esperada=None),
    CasoPrueba('Sugerencia de envío gratis con descuento de pack activo',
               modelo='Galaxy A16', presupuesto=29000, uso='terreno', estilo='minimal',
               esperado=('SH-HVC-GA16-TRA', 'SH-MIC-GA16', 'SH-PCA-GA16'),
               total_esperado=23373, alcanza_esperado=True, sugerencia_esperada='SH-GRP-NEG'),
    CasoPrueba('Interactivo: quitar la mica rompe la regla 4 y elimina el descuento',
               modelo='iPhone 18 Pro', presupuesto=35000, uso='terreno', estilo='rugged',
               ajustes_stock={'SH-HVM-IP18P-NAV': 2},
               acciones=('2', '2', '6'),
               esperado=('SH-HVM-IP18P-NAV', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=29970, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Interactivo: cargador rechazado por presupuesto, grip aceptado',
               modelo='Galaxy S26 Ultra', presupuesto=27000, uso='terreno', estilo='rugged',
               acciones=('5', '1', '5', '3', '6'),
               esperado=('SH-HVM-GS26U-NEG', 'SH-MIC-GS26U', 'SH-GRP-NEG'),
               total_esperado=26973, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Interactivo: cambiar el color de la funda',
               modelo='iPhone 18 Pro', presupuesto=35000, uso='terreno', estilo='rugged',
               acciones=('3', '1', '1', '6'),
               esperado=('SH-HVG-IP18P-STL', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=34164, alcanza_esperado=True, sugerencia_esperada=None),
    CasoPrueba('Interactivo: opción inválida y funda de nivel menor al requerido',
               modelo='iPhone 18 Pro', presupuesto=35000, uso='terreno', estilo='rugged',
               ajustes_stock={'SH-HVM-IP18P-NAV': 2},
               acciones=('9', '4', '7', '6'),
               esperado=('SH-LSC-IP18P-TRA', 'SH-MIC-IP18P', 'SH-PCA-IP18P', 'SH-CAB-C'),
               total_esperado=25164, alcanza_esperado=True, sugerencia_esperada=None),
)


# ======================================================================
# Programa principal: modo cliente y suite de pruebas
# ======================================================================
def texto_entrada(modelo, presupuesto, uso, estilo):
    """Línea "Entrada: ..." con el mismo formato que la versión imperativa."""
    estilo = estilo.strip().lower()
    return ("Entrada: " + modelo + " | presupuesto $" + str(presupuesto) + " | uso " + uso.strip().lower()
            + " | estilo " + (estilo or "(sin preferencia)"))


def pedir_cliente(catalogo):
    """Pide los datos por consola hasta que Cliente los acepte (E/S solo en esta función)."""
    print("\nShielded from Day One - protege tu celular nuevo desde el primer día")
    print("\nModelos disponibles:")
    for numero, modelo in enumerate(catalogo.modelos, start=1):
        print("  " + str(numero) + ")", modelo)

    modelo = None
    while modelo is None:
        texto = input("Modelo de tu celular (número o nombre): ").strip()
        if texto.isdigit() and 1 <= int(texto) <= len(catalogo.modelos):
            modelo = catalogo.modelos[int(texto) - 1]
        else:
            modelo = next((m for m in catalogo.modelos if m.lower() == texto.lower()), None)
        if modelo is None:
            print("  Modelo no válido.")

    presupuesto = 0
    while presupuesto <= Cliente.PRESUPUESTO_MINIMO:
        texto = input("Presupuesto máximo en CLP (mayor que $" + str(Cliente.PRESUPUESTO_MINIMO) + "): ")
        texto = texto.replace("$", "").replace(".", "").strip()
        presupuesto = int(texto) if texto.isdigit() else 0
        if presupuesto <= Cliente.PRESUPUESTO_MINIMO:
            print("  Presupuesto no válido.")

    uso = ""
    while uso not in Cliente.USOS_VALIDOS:
        uso = input("Tipo de uso (diario, estudiante, terreno, deporte): ").strip().lower()
        if uso not in Cliente.USOS_VALIDOS:
            print("  Uso no válido.")

    estilo = None
    while estilo is None:
        texto = input("Estilo preferido (minimal, rugged, tech, naturaleza, gamer; Enter = ninguno): ").strip().lower()
        if texto == "" or texto in Cliente.ESTILOS_VALIDOS:
            estilo = texto
        else:
            print("  Estilo no válido.")

    return Cliente(modelo, presupuesto, uso, estilo, catalogo.modelos)


# OO · Abstracción: main solo crea objetos y los conecta (Catalogo,
# IdsVariantes, MotorReglas, Cliente, SesionInteractiva, ResumenFinal y
# SuitePruebas); la lógica del
# carrito vive en las clases.
def main():
    try:
        catalogo = Catalogo(RUTA_CSV)
    except FileNotFoundError as error:
        print(error)
        print("Deja shielded_productos_shopify.csv en la misma carpeta que este script.")
        return 1
    motor = MotorReglas.estandar()
    print("Catálogo:", len(catalogo), "variantes cargadas,",
          catalogo.filas_leidas - len(catalogo), "filas descartadas de", catalogo.filas_leidas)
    ids = IdsVariantes(RUTA_IDS_VARIANTES)
    print(ids.descripcion_carga())

    if len(sys.argv) > 1 and sys.argv[1] == "--pruebas":
        resultados = SuitePruebas(catalogo, motor, CASOS_PRUEBA, ids).ejecutar()
        return 0 if all(r.ok() for r in resultados) else 1

    try:
        cliente = pedir_cliente(catalogo)
    except (EOFError, KeyboardInterrupt):
        print("\nEntrada terminada.")
        return 0
    print("\n" + "=" * 70)
    print("CASO: Tu carrito Shielded from Day One")
    print("=" * 70)
    print(texto_entrada(cliente.modelo, cliente.presupuesto, cliente.uso, cliente.estilo))
    carrito, contexto = motor.armar(cliente, catalogo)
    SesionInteractiva(carrito, contexto).ejecutar()     # lee del teclado
    ResumenFinal(carrito, contexto, ids).mostrar()
    print("\nGracias por armar tu kit Shielded from Day One.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
