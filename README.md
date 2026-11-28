# Carrito Evento Especial "Protegido desde un inicio"

Tarea 1 de Lenguajes de Programación (UTEM, 2-2026): núcleo del carrito "Shielded from Day One" para la tienda Shopify Shielded, escrito en Python en tres paradigmas con el mismo comportamiento:

- **Imperativo:** variables mutables, listas, diccionarios, ciclos y condicionales; sin clases ni funciones de orden superior.
- **Orientado a objetos:** clases con encapsulamiento, una clase abstracta `Regla` y las 8 reglas como subclases aplicadas por polimorfismo.
- **Funcional:** datos inmutables, reglas como funciones puras encadenadas con `componer()` y E/S solo en `main()`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `carrito_imperativo.py` | Versión imperativa: carga del catálogo, reglas 1 a 8, modo interactivo, salida final y casos de prueba |
| `carrito_oo.py` | Versión orientada a objetos |
| `carrito_funcional.py` | Versión funcional |
| `shielded_productos_shopify.csv` | Catálogo exportado desde Shopify (debe estar en la misma carpeta) |
| `obtener_ids_variantes.py` | Opcional: genera `shielded_variantes_ids.csv` desde la Admin API para el enlace `/cart/` |

## Cómo ejecutar (Windows, macOS o Linux)

Requiere Python 3.8 o superior, sin librerías externas.

```
python carrito_imperativo.py            # arma tu carrito (pide modelo, presupuesto, uso y estilo)
python carrito_imperativo.py --pruebas  # ejecuta los 17 casos de prueba
```

Lo mismo con `carrito_oo.py` y `carrito_funcional.py`. Las tres versiones pasan los mismos 17 casos.

En Linux o macOS puede ser `python3` en vez de `python`.

## Enlace de carrito de Shopify

El CSV de exportación no trae los ID de variante, así que el enlace `https://shielded-z8bobsjr.myshopify.com/cart/<id>:<cantidad>,...` solo aparece si existe `shielded_variantes_ids.csv`. Para generarlo, con el token de la app del Dev Dashboard (permiso `read_products`):

```
# Windows (PowerShell)
$env:SHOPIFY_ADMIN_TOKEN = "shpat_..."
python obtener_ids_variantes.py

# Linux / macOS
export SHOPIFY_ADMIN_TOKEN="shpat_..."
python3 obtener_ids_variantes.py
```

Nunca subas el token al repositorio.
