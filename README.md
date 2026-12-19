# MercaFácil: calculadora comercial para minimercados

Proyecto final de **Paradigmas y lenguajes de programación** (TecMD - Fundación Politécnico Minuto de Dios).

MercaFácil es una aplicación de escritorio para Windows que resuelve los cálculos diarios de una tienda de barrio en Colombia: el precio de venta con IVA del 19 %, las ventas con inventario automático, la caja, las cotizaciones y los indicadores financieros. Además incluye **FórmulaFácil**, un lenguaje de fórmulas propio cuyo analizador se genera con **Lark**, un compilador de compiladores.

**Equipo:** Deisy Juliana Penagos Zapata y Jorge Iván Lozano Peláez
**Docente:** José Luis Rodriguez Cortes

## Novedades de la versión 1.1.0

- **Imágenes de productos:** cada producto muestra un ícono en el inventario, en la pantalla de vender (catálogo y carrito) y en el aviso de reponer de Inicio.
- Los 18 productos de ejemplo traen ícono propio (`assets/productos/`, generados con `herramientas/generar_iconos_productos.py`); los productos nuevos reciben un ícono con sus iniciales y el color de su categoría.
- En la ventana del producto se puede **elegir una foto propia** o **quitarla**. Las fotos se validan (formato y tamaño) y se guardan en `%APPDATA%\MercaFacil\imagenes`.
- Las bases de datos de la versión 1.0.0 se actualizan solas al abrir el programa.

## Requisitos (paso 1)

| Módulo | Qué hace |
|---|---|
| Calcular precio | Precio de venta con margen o markup, descuento antes del IVA, IVA del 19 % y redondeo a $50, $100, $500 o $1.000. Muestra el desglose paso a paso y una barra con la composición del precio. Incluye el análisis inverso: «¿cuánto gano con mi precio?». |
| Vender | Carrito, descuento, medio de pago (efectivo, tarjeta o Nequi/Daviplata), cálculo del cambio y recibo en PDF. **Descuenta el inventario automáticamente** dentro de una transacción. |
| Inventario | Crear, editar, eliminar y agregar stock. Alertas de stock bajo y sugerencia de precio. Exporta a Excel. |
| Caja | Apertura con base, ventas del día, cierre con arqueo (sobrante o faltante) e historial de cierres. |
| Cotizaciones | Productos del inventario o ítems libres, descuento y validez. Genera un PDF con el logo y las guarda para consultarlas después. |
| Indicadores | Punto de equilibrio con gráfica, ROI, CAC y utilidad del mes con las ventas reales, más los productos más vendidos. |
| Fórmulas | Lenguaje FórmulaFácil. Muestra las fases del compilador: tokens, árbol sintáctico, resultados y gramática. |
| Historial | Registra todos los cálculos, con búsqueda, filtro por tipo y exportación a Excel. |

**Experiencia de usuario:**

- Botones **← Volver** (Alt + ←), **? Ayuda** (F1), **Copiar** e **Imprimir / PDF** en cada resultado.
- Modo claro y oscuro (Ctrl + D).
- Animaciones de conteo y efecto de máquina de escribir.
- Avisos flotantes.
- Atajos de teclado.

**Validación:** cada entrada pasa por `mercafacil/logica/validacion.py`, que acepta formatos colombianos (`2.500`, `$ 2.500`, `2.500,75`) y rechaza con un mensaje claro los textos, ceros, negativos, `nan`, `inf`, `1e999` y los números gigantes. Además, `App._manejar_error` atrapa cualquier error imprevisto: lo registra en `errores.log` y muestra un mensaje sin cerrar la ventana.

## Tecnologías (paso 2)

Python 3.12 · CustomTkinter · Lark · SQLite · openpyxl · reportlab · matplotlib · PyInstaller · Inno Setup

## Estructura del proyecto (paso 3)

