# -*- coding: utf-8 -*-
# Carrito Evento Especial "Protegido desde un inicio" - Shielded
# Versión IMPERATIVA: variables mutables, listas, diccionarios, ciclos y condicionales.
#
# Cómo se aplica el paradigma imperativo en este archivo:
#   - El programa es una secuencia de instrucciones que se ejecutan de arriba
#     hacia abajo. No hay clases ni funciones propias: el "cómo" de cada regla
#     está escrito paso a paso, en el orden en que ocurre.
#   - El estado vive en variables que se reasignan (subtotal, total, carrito,
#     funda_final, estado_menu...). Cada regla LEE ese estado y lo MODIFICA.
#   - Los datos son listas y diccionarios mutables: se agregan elementos con
#     append, se quitan con pop y se cambian valores por asignación directa.
#   - El control de flujo es explícito: for/while para recorrer, if/elif/else
#     para decidir, y break/continue para cortar o saltar una vuelta.
#   - No se usan map, filter, reduce, lambda ni comprensiones de listas: cada
#     filtro o búsqueda es un ciclo con un acumulador o una variable "mejor".
#   - Costo visible del paradigma: sin funciones, algunos cálculos se repiten
#     (por ejemplo, el total con descuento o el criterio estilo/precio). Es un
#     punto de comparación con las versiones orientada a objetos y funcional.
#
# Etapa 1: carga del catálogo desde el CSV de exportación de Shopify.
# Etapa 2: reglas 1 a 4 (nivel, funda, sustitución por stock y mica).
# Etapa 3: reglas 5 a 8 (accesorios, descuento por pack, presupuesto y envío).
# Etapa 4: modo interactivo con revalidación después de cada cambio.
# Etapa 5: salida final con resumen, decisiones y enlace de carrito de Shopify.
#
# Uso:
#   python3 carrito_imperativo.py            -> arma tu carrito (modo cliente)
#   python3 carrito_imperativo.py --pruebas  -> ejecuta los casos de prueba

import csv
import os
import sys

# Los archivos de datos se buscan en la carpeta del script, así el programa
# funciona aunque se ejecute desde otra carpeta (por ejemplo, en Windows).
CARPETA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
RUTA_CSV = os.path.join(CARPETA_SCRIPT, "shielded_productos_shopify.csv")

# Etiquetas que pueden repetirse en un mismo producto (se guardan como lista)
CLAVES_MULTIPLES = ["uso", "conector"]

# Imperativo: estado global mutable. 'catalogo' empieza vacío y se llena con
# append dentro del ciclo de lectura; los contadores se reasignan (x = x + 1).
catalogo = []          # lista de variantes (cada una es un diccionario)
filas_leidas = 0
filas_descartadas = 0

# ------------------------------------------------------------------
# 1. Lectura del archivo
# ------------------------------------------------------------------
# Imperativo: el archivo se abre, se recorre y se cierra a mano (open/close),
# en ese orden. csv.reader solo separa las columnas respetando las comillas.
if not os.path.isfile(RUTA_CSV):
    print("No se encontró el catálogo:", RUTA_CSV)
    print("Deja shielded_productos_shopify.csv en la misma carpeta que este script.")
    sys.exit(1)
archivo = open(RUTA_CSV, "r", encoding="utf-8-sig", newline="")
lector = csv.reader(archivo)

# Encabezado -> índice de cada columna por nombre
encabezado = next(lector)
indice = {}
posicion = 0
# Imperativo: el diccionario 'indice' se construye con un ciclo y un contador
# manual ('posicion'), en vez de una comprensión o enumerate.
for nombre_columna in encabezado:
    indice[nombre_columna] = posicion
    posicion = posicion + 1

# Datos del producto actual: en el CSV de Shopify solo vienen en la
# primera fila de cada Handle, así que se recuerdan entre filas.
# Imperativo: variables de estado que "recuerdan" el producto actual entre
# una vuelta y la siguiente del ciclo. El resultado de cada fila depende de
# lo que se asignó en filas anteriores (efecto de estado, no función pura).
handle_actual = ""
titulo = ""
estado = ""
nombre_opcion1 = ""
nombre_opcion2 = ""
nombre_opcion3 = ""
etiquetas = []
datos_etiquetas = {}

# ------------------------------------------------------------------
# 2. Recorrido fila por fila
# ------------------------------------------------------------------
# Imperativo: un único recorrido secuencial del archivo. Cada vuelta decide con
# if/continue si la fila se descarta, y si no, arma un diccionario y lo agrega.
for fila in lector:
    filas_leidas = filas_leidas + 1

    handle = fila[indice["Handle"]]

    # ¿Empieza un producto nuevo? (fila con Title)
    if fila[indice["Title"]] != "":
        handle_actual = handle
        titulo = fila[indice["Title"]]
        estado = fila[indice["Status"]]
        nombre_opcion1 = fila[indice["Option1 Name"]]
        nombre_opcion2 = fila[indice["Option2 Name"]]
        nombre_opcion3 = fila[indice["Option3 Name"]]

        # Etiquetas: "coleccion:heavy-shield, nivel:3, uso:terreno, ..."
        etiquetas = []
        datos_etiquetas = {}
        for clave_multiple in CLAVES_MULTIPLES:
            datos_etiquetas[clave_multiple] = []

        texto_etiquetas = fila[indice["Tags"]]
        if texto_etiquetas != "":
            for etiqueta in texto_etiquetas.split(","):
                etiqueta = etiqueta.strip()
                if etiqueta == "":
                    continue
                etiquetas.append(etiqueta)
                if ":" in etiqueta:
                    partes = etiqueta.split(":", 1)
                    clave = partes[0].strip()
                    valor = partes[1].strip()
                    if clave in CLAVES_MULTIPLES:
                        datos_etiquetas[clave].append(valor)
                    else:
                        datos_etiquetas[clave] = valor

    # Seguridad: una fila de variante debe pertenecer al producto actual
    if handle != handle_actual:
        filas_descartadas = filas_descartadas + 1
        continue

    # Filas solo de imagen (sin opción ni precio)
    if fila[indice["Option1 Value"]] == "":
        filas_descartadas = filas_descartadas + 1
        continue

    # Solo productos activos y variantes con SKU
    sku = fila[indice["Variant SKU"]].strip()
    if estado != "active" or sku == "":
        filas_descartadas = filas_descartadas + 1
        continue

    # Repartir las opciones según su nombre
    modelo = None
    color = None
    conector = None
    # Imperativo: ciclo while con índice manual (i = 0 ... i = i + 1) para
    # repartir las opciones según su nombre.
    nombres_opciones = [nombre_opcion1, nombre_opcion2, nombre_opcion3]
    valores_opciones = [fila[indice["Option1 Value"]],
                        fila[indice["Option2 Value"]],
                        fila[indice["Option3 Value"]]]
    i = 0
    while i < 3:
        nombre = nombres_opciones[i]
        valor = valores_opciones[i]
        if valor != "":
            if nombre == "Modelo":
                modelo = valor
            elif nombre == "Color":
                color = valor
            elif nombre == "Conector":
                conector = valor
        i = i + 1

    # Si la variante no define conector, se usa el de las etiquetas
    if conector is None and len(datos_etiquetas["conector"]) > 0:
        conector = datos_etiquetas["conector"][0]

    # Nivel de protección (los accesorios no tienen nivel -> 0)
    nivel = 0
    if "nivel" in datos_etiquetas:
        nivel = int(datos_etiquetas["nivel"])

    # Precio y stock como enteros
    texto_precio = fila[indice["Variant Price"]]
    precio = 0
    if texto_precio != "":
        precio = int(float(texto_precio))

    texto_stock = fila[indice["Variant Inventory Qty"]]
    stock = 0
    if texto_stock != "":
        stock = int(texto_stock)

    # Copias de las listas para que cada variante tenga las suyas
    # Imperativo: copia explícita elemento por elemento para que cada variante
    # tenga su propia lista; si se compartiera, mutar una afectaría a todas.
    lista_usos = []
    for u in datos_etiquetas["uso"]:
        lista_usos.append(u)
    lista_etiquetas = []
    for e in etiquetas:
        lista_etiquetas.append(e)

    # Imperativo: el registro de la variante es un diccionario que se llena
    # campo por campo con asignaciones sucesivas.
    variante = {}
    variante["handle"] = handle_actual
    variante["producto"] = titulo
    variante["coleccion"] = datos_etiquetas.get("coleccion", "")
    variante["tipo"] = datos_etiquetas.get("tipo", "")
    variante["nivel_proteccion"] = nivel
    variante["estilo"] = datos_etiquetas.get("estilo", "")
    variante["uso"] = lista_usos
    variante["compatibilidad"] = datos_etiquetas.get("compat", "")
    variante["modelo"] = modelo
    variante["color"] = color
    variante["conector"] = conector
    variante["precio"] = precio
    variante["stock"] = stock
    variante["sku"] = sku
    variante["etiquetas"] = lista_etiquetas

    catalogo.append(variante)

