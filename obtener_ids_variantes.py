# -*- coding: utf-8 -*-
# Obtiene el ID de cada variante de la tienda Shielded desde la Admin API
# de Shopify (GraphQL) y los guarda en shielded_variantes_ids.csv
# (columnas: sku,id_variante). carrito_imperativo.py usa ese archivo para
# armar el enlace https://<tienda>/cart/<id-variante>:<cantidad>,...
#
# Requiere el token de la app del Dev Dashboard con permiso read_products:
#   export SHOPIFY_ADMIN_TOKEN="shpat_..."
#   python3 obtener_ids_variantes.py
#
# Solo hace lecturas; no modifica la tienda.
#
# Paradigma imperativo: igual que el carrito, es un script secuencial sin
# clases ni funciones propias. La paginación es un while controlado por una
# bandera ('hay_mas') y un cursor que se reasignan en cada vuelta, y los
# resultados se acumulan en la lista mutable 'filas'.

import csv
import json
import os
import sys
import urllib.request
import urllib.error

TIENDA = "shielded-z8bobsjr.myshopify.com"
VERSION_API = "2026-10"          # cámbiala si la tienda usa otra versión de la API
RUTA_SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shielded_variantes_ids.csv")

token = os.environ.get("SHOPIFY_ADMIN_TOKEN", "").strip()
if token == "":
    print("Falta la variable de entorno SHOPIFY_ADMIN_TOKEN (token con permiso read_products).")
    sys.exit(1)

url = "https://" + TIENDA + "/admin/api/" + VERSION_API + "/graphql.json"
consulta = """
query ($cursor: String) {
  productVariants(first: 250, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { id sku }
  }
}
"""

# Imperativo: variables de estado de la paginación. 'cursor' parte en None
# (primera página) y 'hay_mas' decide cuándo termina el while.
filas = []
cursor = None
hay_mas = True
pagina = 0

while hay_mas:
    pagina = pagina + 1
    cuerpo = json.dumps({"query": consulta, "variables": {"cursor": cursor}}).encode("utf-8")
    peticion = urllib.request.Request(url, data=cuerpo, method="POST")
    peticion.add_header("Content-Type", "application/json")
    peticion.add_header("X-Shopify-Access-Token", token)

    try:
        respuesta = urllib.request.urlopen(peticion, timeout=30)
        datos = json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        print("Error HTTP", error.code, "al consultar la Admin API:", error.read().decode("utf-8", "replace"))
        sys.exit(1)
    except urllib.error.URLError as error:
        print("No se pudo conectar con la tienda:", error.reason)
        sys.exit(1)

    if "errors" in datos:
        print("La Admin API devolvió errores:", datos["errors"])
        sys.exit(1)

    # Imperativo: ciclo que filtra (continue) y acumula (append) en 'filas'.
    bloque = datos["data"]["productVariants"]
    for nodo in bloque["nodes"]:
        sku = nodo["sku"]
        if sku is None or sku.strip() == "":
            continue
        # "gid://shopify/ProductVariant/45123456789" -> "45123456789"
        partes = nodo["id"].split("/")
        filas.append([sku.strip(), partes[len(partes) - 1]])

    print("Página", pagina, "-", len(bloque["nodes"]), "variantes")
    # Imperativo: se reasigna el estado; la próxima vuelta pide la página siguiente.
    hay_mas = bloque["pageInfo"]["hasNextPage"]
    cursor = bloque["pageInfo"]["endCursor"]

archivo = open(RUTA_SALIDA, "w", encoding="utf-8", newline="")
escritor = csv.writer(archivo)
escritor.writerow(["sku", "id_variante"])
for fila in filas:
    escritor.writerow(fila)
archivo.close()

print("Se guardaron", len(filas), "variantes con SKU en", RUTA_SALIDA)