```
calculadora.py                 Punto de entrada (el que se convierte en .exe)
mercafacil/
├── config.py                  Datos del negocio, IVA, colores y rutas
├── logica/                    Lógica pura, sin interfaz: se puede probar sola
│   ├── validacion.py          Convierte el texto del usuario en números seguros
│   ├── formato.py             Formato colombiano: $ 1.234.567 y 19,0 %
│   ├── precios.py             Margen, markup, descuento, IVA y redondeo
│   ├── ventas.py              Totales de carrito y cálculo del cambio
│   └── indicadores.py         Punto de equilibrio, ROI, CAC y utilidad
├── lenguaje/                  Lenguaje FórmulaFácil
│   ├── gramatica.lark         Gramática que Lark convierte en el analizador
│   └── interprete.py          Tokens, árbol, evaluación y errores en español
├── datos/
│   ├── db.py                  Esquema SQLite y productos de ejemplo
│   └── repositorio.py         Todas las consultas (la UI no escribe SQL)
├── reportes/
│   ├── excel.py               Exportación a Excel con formato
│   └── pdf.py                 Cotización, recibo tipo tirilla y reporte de cálculo
└── ui/
    ├── app.py                 Ventana, menú, navegación, tema y manejo global de errores
    ├── componentes.py         Campo validado, Tarjeta, Tabla, PanelResultado y toast
    ├── graficas.py            Gráficas de matplotlib adaptadas al tema
    ├── imagenes.py            Íconos y fotos de los productos
    └── vistas/                Una pantalla por archivo
tests/                         Pruebas unitarias (unittest)
herramientas/                  Logo, analizador generado, capturas y manual
empaquetado/                   Receta de PyInstaller, versión del .exe e instalador
assets/                        Logo e íconos de los productos (assets/productos)
docs/                          Manual de usuario y guion del video
```

## Cómo ejecutar en desarrollo

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe calculadora.py
```

En desarrollo, la base de datos se crea en `datos_app/mercafacil.db`. En el ejecutable se crea en `%APPDATA%\MercaFacil`.

## El lenguaje FórmulaFácil y el compilador de compiladores (paso 4)

`gramatica.lark` define el lenguaje: asignaciones, operadores `+ - * / ^` con su precedencia, porcentajes (`30%`), funciones y comentarios. Lark lee esa gramática y **genera** un analizador léxico y un analizador sintáctico **LALR(1)**, igual que Yacc o Bison:

```powershell
.venv\Scripts\python.exe herramientas\generar_parser.py
# Lark genera más de 3.500 líneas de analizador en herramientas/generado/parser_formulafacil.py
```

Así se procesa un programa:

```
texto ──[análisis léxico]──▶ tokens ──[análisis sintáctico LALR]──▶ árbol ──[evaluación]──▶ resultados
```

**Funciones disponibles:** `iva`, `con_iva`, `sin_iva`, `margen`, `markup`, `descuento`, `redondear`, `subir`, `cuota`, `equilibrio`, `roi`, `max`, `min`, `promedio`, `abs` y `raiz`. La constante `IVA` vale 0.19.

## Construir el ejecutable y el instalador (pasos 4, 5 y 8)

```powershell
powershell -ExecutionPolicy Bypass -File construir.ps1
```

El script hace lo siguiente:

1. Corre las pruebas. Si alguna falla, se detiene.
2. Genera el analizador con Lark.
3. Ejecuta PyInstaller: compila a bytecode y enlaza las bibliotecas, lo que produce `dist\MercaFacil\MercaFacil.exe`.
4. Genera la versión portable de un solo archivo, `dist\MercaFacil_portable.exe`.
5. Usa Inno Setup para crear `dist\Instalador_MercaFacil_1.1.0.exe`.

Para el paso 5 se necesita Inno Setup 6 (`winget install JRSoftware.InnoSetup`).

## Pruebas (paso 6)

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Son 33 pruebas que cubren la validación contra el «peor usuario», los precios, los indicadores, los totales de venta, el lenguaje (léxico, sintaxis, semántica y entradas extremas) y la base de datos (transacciones, stock, caja, cotizaciones e inyección SQL).

## Documentación (paso 9)

- `docs/Manual_de_usuario.pdf`: el manual para el usuario final. Se regenera con `herramientas/generar_manual.py` a partir de `docs/MANUAL.md`.
- `docs/GUION_VIDEO.md`: el guion del video con los 10 pasos de la actividad.

## Personalizar

Los nombres de los integrantes, el docente, el NIT y la dirección de la tienda están en `mercafacil/config.py`. Después de cambiarlos, regenera el manual y vuelve a construir.