archivo.close()


print("Catálogo:", len(catalogo), "variantes cargadas,",
      filas_descartadas, "filas descartadas de", filas_leidas)

# ------------------------------------------------------------------
# 2b. ID de variante de Shopify (para el enlace /cart/)
# El CSV de exportación no trae el ID de variante. Se leen desde
# shielded_variantes_ids.csv (columnas: sku,id_variante), que genera
# obtener_ids_variantes.py con la Admin API (permiso read_products).
# ------------------------------------------------------------------
URL_TIENDA = "https://shielded-z8bobsjr.myshopify.com"
RUTA_IDS_VARIANTES = os.path.join(CARPETA_SCRIPT, "shielded_variantes_ids.csv")

# Imperativo: el archivo de IDs es opcional. try/except asigna None si no
# existe, y un if decide si se recorre. La bandera 'primera_fila' es una
# variable de estado que cambia una sola vez para saltar el encabezado.
ids_variantes = {}       # SKU -> ID numérico de la variante
archivo_ids = None
try:
    archivo_ids = open(RUTA_IDS_VARIANTES, "r", encoding="utf-8-sig", newline="")
except FileNotFoundError:
    archivo_ids = None

if archivo_ids is not None:
    lector_ids = csv.reader(archivo_ids)
    primera_fila = True
    for fila in lector_ids:
        if primera_fila:             # encabezado
            primera_fila = False
            continue
        if len(fila) < 2:
            continue
        sku_fila = fila[0].strip()
        id_fila = fila[1].strip()
        if sku_fila != "" and id_fila.isdigit():
            ids_variantes[sku_fila] = id_fila
    archivo_ids.close()
    print("IDs de variante:", len(ids_variantes), "cargados desde", RUTA_IDS_VARIANTES)
else:
    print("IDs de variante: no se encontró", RUTA_IDS_VARIANTES, "(el enlace de carrito no estará disponible)")

# ------------------------------------------------------------------
# 3. Datos de referencia del carrito
# ------------------------------------------------------------------
# Imperativo: constantes en MAYÚSCULAS. Por convención no se reasignan; el
# resto de las variables del programa sí cambian durante la ejecución.
NIVEL_POR_USO = {"terreno": 3, "deporte": 3, "estudiante": 2, "diario": 1}
ESTILOS_VALIDOS = ["minimal", "rugged", "tech", "naturaleza", "gamer"]
NIVEL_MAXIMO = 3
PRESUPUESTO_MINIMO = 10000
HANDLE_MICA_PRINCIPAL = "mica-vidrio-templado-9h"
HANDLE_MICA_RESPALDO = "mica-privacidad"
HANDLE_PROTECTOR = "protector-camara"
HANDLE_CABLE = "cable-carga-1m"
HANDLE_CARGADOR_MAGSAFE = "cargador-magnetico-inalambrico"
HANDLE_CARGADOR_USBC = "cargador-25w-usb-c"
TIPOS_ACCESORIO = ["protector-cámara", "cable", "cargador", "grip", "correa"]
MODELOS_LIGHTNING = ["iPhone 13"]       # el resto de los modelos usa USB-C
PORCENTAJE_DESCUENTO_PACK = 10
UMBRAL_ENVIO_GRATIS = 25000
MARGEN_SUGERENCIA_ENVIO = 3000

# Modelos que existen en el catálogo, y cuáles tienen MagSafe (los iPhone)
# Imperativo: lista sin repetidos construida con un ciclo y la condición
# 'not in' (lo que en otro paradigma haría un set o un filter).
modelos_catalogo = []
modelos_magsafe = []
for v in catalogo:
    if v["modelo"] is not None and v["modelo"] not in modelos_catalogo:
        modelos_catalogo.append(v["modelo"])
        if v["modelo"].startswith("iPhone"):
            modelos_magsafe.append(v["modelo"])

# ------------------------------------------------------------------
# 4. Casos de prueba
# ------------------------------------------------------------------
# "ajustes_stock" simula un estado de inventario distinto al del CSV
# (SKU -> stock). Se aplica solo durante el caso y luego se restaura.
# Resultado esperado de cada caso:
#   "esperado"            SKU del carrito, en orden (None = entrada inválida)
#   "total_esperado"      total final con descuento
#   "alcanza_esperado"    si el presupuesto alcanza (regla 7)
#   "sugerencia_esperada" SKU sugerido para el envío gratis (regla 8) o None
# Imperativo: los casos de prueba son datos (lista de diccionarios), no
# funciones. El mismo bloque de código del ciclo principal los procesa uno
# por uno, igual que procesaría a un cliente real.
casos_prueba = [
    {"nombre": "Ejemplo de la propuesta (navy con 2 unidades)",
     "modelo": "iPhone 18 Pro", "presupuesto": 35000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {"SH-HVM-IP18P-NAV": 2},
     "esperado": ["SH-HVM-IP18P-NAV", "SH-MIC-IP18P", "SH-PCA-IP18P", "SH-CAB-C"],
     "total_esperado": 32364, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Mismo cliente con el stock real del CSV",
     "modelo": "iPhone 18 Pro", "presupuesto": 35000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {},
     "esperado": ["SH-HVG-IP18P-NEG", "SH-MIC-IP18P", "SH-PCA-IP18P", "SH-CAB-C"],
     "total_esperado": 34164, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Sin funda del estilo y Mica 9H agotada",
     "modelo": "Redmi 14C", "presupuesto": 30000, "uso": "deporte",
     "estilo": "naturaleza", "ajustes_stock": {},
     "esperado": ["SH-HVC-RM14C-TRA", "SH-MPR-RM14C", "SH-PCA-RM14C"],
     "total_esperado": 25173, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Funda del estilo agotada -> otra del mismo nivel",
     "modelo": "Redmi 14C", "presupuesto": 30000, "uso": "estudiante",
     "estilo": "naturaleza", "ajustes_stock": {},
     "esperado": ["SH-CSN-RM14C", "SH-MPR-RM14C", "SH-PCA-RM14C"],
     "total_esperado": 26973, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Nivel 1 completo agotado -> nivel superior",
     "modelo": "Galaxy A06", "presupuesto": 30000, "uso": "diario",
     "estilo": "minimal",
     "ajustes_stock": {"SH-LSC-GA06-TRA": 0, "SH-LSS-GA06-NEG": 0,
                       "SH-LSS-GA06-NAV": 0, "SH-LSS-GA06-BLA": 0,
                       "SH-LSS-GA06-CEL": 0},
     "esperado": ["SH-CSN-GA06", "SH-MIC-GA06", "SH-PCA-GA06"],
     "total_esperado": 25173, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "iPhone 13: cable Lightning",
     "modelo": "iPhone 13", "presupuesto": 26000, "uso": "diario",
     "estilo": "", "ajustes_stock": {},
     "esperado": ["SH-LSC-IP13-TRA", "SH-MIC-IP13", "SH-PCA-IP13", "SH-CAB-L"],
     "total_esperado": 25164, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Funda + mica superan el presupuesto -> funda más barata",
     "modelo": "iPhone 16", "presupuesto": 21000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {},
     "esperado": ["SH-HVC-IP16-TRA", "SH-MIC-IP16"],
     "total_esperado": 20980, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Presupuesto insuficiente -> informar mínimo",
     "modelo": "iPhone 16", "presupuesto": 15000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {},
     "esperado": ["SH-HVC-IP16-TRA", "SH-MIC-IP16"],
     "total_esperado": 20980, "alcanza_esperado": False, "sugerencia_esperada": None},
    {"nombre": "Cerca del envío gratis -> sugerir accesorio",
     "modelo": "Galaxy S26 Ultra", "presupuesto": 27000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {},
     "esperado": ["SH-HVM-GS26U-NEG", "SH-MIC-GS26U"],
     "total_esperado": 23980, "alcanza_esperado": True, "sugerencia_esperada": "SH-GRP-NEG"},
    {"nombre": "Entrada inválida",
     "modelo": "iPhone 12", "presupuesto": 5000, "uso": "oficina",
     "estilo": "retro", "ajustes_stock": {},
     "esperado": None},
    {"nombre": "iPhone 13 estudiante gamer: nivel 2 con cable Lightning",
     "modelo": "iPhone 13", "presupuesto": 32000, "uso": "estudiante",
     "estilo": "gamer", "ajustes_stock": {},
     "esperado": ["SH-CSN-IP13", "SH-MIC-IP13", "SH-PCA-IP13", "SH-CAB-L"],
     "total_esperado": 31464, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Presupuesto insuficiente con la funda más barata del nivel",
     "modelo": "Galaxy A06", "presupuesto": 12000, "uso": "diario",
     "estilo": "", "ajustes_stock": {},
     "esperado": ["SH-LSC-GA06-TRA", "SH-MIC-GA06"],
     "total_esperado": 15980, "alcanza_esperado": False, "sugerencia_esperada": None},
    {"nombre": "Sugerencia de envío gratis con descuento de pack activo",
     "modelo": "Galaxy A16", "presupuesto": 29000, "uso": "terreno",
     "estilo": "minimal", "ajustes_stock": {},
     "esperado": ["SH-HVC-GA16-TRA", "SH-MIC-GA16", "SH-PCA-GA16"],
     "total_esperado": 23373, "alcanza_esperado": True, "sugerencia_esperada": "SH-GRP-NEG"},

    # --- Casos del modo interactivo --------------------------------
    # "acciones" son las líneas que escribiría el usuario en el menú.
    # Lo esperado es el carrito FINAL. Un cambio aplicado anula la sugerencia de la regla 8.
    {"nombre": "Interactivo: quitar la mica rompe la regla 4 y elimina el descuento",
     "modelo": "iPhone 18 Pro", "presupuesto": 35000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {"SH-HVM-IP18P-NAV": 2},
     "interactivo": True, "acciones": ["2", "2", "6"],
     "esperado": ["SH-HVM-IP18P-NAV", "SH-PCA-IP18P", "SH-CAB-C"],
     "total_esperado": 29970, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Interactivo: cargador rechazado por presupuesto, grip aceptado",
     "modelo": "Galaxy S26 Ultra", "presupuesto": 27000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {},
     "interactivo": True, "acciones": ["5", "1", "5", "3", "6"],
     "esperado": ["SH-HVM-GS26U-NEG", "SH-MIC-GS26U", "SH-GRP-NEG"],
     "total_esperado": 26973, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Interactivo: cambiar el color de la funda",
     "modelo": "iPhone 18 Pro", "presupuesto": 35000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {},
     "interactivo": True, "acciones": ["3", "1", "1", "6"],
     "esperado": ["SH-HVG-IP18P-STL", "SH-MIC-IP18P", "SH-PCA-IP18P", "SH-CAB-C"],
     "total_esperado": 34164, "alcanza_esperado": True, "sugerencia_esperada": None},
    {"nombre": "Interactivo: opción inválida y funda de nivel menor al requerido",
     "modelo": "iPhone 18 Pro", "presupuesto": 35000, "uso": "terreno",
     "estilo": "rugged", "ajustes_stock": {"SH-HVM-IP18P-NAV": 2},
     "interactivo": True, "acciones": ["9", "4", "7", "6"],
     "esperado": ["SH-LSC-IP18P-TRA", "SH-MIC-IP18P", "SH-PCA-IP18P", "SH-CAB-C"],
     "total_esperado": 25164, "alcanza_esperado": True, "sugerencia_esperada": None},
]

# ------------------------------------------------------------------
# 5. Selección de modo: casos de prueba o cliente real
# ------------------------------------------------------------------
# Imperativo: una bandera booleana decide, con if/else, qué lista de casos
# recorre el programa. En modo cliente, cada dato se pide con un while que
# se repite hasta que la variable queda con un valor válido.
modo_pruebas = False
if len(sys.argv) > 1 and sys.argv[1] == "--pruebas":
    modo_pruebas = True

if modo_pruebas:
    casos_a_ejecutar = casos_prueba
else:
    print("\nShielded from Day One - protege tu celular nuevo desde el primer día")
    print("\nModelos disponibles:")
    numero_modelo = 1
    for m in modelos_catalogo:
        print("  " + str(numero_modelo) + ")", m)
        numero_modelo = numero_modelo + 1

    try:
        modelo_ingresado = None
        while modelo_ingresado is None:
            texto = input("Modelo de tu celular (número o nombre): ").strip()
            if texto.isdigit() and 1 <= int(texto) <= len(modelos_catalogo):
                modelo_ingresado = modelos_catalogo[int(texto) - 1]
            else:
                for m in modelos_catalogo:
                    if m.lower() == texto.lower():
                        modelo_ingresado = m
            if modelo_ingresado is None:
                print("  Modelo no válido.")

        presupuesto_ingresado = 0
        while presupuesto_ingresado <= PRESUPUESTO_MINIMO:
            texto = input("Presupuesto máximo en CLP (mayor que $" + str(PRESUPUESTO_MINIMO) + "): ")
            texto = texto.replace("$", "").replace(".", "").strip()
            if texto.isdigit():
                presupuesto_ingresado = int(texto)
            if presupuesto_ingresado <= PRESUPUESTO_MINIMO:
                print("  Presupuesto no válido.")
                presupuesto_ingresado = 0

        uso_ingresado = ""
        while uso_ingresado not in NIVEL_POR_USO:
            uso_ingresado = input("Tipo de uso (diario, estudiante, terreno, deporte): ").strip().lower()
            if uso_ingresado not in NIVEL_POR_USO:
                print("  Uso no válido.")

        estilo_ingresado = None
        while estilo_ingresado is None:
            texto = input("Estilo preferido (minimal, rugged, tech, naturaleza, gamer; Enter = ninguno): ")
            texto = texto.strip().lower()
            if texto == "" or texto in ESTILOS_VALIDOS:
                estilo_ingresado = texto
            else:
                print("  Estilo no válido.")
    except (EOFError, KeyboardInterrupt):
        print("\nEntrada terminada.")
        sys.exit(0)

    casos_a_ejecutar = [{"nombre": "Tu carrito Shielded from Day One",
                         "modelo": modelo_ingresado, "presupuesto": presupuesto_ingresado,
                         "uso": uso_ingresado, "estilo": estilo_ingresado,
                         "ajustes_stock": {}, "interactivo": True, "acciones": None,
                         "verificar": False}]

casos_ok = 0
casos_falla = 0

# Imperativo: ciclo principal. Todo el carrito (validación, reglas 1 a 8,
# modo interactivo y salida) es el cuerpo de este for, escrito en el orden
# en que se ejecuta. Al inicio de cada vuelta se reinician las variables
# del caso (carrito, decisiones, reemplazos) reasignándolas.
for caso in casos_a_ejecutar:
    print("\n" + "=" * 70)
    print("CASO:", caso["nombre"])
    print("=" * 70)

    modelo_cliente = caso["modelo"]
    presupuesto = caso["presupuesto"]
    uso_cliente = caso["uso"].strip().lower()
    estilo_cliente = caso["estilo"].strip().lower()
    print("Entrada:", modelo_cliente, "| presupuesto $" + str(presupuesto),
          "| uso", uso_cliente, "| estilo", estilo_cliente or "(sin preferencia)")

    # --- Validación de la entrada ---------------------------------
    # Imperativo: los errores se acumulan en una lista con append. Si hay
    # alguno, 'continue' salta al siguiente caso sin ejecutar las reglas.
    errores = []
    if modelo_cliente not in modelos_catalogo:
        errores.append("El modelo '" + modelo_cliente + "' no está en el catálogo.")
    if presupuesto <= PRESUPUESTO_MINIMO:
        errores.append("El presupuesto debe ser mayor que $" + str(PRESUPUESTO_MINIMO) + ".")
    if uso_cliente not in NIVEL_POR_USO:
        errores.append("Uso '" + uso_cliente + "' no válido (diario, estudiante, terreno o deporte).")
    if estilo_cliente != "" and estilo_cliente not in ESTILOS_VALIDOS:
        errores.append("Estilo '" + estilo_cliente + "' no válido.")

    if len(errores) > 0:
        print("Entrada rechazada:")
        for error in errores:
            print("  -", error)
        if not caso.get("verificar", True):
            continue
        if caso["esperado"] is None:
            print("RESULTADO: OK (se esperaba rechazo)")
            casos_ok = casos_ok + 1
        else:
            print("RESULTADO: FALLA (no se esperaba rechazo)")
            casos_falla = casos_falla + 1
        continue

    carrito = []       # elementos: {"variante", "cantidad", "rol"}
    decisiones = []    # explicación de cada paso
    reemplazos = []    # {"regla", "original", "reemplazo", "motivo"}

    # --- Simulación de inventario (solo para el caso) --------------
    # Imperativo: la simulación MUTA el catálogo en memoria (v["stock"] = ...) y
    # guarda el valor anterior en 'stock_original' para restaurarlo al final.
    # Es un efecto secundario controlado, típico del estilo imperativo.
    stock_original = {}
    for v in catalogo:
        if v["sku"] in caso["ajustes_stock"]:
            stock_original[v["sku"]] = v["stock"]
            v["stock"] = caso["ajustes_stock"][v["sku"]]
            decisiones.append("Simulación: stock de " + v["sku"] + " = " + str(v["stock"]))

    # --- Compatibilidad: variantes que sirven para el modelo --------
    if modelo_cliente in MODELOS_LIGHTNING:
        conector_cliente = "lightning"
    else:
        conector_cliente = "usb-c"

    # Imperativo: filtro escrito como ciclo + bandera 'es_compatible' + append.
    # Es el equivalente de filter(), pero con cada condición a la vista.
    compatibles = []
    for v in catalogo:
        es_compatible = False
        if v["tipo"] == "cable":
            # "USB-C a Lightning": el extremo que va al celular es el último
            partes_conector = v["conector"].split(" a ")
            extremo_celular = partes_conector[len(partes_conector) - 1].strip().lower()
            if extremo_celular == conector_cliente:
                es_compatible = True
        elif v["modelo"] is not None:
            if v["modelo"] == modelo_cliente:
                es_compatible = True
        elif v["compatibilidad"] == "magsafe":
            if modelo_cliente in modelos_magsafe:
                es_compatible = True
        else:
            es_compatible = True        # universal
        if es_compatible:
            compatibles.append(v)

    fundas_compatibles = []
    for v in compatibles:
        if v["tipo"] == "funda":
            fundas_compatibles.append(v)

    # ==============================================================
    # REGLA 1: nivel de protección según el uso
    # ==============================================================
    # Imperativo: la regla se resuelve con una consulta al diccionario y se
    # deja registro en la lista 'decisiones' (estado que crece con append).
    nivel_requerido = NIVEL_POR_USO[uso_cliente]
    decisiones.append("Regla 1: uso '" + uso_cliente + "' -> nivel " + str(nivel_requerido))

    # ==============================================================
    # REGLA 2: funda del nivel requerido (estilo preferido, luego precio)
    # Se elige la funda ideal; la regla 3 se encarga de que tenga stock.
    # ==============================================================
    # Imperativo: búsqueda del mejor elemento con variables "mejor hasta ahora"
    # (funda_elegida, elegida_coincide) que se reemplazan dentro del ciclo cuando
    # aparece una candidata mejor. Equivale a min() con una clave compuesta.
    funda_elegida = None
    elegida_coincide = False
    for v in fundas_compatibles:
        if v["nivel_proteccion"] != nivel_requerido:
            continue
        coincide = estilo_cliente != "" and v["estilo"] == estilo_cliente
        if funda_elegida is None:
            es_mejor = True
        elif coincide and not elegida_coincide:
            es_mejor = True
        elif coincide == elegida_coincide and v["precio"] < funda_elegida["precio"]:
            es_mejor = True
        else:
            es_mejor = False
        if es_mejor:
            funda_elegida = v
            elegida_coincide = coincide

    if funda_elegida is None:
        decisiones.append("Regla 2: no hay fundas nivel " + str(nivel_requerido)
                          + " para " + modelo_cliente)
    else:
        texto = "Regla 2: " + funda_elegida["producto"] + " ("
        if funda_elegida["color"] is not None:
            texto = texto + funda_elegida["color"] + ", "
        texto = texto + "$" + str(funda_elegida["precio"]) + ")"
        if elegida_coincide:
            texto = texto + ", la más barata del estilo " + estilo_cliente
        elif estilo_cliente != "":
            texto = texto + ", no hay estilo " + estilo_cliente + " en el nivel; se toma la más barata"
        else:
            texto = texto + ", la más barata del nivel"
        decisiones.append(texto)

    # ==============================================================
    # REGLA 3: sustitución por stock
    # ==============================================================
    # Imperativo: la cadena de sustitución es una secuencia de pasos que se
    # ejecutan solo mientras 'funda_final' siga en None. Cada paso puede
    # asignarla, y los siguientes ven ese cambio y ya no actúan.
    funda_final = None
    if funda_elegida is not None and funda_elegida["stock"] > 0:
        funda_final = funda_elegida
        decisiones.append("Regla 3: la funda elegida tiene stock (" + str(funda_elegida["stock"]) + "), sin reemplazo")

    # Paso 3.1: otro color del mismo producto (el de mayor stock)
    if funda_final is None and funda_elegida is not None:
        for v in fundas_compatibles:
            if v["handle"] == funda_elegida["handle"] and v["sku"] != funda_elegida["sku"] and v["stock"] > 0:
                if funda_final is None or v["stock"] > funda_final["stock"]:
                    funda_final = v
        if funda_final is not None:
            reemplazos.append({"regla": 3, "original": funda_elegida, "reemplazo": funda_final,
                               "motivo": "color " + str(funda_elegida["color"]) + " agotado; se usa "
                                         + str(funda_final["color"]) + " (quedan " + str(funda_final["stock"]) + ")"})

    # Pasos 3.2 y 3.3: otra funda del mismo nivel y luego niveles superiores
    # Imperativo: el while recorre los niveles con un contador ('nivel_busqueda')
    # y repite el criterio estilo/precio de la regla 2. Sin funciones, el
    # criterio se vuelve a escribir en vez de reutilizarse.
    if funda_final is None:
        nivel_busqueda = nivel_requerido
        while funda_final is None and nivel_busqueda <= NIVEL_MAXIMO:
            mejor_coincide = False
            for v in fundas_compatibles:
                if v["nivel_proteccion"] != nivel_busqueda or v["stock"] <= 0:
                    continue
                if funda_elegida is not None and v["handle"] == funda_elegida["handle"]:
                    continue     # ese producto ya se revisó en el paso 3.1
                coincide = estilo_cliente != "" and v["estilo"] == estilo_cliente
                if funda_final is None:
                    es_mejor = True
                elif coincide and not mejor_coincide:
                    es_mejor = True
                elif coincide == mejor_coincide and v["precio"] < funda_final["precio"]:
                    es_mejor = True
                else:
                    es_mejor = False
                if es_mejor:
                    funda_final = v
                    mejor_coincide = coincide
            if funda_final is None:
                nivel_busqueda = nivel_busqueda + 1

        if funda_final is not None:
            if funda_elegida is None:
                motivo = "no hay fundas nivel " + str(nivel_requerido) + " para el modelo"
            elif funda_final["nivel_proteccion"] == nivel_requerido:
                motivo = funda_elegida["producto"] + " agotada en todos sus colores; se cambia por otra funda nivel " \
                         + str(nivel_requerido)
            else:
                motivo = "no quedan fundas nivel " + str(nivel_requerido) + " con stock; se sube a nivel " \
                         + str(funda_final["nivel_proteccion"])
            if mejor_coincide:
                motivo = motivo + " (mismo estilo " + estilo_cliente + ")"
            reemplazos.append({"regla": 3, "original": funda_elegida, "reemplazo": funda_final,
                               "motivo": motivo})
        else:
            decisiones.append("Regla 3: no hay ninguna funda con stock de nivel "
                              + str(nivel_requerido) + " o superior para " + modelo_cliente)

    if funda_final is not None:
        carrito.append({"variante": funda_final, "cantidad": 1, "rol": "funda"})

    # ==============================================================
    # REGLA 4: mica obligatoria (9H y, si está agotada, Privacidad)
    # ==============================================================
    # Imperativo: un ciclo busca las dos micas y una cadena if/elif/else decide
    # cuál entra al carrito (append) o si se registra la falta.
    mica_principal = None
    mica_respaldo = None
    for v in compatibles:
        if v["handle"] == HANDLE_MICA_PRINCIPAL:
            mica_principal = v
        elif v["handle"] == HANDLE_MICA_RESPALDO:
            mica_respaldo = v

    if mica_principal is not None and mica_principal["stock"] > 0:
        carrito.append({"variante": mica_principal, "cantidad": 1, "rol": "mica"})
        decisiones.append("Regla 4: " + mica_principal["producto"] + " con stock ("
                          + str(mica_principal["stock"]) + ")")
    elif mica_respaldo is not None and mica_respaldo["stock"] > 0:
        carrito.append({"variante": mica_respaldo, "cantidad": 1, "rol": "mica"})
        if mica_principal is None:
            motivo = "la Mica Vidrio Templado 9H no existe para " + modelo_cliente
        else:
            motivo = "Mica Vidrio Templado 9H agotada; se ofrece la Mica Privacidad"
        reemplazos.append({"regla": 4, "original": mica_principal, "reemplazo": mica_respaldo,
                           "motivo": motivo})
    else:
        decisiones.append("Regla 4: no hay mica con stock para " + modelo_cliente)

    # --- Estado del carrito después de las reglas 1 a 4 --------------
    # Imperativo: el estado agregado del carrito (banderas y subtotal) se calcula
    # con un acumulador. Las reglas 5 a 8 actualizan estas mismas variables.
    tiene_funda = False
    tiene_mica = False
    cantidad_accesorios = 0
    subtotal = 0
    for item in carrito:
        subtotal = subtotal + item["variante"]["precio"] * item["cantidad"]
        if item["rol"] == "funda":
            tiene_funda = True
        elif item["rol"] == "mica":
            tiene_mica = True

    # ==============================================================
    # REGLA 5: accesorios por prioridad mientras quepan en el presupuesto
    # Para saber si "cabe" se usa el total que quedaría con el descuento
    # por pack, porque el presupuesto se compara con el total descontado.
    # ==============================================================
    if modelo_cliente in modelos_magsafe:
        handle_cargador = HANDLE_CARGADOR_MAGSAFE
    else:
        handle_cargador = HANDLE_CARGADOR_USBC
    prioridad_accesorios = [HANDLE_PROTECTOR, HANDLE_CABLE, handle_cargador]

    # Imperativo: la prioridad es el orden de la lista. El contador 'prioridad'
    # se incrementa a mano. Antes de agregar cada accesorio se calcula el total
    # proyectado y, si cabe, se muta el estado (append, subtotal, contador).
    prioridad = 0
    for handle_buscado in prioridad_accesorios:
        prioridad = prioridad + 1
        accesorio = None
        for v in compatibles:      # ya filtrado por modelo, MagSafe y conector
            if v["handle"] == handle_buscado:
                accesorio = v
                break

        if accesorio is None:
            decisiones.append("Regla 5: no hay " + handle_buscado + " compatible con " + modelo_cliente)
            continue

        nombre_accesorio = accesorio["producto"]
        if accesorio["conector"] is not None and accesorio["tipo"] == "cable":
            nombre_accesorio = nombre_accesorio + ", " + accesorio["conector"]

        if accesorio["stock"] <= 0:
            decisiones.append("Regla 5: " + nombre_accesorio + " agotado, se omite")
            continue

        nuevo_subtotal = subtotal + accesorio["precio"]
        nuevo_total = nuevo_subtotal
        if tiene_funda and tiene_mica:      # con este accesorio ya habría pack
            nuevo_total = nuevo_subtotal - nuevo_subtotal * PORCENTAJE_DESCUENTO_PACK // 100

        if nuevo_total <= presupuesto:
            carrito.append({"variante": accesorio, "cantidad": 1, "rol": "accesorio",
                            "prioridad": prioridad})
            subtotal = nuevo_subtotal
            cantidad_accesorios = cantidad_accesorios + 1
            decisiones.append("Regla 5: se agrega " + nombre_accesorio + " ($" + str(accesorio["precio"])
                              + "), total con descuento $" + str(nuevo_total))
        else:
            decisiones.append("Regla 5: " + nombre_accesorio + " ($" + str(accesorio["precio"])
                              + ") se descarta: el total sería $" + str(nuevo_total)
                              + " y supera el presupuesto")

    # ==============================================================
    # REGLA 6: descuento por pack (funda + mica + al menos un accesorio)
    # ==============================================================
    # Imperativo: el descuento es una variable que parte en 0 y se reasigna solo
    # si se cumple la condición del pack; luego 'total' se calcula a partir de ella.
    descuento = 0
    if tiene_funda and tiene_mica and cantidad_accesorios >= 1:
        descuento = subtotal * PORCENTAJE_DESCUENTO_PACK // 100
        decisiones.append("Regla 6: funda + mica + " + str(cantidad_accesorios) + " accesorio(s) -> "
                          + str(PORCENTAJE_DESCUENTO_PACK) + "% de descuento (-$" + str(descuento) + ")")
    else:
        decisiones.append("Regla 6: el carrito no forma un pack, sin descuento")
    total = subtotal - descuento

    # ==============================================================
    # REGLA 7: tope de presupuesto
    # ==============================================================
    # Imperativo: la regla 7 corrige el estado en el lugar. El while quita
    # accesorios con pop() mientras el total supere el presupuesto, y después
    # de cada quita se recalculan subtotal, descuento y total a mano.
    presupuesto_alcanza = True

    # Paso 7.1: quitar accesorios desde el de menor prioridad
    while total > presupuesto and cantidad_accesorios > 0:
        indice_quitar = -1
        mayor_prioridad = 0
        i = 0
        while i < len(carrito):
            if carrito[i]["rol"] == "accesorio" and carrito[i]["prioridad"] > mayor_prioridad:
                mayor_prioridad = carrito[i]["prioridad"]
                indice_quitar = i
            i = i + 1
        quitado = carrito.pop(indice_quitar)
        subtotal = subtotal - quitado["variante"]["precio"] * quitado["cantidad"]
        cantidad_accesorios = cantidad_accesorios - 1
        descuento = 0
        if tiene_funda and tiene_mica and cantidad_accesorios >= 1:
            descuento = subtotal * PORCENTAJE_DESCUENTO_PACK // 100
        total = subtotal - descuento
        decisiones.append("Regla 7: se quita " + quitado["variante"]["producto"]
                          + " por exceder el presupuesto; total $" + str(total))

    # Paso 7.2: si funda + mica solas superan el presupuesto, funda más barata del nivel
    if total > presupuesto and tiene_funda:
        indice_funda = -1
        i = 0
        while i < len(carrito):
            if carrito[i]["rol"] == "funda":
                indice_funda = i
            i = i + 1
        funda_actual = carrito[indice_funda]["variante"]

        funda_barata = None
        for v in fundas_compatibles:
            if v["nivel_proteccion"] != funda_actual["nivel_proteccion"] or v["stock"] <= 0:
                continue
            if funda_barata is None or v["precio"] < funda_barata["precio"]:
                funda_barata = v

        if funda_barata is not None and funda_barata["precio"] < funda_actual["precio"]:
            carrito[indice_funda]["variante"] = funda_barata
            subtotal = subtotal - funda_actual["precio"] + funda_barata["precio"]
            descuento = 0
            if tiene_funda and tiene_mica and cantidad_accesorios >= 1:
                descuento = subtotal * PORCENTAJE_DESCUENTO_PACK // 100
            total = subtotal - descuento
            reemplazos.append({"regla": 7, "original": funda_actual, "reemplazo": funda_barata,
                               "motivo": "funda + mica superan el presupuesto; se cambia a la funda más barata"
                                         + " del nivel " + str(funda_actual["nivel_proteccion"])
                                         + " (total $" + str(total) + ")"})
        else:
            decisiones.append("Regla 7: " + funda_actual["producto"] + " ya es la funda más barata del nivel "
                              + str(funda_actual["nivel_proteccion"]) + " con stock; no hay cambio posible")

    # Paso 7.3: si aun así no alcanza, informar el presupuesto mínimo
    if total > presupuesto:
        presupuesto_alcanza = False
        decisiones.append("Regla 7: el presupuesto no alcanza; se necesitan al menos $" + str(total)
                          + " (faltan $" + str(total - presupuesto) + ")")
    else:
        decisiones.append("Regla 7: el total $" + str(total) + " cabe en el presupuesto de $"
                          + str(presupuesto))

    # ==============================================================
    # REGLA 8: envío gratis
    # ==============================================================
    # Imperativo: la sugerencia es otra búsqueda del mínimo con una variable
    # 'sugerencia' que se reemplaza en el ciclo. Solo se informa: el carrito
    # no se modifica en esta regla.
    envio_gratis = total >= UMBRAL_ENVIO_GRATIS
    sugerencia = None
    total_con_sugerencia = 0
    falta_envio = UMBRAL_ENVIO_GRATIS - total

    if envio_gratis:
        decisiones.append("Regla 8: el total supera $" + str(UMBRAL_ENVIO_GRATIS) + " -> envío gratis")
    elif falta_envio < MARGEN_SUGERENCIA_ENVIO:
        skus_en_carrito = []
        for item in carrito:
            skus_en_carrito.append(item["variante"]["sku"])

        for v in compatibles:
            if v["tipo"] not in TIPOS_ACCESORIO or v["stock"] <= 0 or v["sku"] in skus_en_carrito:
                continue
            nuevo_subtotal = subtotal + v["precio"]
            nuevo_total = nuevo_subtotal
            if tiene_funda and tiene_mica:
                nuevo_total = nuevo_subtotal - nuevo_subtotal * PORCENTAJE_DESCUENTO_PACK // 100
            if nuevo_total < UMBRAL_ENVIO_GRATIS or nuevo_total > presupuesto:
                continue
            if sugerencia is None or v["precio"] < sugerencia["precio"]:
                sugerencia = v
                total_con_sugerencia = nuevo_total

        if sugerencia is not None:
            texto_color = ""
            if sugerencia["color"] is not None:
                texto_color = " " + sugerencia["color"]
            decisiones.append("Regla 8: faltan $" + str(falta_envio) + " para el envío gratis; se sugiere "
                              + sugerencia["producto"] + texto_color + " ($" + str(sugerencia["precio"])
                              + "), el total quedaría en $" + str(total_con_sugerencia))
        else:
            decisiones.append("Regla 8: faltan $" + str(falta_envio)
                              + " para el envío gratis, pero ningún accesorio lo alcanza dentro del presupuesto")
    else:
        decisiones.append("Regla 8: faltan $" + str(falta_envio) + " para el envío gratis (más de $"
                          + str(MARGEN_SUGERENCIA_ENVIO) + "), no se sugiere accesorio")

    # Imperativo: contador que el modo interactivo incrementa con cada cambio.
    cambios_aplicados = 0

    # ==============================================================
    # 6. MODO INTERACTIVO
    # Máquina de estados: se lee UNA línea por vuelta y "estado_menu"
    # indica qué significa (opción del menú o número de un listado).
    # ==============================================================
    # Imperativo: el modo interactivo es una máquina de estados. La variable
    # 'estado_menu' guarda en qué paso está el usuario, y el while lee UNA línea
    # por vuelta y la interpreta según ese estado. Así no hacen falta funciones
    # para cada submenú: el flujo completo está en un solo ciclo.
    if caso.get("interactivo", False):
        skus_compatibles = []
        for v in compatibles:
            skus_compatibles.append(v["sku"])

        acciones = caso["acciones"]     # None = se lee desde el teclado
        indice_accion = 0
        estado_menu = "menu"
        opciones = []                   # variantes que se pueden elegir en el listado actual
        indice_item_color = -1
        cambios_aplicados = 0
        terminar = False

        print("\n" + "-" * 70)
        print("MODO INTERACTIVO: revisa y ajusta tu carrito")
        print("-" * 70)
        print("Propuesta automática:")
        for item in carrito:
            v = item["variante"]
            texto_detalle = ""
            if v["color"] is not None:
                texto_detalle = " · " + v["color"]
            if v["tipo"] == "cable":
                texto_detalle = " · " + v["conector"]
            print("  [" + item["rol"] + "]", v["producto"] + texto_detalle, "| $" + str(v["precio"]))
        print("  Total $" + str(total), "(descuento -$" + str(descuento) + ")",
              "| presupuesto $" + str(presupuesto))
        if sugerencia is not None:
            print("  Sugerencia: agrega", sugerencia["producto"], "y el envío queda gratis")

        while not terminar:
            if estado_menu == "menu":
                print("\n¿Qué quieres hacer?")
                print("  1) Ver carrito")
                print("  2) Quitar un producto")
                print("  3) Cambiar el color de un producto")
                print("  4) Cambiar la funda")
                print("  5) Agregar un accesorio o mica")
                print("  6) Finalizar")

            # --- Lectura de una línea (guion de prueba o teclado) ---
            # Imperativo: la misma variable 'entrada' se asigna desde el guion de prueba
            # (con un índice que avanza) o desde el teclado. El resto del ciclo no
            # distingue de dónde vino.
            if acciones is not None:
                if indice_accion < len(acciones):
                    entrada = acciones[indice_accion]
                    indice_accion = indice_accion + 1
                elif estado_menu == "menu":
                    entrada = "6"
                else:
                    entrada = "0"
                print("> " + entrada)
            else:
                try:
                    entrada = input("> ")
                except (EOFError, KeyboardInterrupt):
                    if estado_menu == "menu":
                        entrada = "6"
                    else:
                        entrada = "0"
            entrada = entrada.strip().lower()

            # Copia de trabajo: los cambios se prueban aquí antes de aplicarse
            # Imperativo: como las listas y diccionarios son mutables, se hace una copia
            # explícita del carrito. Los cambios se prueban sobre la copia y solo se
            # asignan a 'carrito' si pasan la revalidación.
            carrito_trabajo = []
            for item in carrito:
                copia = {}
                for clave in item:
                    copia[clave] = item[clave]
                carrito_trabajo.append(copia)
            hay_cambio = False
            cambio_es_quitar = False
            descripcion_cambio = ""

            skus_en_carrito = []
            mica_en_carrito = False
            for item in carrito:
                skus_en_carrito.append(item["variante"]["sku"])
                if item["rol"] == "mica":
                    mica_en_carrito = True

            # Imperativo: despacho con if/elif según la opción. Cada rama modifica
            # 'carrito_trabajo' o cambia 'estado_menu' para la siguiente vuelta.
            if estado_menu == "menu":
                # Las opciones 1, 2 y 3 muestran el carrito numerado
                if entrada == "1" or entrada == "2" or entrada == "3":
                    if len(carrito) == 0:
                        print("El carrito está vacío.")
                    numero = 1
                    for item in carrito:
                        v = item["variante"]
                        texto_detalle = ""
                        if v["color"] is not None:
                            texto_detalle = " · " + v["color"]
                        if v["tipo"] == "cable":
                            texto_detalle = " · " + v["conector"]
                        print("  " + str(numero) + ") [" + item["rol"] + "]", v["producto"] + texto_detalle,
                              "| $" + str(v["precio"]), "| stock", v["stock"])
                        numero = numero + 1

                if entrada == "1":
                    print("  Subtotal $" + str(subtotal), "| descuento -$" + str(descuento),
                          "| total $" + str(total), "| presupuesto $" + str(presupuesto))
                elif entrada == "2":
                    if len(carrito) > 0:
                        print("¿Qué producto quitas? (número, 0 = volver)")
                        estado_menu = "quitar"
                elif entrada == "3":
                    if len(carrito) > 0:
                        print("¿A qué producto le cambias el color? (número, 0 = volver)")
                        estado_menu = "color_item"
                elif entrada == "4":
                    opciones = []
                    for v in fundas_compatibles:
                        if v["stock"] > 0 and v["sku"] not in skus_en_carrito:
                            opciones.append(v)
                    print("Fundas disponibles para " + modelo_cliente + " (nivel recomendado: "
                          + str(nivel_requerido) + "):")
                    numero = 1
                    for v in opciones:
                        texto_detalle = ""
                        if v["color"] is not None:
                            texto_detalle = " · " + v["color"]
                        print("  " + str(numero) + ")", v["producto"] + texto_detalle,
                              "| nivel", v["nivel_proteccion"], "| estilo", v["estilo"],
                              "| $" + str(v["precio"]), "| stock", v["stock"])
                        numero = numero + 1
                    print("¿Cuál eliges? (número, 0 = volver)")
                    estado_menu = "funda"
                elif entrada == "5":
                    opciones = []
                    for v in compatibles:
                        if v["stock"] <= 0 or v["sku"] in skus_en_carrito:
                            continue
                        if v["tipo"] in TIPOS_ACCESORIO or (v["tipo"] == "mica" and not mica_en_carrito):
                            opciones.append(v)
                    if len(opciones) == 0:
                        print("No hay más accesorios compatibles con stock.")
                    else:
                        print("Accesorios disponibles para " + modelo_cliente + ":")
                        numero = 1
                        for v in opciones:
                            texto_detalle = ""
                            if v["color"] is not None:
                                texto_detalle = " · " + v["color"]
                            if v["tipo"] == "cable":
                                texto_detalle = " · " + v["conector"]
                            print("  " + str(numero) + ")", v["producto"] + texto_detalle,
                                  "| $" + str(v["precio"]), "| stock", v["stock"])
                            numero = numero + 1
                        print("¿Cuál agregas? (número, 0 = volver)")
                        estado_menu = "agregar"
                elif entrada == "6":
                    terminar = True
                else:
                    print("Opción no válida, elige un número del 1 al 6.")

            else:
                # En los listados se espera un número (0 = volver al menú)
                numero = -1
                if entrada.isdigit():
                    numero = int(entrada)

                if numero == 0:
                    estado_menu = "menu"

                elif estado_menu == "quitar":
                    if 1 <= numero <= len(carrito):
                        quitado = carrito_trabajo.pop(numero - 1)
                        hay_cambio = True
                        cambio_es_quitar = True
                        descripcion_cambio = "quitar " + quitado["variante"]["producto"]
                        estado_menu = "menu"
                    else:
                        print("Número no válido (0 = volver).")

                elif estado_menu == "color_item":
                    if 1 <= numero <= len(carrito):
                        actual = carrito[numero - 1]["variante"]
                        opciones = []
                        for v in compatibles:
                            if v["handle"] == actual["handle"] and v["sku"] != actual["sku"] and v["stock"] > 0:
                                opciones.append(v)
                        if len(opciones) == 0:
                            print(actual["producto"] + " no tiene otros colores con stock para " + modelo_cliente + ".")
                            estado_menu = "menu"
                        else:
                            indice_item_color = numero - 1
                            print("Colores disponibles de " + actual["producto"] + ":")
                            numero_opcion = 1
                            for v in opciones:
                                print("  " + str(numero_opcion) + ")", v["color"], "| stock", v["stock"])
                                numero_opcion = numero_opcion + 1
                            print("¿Cuál eliges? (número, 0 = volver)")
                            estado_menu = "color_variante"
                    else:
                        print("Número no válido (0 = volver).")

                elif estado_menu == "color_variante":
                    if 1 <= numero <= len(opciones):
                        anterior = carrito_trabajo[indice_item_color]["variante"]
                        carrito_trabajo[indice_item_color]["variante"] = opciones[numero - 1]
                        hay_cambio = True
                        descripcion_cambio = "cambiar " + anterior["producto"] + " de " + str(anterior["color"]) \
                                             + " a " + str(opciones[numero - 1]["color"])
                        estado_menu = "menu"
                    else:
                        print("Número no válido (0 = volver).")

                elif estado_menu == "funda":
                    if 1 <= numero <= len(opciones):
                        nueva = opciones[numero - 1]
                        indice_funda = -1
                        i = 0
                        while i < len(carrito_trabajo):
                            if carrito_trabajo[i]["rol"] == "funda":
                                indice_funda = i
                            i = i + 1
                        if indice_funda == -1:
                            carrito_trabajo.insert(0, {"variante": nueva, "cantidad": 1, "rol": "funda"})
                            descripcion_cambio = "agregar funda " + nueva["producto"]
                        else:
                            descripcion_cambio = "cambiar la funda " + carrito_trabajo[indice_funda]["variante"]["producto"] \
                                                 + " por " + nueva["producto"]
                            carrito_trabajo[indice_funda]["variante"] = nueva
                        hay_cambio = True
                        estado_menu = "menu"
                    else:
                        print("Número no válido (0 = volver).")

                elif estado_menu == "agregar":
                    if 1 <= numero <= len(opciones):
                        nuevo = opciones[numero - 1]
                        if nuevo["tipo"] == "mica":
                            rol_nuevo = "mica"
                        else:
                            rol_nuevo = "accesorio"
                        carrito_trabajo.append({"variante": nuevo, "cantidad": 1, "rol": rol_nuevo,
                                                "prioridad": len(prioridad_accesorios) + 1})
                        hay_cambio = True
                        descripcion_cambio = "agregar " + nuevo["producto"]
                        estado_menu = "menu"
                    else:
                        print("Número no válido (0 = volver).")

            if not hay_cambio:
                continue

            # ----------------------------------------------------------
            # Revalidación del carrito propuesto
            # ----------------------------------------------------------
            # Imperativo: la revalidación vuelve a recorrer todo el carrito propuesto con
            # acumuladores (banderas, contadores, subtotal) en lugar de reutilizar una
            # función. Si hay problemas o se pasa del presupuesto, 'continue' descarta
            # el cambio y el carrito original queda intacto.
            problemas = []
            nueva_tiene_funda = False
            nueva_tiene_mica = False
            nuevos_accesorios = 0
            nuevo_subtotal = 0
            nueva_funda = None
            cantidad_fundas = 0
            cantidad_micas = 0
            skus_vistos = []
            for item in carrito_trabajo:
                v = item["variante"]
                if v["sku"] not in skus_compatibles:                       # compatibilidad
                    problemas.append(v["producto"] + " no es compatible con " + modelo_cliente)
                if v["stock"] < item["cantidad"]:                          # stock
                    problemas.append(v["producto"] + " no tiene stock suficiente (quedan "
                                     + str(v["stock"]) + ")")
                if v["sku"] in skus_vistos:
                    problemas.append(v["producto"] + " ya está en el carrito")
                skus_vistos.append(v["sku"])
                nuevo_subtotal = nuevo_subtotal + v["precio"] * item["cantidad"]
                if item["rol"] == "funda":
                    nueva_tiene_funda = True
                    nueva_funda = v
                    cantidad_fundas = cantidad_fundas + 1
                elif item["rol"] == "mica":
                    nueva_tiene_mica = True
                    cantidad_micas = cantidad_micas + 1
                else:
                    nuevos_accesorios = nuevos_accesorios + 1
            if cantidad_fundas > 1:
                problemas.append("el carrito solo puede llevar una funda")
            if cantidad_micas > 1:
                problemas.append("el carrito solo puede llevar una mica")

            nuevo_descuento = 0                                            # descuento (regla 6)
            if nueva_tiene_funda and nueva_tiene_mica and nuevos_accesorios >= 1:
                nuevo_descuento = nuevo_subtotal * PORCENTAJE_DESCUENTO_PACK // 100
            nuevo_total = nuevo_subtotal - nuevo_descuento

            print("\nCambio solicitado:", descripcion_cambio)
            if len(problemas) > 0:
                print("  RECHAZADO:")
                texto_problemas = ""
                for p in problemas:
                    print("   -", p)
                    if texto_problemas != "":
                        texto_problemas = texto_problemas + "; "
                    texto_problemas = texto_problemas + p
                decisiones.append("Cliente: " + descripcion_cambio + " -> rechazado (" + texto_problemas + ")")
                continue

            if nuevo_total > presupuesto and not cambio_es_quitar:         # presupuesto (regla 7)
                print("  RECHAZADO: el total quedaría en $" + str(nuevo_total) + " y supera tu presupuesto de $"
                      + str(presupuesto) + " por $" + str(nuevo_total - presupuesto) + " (regla 7)")
                decisiones.append("Cliente: " + descripcion_cambio + " -> rechazado (regla 7: el total sería $"
                                  + str(nuevo_total) + ")")
                continue

            # --- Avisos: reglas que el cambio rompe o vuelve a cumplir ---
            # Imperativo: los avisos se obtienen comparando el estado anterior (variables
            # actuales) con el nuevo (variables 'nuevo_*'), uno por uno con if.
            avisos = []
            funda_anterior_sku = None
            for item in carrito:
                if item["rol"] == "funda":
                    funda_anterior_sku = item["variante"]["sku"]

            if not nueva_tiene_funda:
                avisos.append("Regla 2: el carrito queda sin funda")
            elif nueva_funda["sku"] != funda_anterior_sku:
                if nueva_funda["nivel_proteccion"] < nivel_requerido:
                    avisos.append("Regla 1: la funda es nivel " + str(nueva_funda["nivel_proteccion"])
                                  + ", menor al nivel " + str(nivel_requerido) + " recomendado para uso "
                                  + uso_cliente)
                if estilo_cliente != "" and nueva_funda["estilo"] != estilo_cliente:
                    avisos.append("Aviso: la funda es estilo " + nueva_funda["estilo"]
                                  + ", no " + estilo_cliente)

            if tiene_mica and not nueva_tiene_mica:
                avisos.append("Regla 4: el carrito queda sin mica (la mica es obligatoria)")
            elif not tiene_mica and nueva_tiene_mica:
                avisos.append("Regla 4: el carrito vuelve a tener mica")

            if descuento > 0 and nuevo_descuento == 0:
                avisos.append("Regla 6: se pierde el descuento por pack (era -$" + str(descuento) + ")")
            elif descuento == 0 and nuevo_descuento > 0:
                avisos.append("Regla 6: se activa el descuento por pack (-$" + str(nuevo_descuento) + ")")

            if nuevo_total > presupuesto:
                avisos.append("Regla 7: el total $" + str(nuevo_total) + " supera tu presupuesto de $"
                              + str(presupuesto))

            nuevo_envio_gratis = nuevo_total >= UMBRAL_ENVIO_GRATIS
            nueva_falta_envio = UMBRAL_ENVIO_GRATIS - nuevo_total
            if envio_gratis and not nuevo_envio_gratis:
                avisos.append("Regla 8: se pierde el envío gratis (faltan $" + str(nueva_falta_envio) + ")")
            elif not envio_gratis and nuevo_envio_gratis:
                avisos.append("Regla 8: ahora el envío es gratis")
            elif not nuevo_envio_gratis and nueva_falta_envio < MARGEN_SUGERENCIA_ENVIO:
                avisos.append("Regla 8: faltan $" + str(nueva_falta_envio) + " para el envío gratis")

            # --- Aplicar el cambio ---
            # Imperativo: aplicar el cambio es reasignar las variables de estado con los
            # valores nuevos. Desde aquí, todo el programa ve el carrito modificado.
            carrito = carrito_trabajo
            subtotal = nuevo_subtotal
            descuento = nuevo_descuento
            total = nuevo_total
            tiene_funda = nueva_tiene_funda
            tiene_mica = nueva_tiene_mica
            cantidad_accesorios = nuevos_accesorios
            envio_gratis = nuevo_envio_gratis
            falta_envio = nueva_falta_envio
            presupuesto_alcanza = total <= presupuesto
            cambios_aplicados = cambios_aplicados + 1
            sugerencia = None      # la sugerencia de la regla 8 era para el carrito anterior

            texto_decision = "Cliente: " + descripcion_cambio + " -> aplicado, total $" + str(total)
            for a in avisos:
                texto_decision = texto_decision + ". " + a
            decisiones.append(texto_decision)

            print("  APLICADO. Total $" + str(total) + " (subtotal $" + str(subtotal)
                  + ", descuento -$" + str(descuento) + "), presupuesto $" + str(presupuesto))
            for a in avisos:
                print("   !", a)

    # ==============================================================
    # 7. SALIDA FINAL: resumen, decisiones y enlace de carrito
    # ==============================================================
    # Imperativo: la salida final es una secuencia de print que recorre las
    # listas acumuladas durante el caso (carrito, decisiones, reemplazos).
    print("\n" + "#" * 70)
    print("RESUMEN FINAL - Shielded from Day One")
    print("#" * 70)
    print("Cliente:", modelo_cliente, "| uso", uso_cliente, "(nivel " + str(nivel_requerido) + ")",
          "| estilo", estilo_cliente or "(sin preferencia)", "| presupuesto $" + str(presupuesto))

    print("\nProductos:")
    skus_carrito = []
    if len(carrito) == 0:
        print("  (el carrito está vacío)")
    for item in carrito:
        v = item["variante"]
        texto_detalle = ""
        if v["color"] is not None:
            texto_detalle = " · " + v["color"]
        if v["tipo"] == "cable":
            texto_detalle = " · " + v["conector"]
        print("  [" + item["rol"] + "]", v["producto"] + texto_detalle, "|", v["sku"],
              "| $" + str(v["precio"]), "x", item["cantidad"])
        skus_carrito.append(v["sku"])

    print("\nTotales:")
    print("  Subtotal:     $" + str(subtotal))
    if descuento > 0:
        print("  Descuento:   -$" + str(descuento) + " (pack " + str(PORCENTAJE_DESCUENTO_PACK) + "%)")
    else:
        print("  Descuento:    $0 (sin pack: requiere funda + mica + al menos un accesorio)")
    print("  Total:        $" + str(total))
    if presupuesto_alcanza:
        print("  Presupuesto:  $" + str(presupuesto) + " (alcanza, sobran $" + str(presupuesto - total) + ")")
    else:
        print("  Presupuesto:  $" + str(presupuesto) + " (NO alcanza: se necesitan al menos $" + str(total) + ")")
    if envio_gratis:
        print("  Envío:        GRATIS (total sobre $" + str(UMBRAL_ENVIO_GRATIS) + ")")
    else:
        print("  Envío:        con costo (faltan $" + str(falta_envio) + " para el envío gratis de $"
              + str(UMBRAL_ENVIO_GRATIS) + ")")
        if sugerencia is not None:
            print("                Sugerencia: agrega", sugerencia["producto"], "($" + str(sugerencia["precio"])
                  + ") y el total queda en $" + str(total_con_sugerencia) + " con envío gratis")

    print("\nDecisiones tomadas:")
    numero = 1
    for d in decisiones:
        print("  " + str(numero) + ".", d)
        numero = numero + 1

    if len(reemplazos) > 0:
        print("\nReemplazos:")
        for r in reemplazos:
            if r["original"] is None:
                texto_original = "(sin producto)"
            else:
                texto_original = r["original"]["producto"]
                if r["original"]["color"] is not None:
                    texto_original = texto_original + " " + r["original"]["color"]
            texto_reemplazo = r["reemplazo"]["producto"]
            if r["reemplazo"]["color"] is not None:
                texto_reemplazo = texto_reemplazo + " " + r["reemplazo"]["color"]
            print("  - Regla " + str(r["regla"]) + ": " + texto_original + " -> " + texto_reemplazo)
            print("    Motivo:", r["motivo"])

    # --- Enlace de carrito de Shopify: /cart/<id-variante>:<cantidad>,... ---
    # Imperativo: el enlace se construye concatenando texto en un acumulador
    # ('texto_items') dentro de un ciclo, agregando la coma a mano entre
    # elementos (en vez de ','.join(map(...))).
    enlace_carrito = None
    skus_sin_id = []
    texto_items = ""
    for item in carrito:
        sku_item = item["variante"]["sku"]
        if sku_item in ids_variantes:
            if texto_items != "":
                texto_items = texto_items + ","
            texto_items = texto_items + ids_variantes[sku_item] + ":" + str(item["cantidad"])
        else:
            skus_sin_id.append(sku_item)

    print("\nEnlace para pagar:")
    if len(carrito) == 0:
        print("  No hay productos en el carrito.")
    elif len(skus_sin_id) > 0:
        print("  No disponible: faltan los ID de variante de", len(skus_sin_id), "producto(s):")
        for sku_item in skus_sin_id:
            print("   -", sku_item)
        print("  Genera", RUTA_IDS_VARIANTES, "con: python3 obtener_ids_variantes.py")
    else:
        enlace_carrito = URL_TIENDA + "/cart/" + texto_items
        print("  " + enlace_carrito)
        if not presupuesto_alcanza:
            print("  Atención: el total supera tu presupuesto.")

    # --- Restaurar el inventario simulado ---------------------------
    # Imperativo: se deshace el efecto secundario de la simulación, reasignando
    # el stock guardado. Así el siguiente caso parte del catálogo original.
    for v in catalogo:
        if v["sku"] in stock_original:
            v["stock"] = stock_original[v["sku"]]

    if not caso.get("verificar", True):
        continue

    # --- Comparación con el resultado esperado ----------------------
    sku_sugerencia = None
    if sugerencia is not None:
        sku_sugerencia = sugerencia["sku"]

    # Imperativo: la verificación compara cada resultado con lo esperado mediante
    # if sucesivos y acumula las diferencias; los contadores globales casos_ok y
    # casos_falla se incrementan según el resultado.
    fallas = []
    if skus_carrito != caso["esperado"]:
        fallas.append("SKU esperados " + str(caso["esperado"]) + ", obtenidos " + str(skus_carrito))
    if total != caso["total_esperado"]:
        fallas.append("total esperado $" + str(caso["total_esperado"]) + ", obtenido $" + str(total))
    if presupuesto_alcanza != caso["alcanza_esperado"]:
        fallas.append("alcanza esperado " + str(caso["alcanza_esperado"]) + ", obtenido "
                      + str(presupuesto_alcanza))
    if sku_sugerencia != caso["sugerencia_esperada"]:
        fallas.append("sugerencia esperada " + str(caso["sugerencia_esperada"]) + ", obtenida "
                      + str(sku_sugerencia))

    if len(fallas) == 0:
        print("RESULTADO: OK")
        casos_ok = casos_ok + 1
    else:
        print("RESULTADO: FALLA")
        for f in fallas:
            print("  -", f)
        casos_falla = casos_falla + 1

if modo_pruebas:
    print("\n" + "=" * 70)
    print("Casos OK:", casos_ok, "| Casos con falla:", casos_falla)
else:
    print("\nGracias por armar tu kit Shielded from Day One.")
