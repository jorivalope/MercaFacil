# Guion del video: MercaFácil

**Duración objetivo: unos 8 minutos.** Máximo 10. No pasarse.

| Bloque | Tiempo | Acumulado | Presenta |
|---|---|---|---|
| Introducción | 0:20 | 0:20 | Deisy |
| **Parte A: técnica** | 4:00 | 4:20 | Deisy |
| **Parte B: funcional** | 3:30 | 7:50 | Jorge |
| Cierre | 0:10 | 8:00 | Jorge |

Este reparto es una sugerencia: cada quien habla unos 4 minutos. Si prefieren intercambiar las partes, solo cambien los nombres de esta tabla.

**Regla de oro:** todo lo que se muestre es real. El profesor va a comprobarlo con el ejecutable, así que se muestra solo lo que el programa hace de verdad, con los mismos datos de este guion.

---

## Preparación (antes de grabar, no sale en el video)

1. **Pantallazos del proceso de construcción.** El build completo tarda unos 3 minutos, así que no se graba en vivo. Los pantallazos ya están en `docs/capturas/build/`:
   - (a) `a_pruebas.png`: la línea `Ran 33 tests ... OK`;
   - (b) `b_lark.png`: el mensaje `Lark generó 3.572 líneas…` y el árbol de prueba;
   - (c) `c_pyinstaller.png`: la salida de PyInstaller con `Build complete!`;
   - (d) `d_resultado.png`: la lista final con el instalador, la versión portable y los 1.844 archivos enlazados.

   Cada pantallazo muestra en la parte de arriba la fecha y la hora del build. Para volver a tomarlos, por ejemplo después de poner los nombres del equipo, ejecuten esto desde la carpeta del proyecto. Se abre una consola clásica de Windows y las capturas se toman solas; no la tapen mientras trabaja:
   ```
   conhost powershell -NoExit -ExecutionPolicy Bypass -Command '$env:MERCAFACIL_CAPTURAS=1; .\construir.ps1'
   ```
2. **Instalen el programa** con `dist\Instalador_MercaFacil_1.1.0.exe`.
3. **Empiecen con datos limpios:** cierren el programa y borren la carpeta `%APPDATA%\MercaFacil`. Así arranca con los 18 productos de ejemplo y sin ventas.
4. **Ensayen una vez con cronómetro.** Si se pasan de 9 minutos, recorten los textos de "Qué decir", no las demostraciones.
5. Suban el tamaño de la letra de VS Code (Ctrl + +) y cierren las demás ventanas.

---

## Introducción (0:00 – 0:20)

**En pantalla:** MercaFácil abierto en Inicio.

> "Somos Deisy Juliana Penagos Zapata y Jorge Iván Lozano Peláez. Les presentamos MercaFácil, una calculadora comercial para minimercados de barrio en Colombia. Calcula precios con IVA, registra ventas que descuentan el inventario, cuadra la caja, genera cotizaciones y muestra los indicadores del negocio. Además tiene su propio lenguaje de fórmulas, construido con un compilador de compiladores."

---

# PARTE A: TÉCNICA (0:20 – 4:20)

## A1. Requisitos y elección del lenguaje (0:20 – 1:00)

**En pantalla:** `README.md`, la tabla de requisitos.

> "Primero definimos los requisitos. Ocho módulos: precios, ventas, inventario, caja, cotizaciones, indicadores, fórmulas e historial. Una interfaz con Volver, Copiar e Imprimir en cada pantalla, y una regla de calidad: el programa nunca se cierra por un dato mal escrito.
>
> Elegimos **Python** porque es fácil de leer y tiene bibliotecas para todo lo que necesitábamos: **CustomTkinter** para una interfaz moderna con modo oscuro, **Lark** como compilador de compiladores, **SQLite** para la base de datos sin servidor, **openpyxl** y **reportlab** para Excel y PDF, **matplotlib** para las gráficas y **PyInstaller** para convertirlo en .exe."

**Problema real que contar:**
> "El primer problema fue que en el equipo teníamos Python 3.15, que es tan nuevo que PyInstaller todavía no lo soporta bien. Instalamos Python 3.12 y creamos un entorno virtual para el proyecto, y ahí instalamos las siete librerías con pip. Las versiones exactas están en requirements.txt."

**Mostrar:** `requirements.txt` durante 3 segundos.

## A2. Estructura del código (1:00 – 2:00)

**En pantalla:** VS Code con el árbol de carpetas desplegado. Hagan clic en cada carpeta mientras la nombran.

> "El código está separado en paquetes, uno por responsabilidad:
> - **logica**: los cálculos del negocio. Precios con margen y markup, IVA, indicadores, y la **validación**, que convierte lo que escribe el usuario en números seguros.
> - **lenguaje**: la gramática y el intérprete de nuestro lenguaje de fórmulas.
> - **datos**: la base de datos SQLite. Ninguna pantalla escribe SQL; todo pasa por el repositorio.
> - **reportes**: los Excel y los PDF.
> - **ui**: la interfaz, con un archivo por pantalla dentro de *vistas*.
> - **tests**: las pruebas automáticas.
>
> La lógica no conoce la interfaz. Por eso la podemos probar sola y cada uno pudo trabajar en su carpeta sin estorbar al otro."

**Mostrar 5 segundos:** `mercafacil/ui/app.py`, la función `_manejar_error`.
> "Esta es la red de seguridad: si algo falla, el programa muestra un mensaje y lo registra, pero la ventana sigue abierta."

## A3. Compilación con el compilador de compiladores (2:00 – 3:00) ⭐

**En pantalla:** `mercafacil/lenguaje/gramatica.lark`.

> "Esta es la gramática de nuestro lenguaje FórmulaFácil: 61 líneas, de las cuales 29 son reglas y el resto comentarios. Lark es un compilador de compiladores: lee esta gramática y genera automáticamente el analizador léxico y un analizador sintáctico LALR(1), como hacen Yacc o Bison."

**Mostrar el pantallazo (b)** y luego abrir `herramientas/generado/parser_formulafacil.py`, desplazándose rápido hacia abajo.
> "A partir de esas 29 reglas, Lark generó 3.572 líneas de código del analizador."

> "Para el programa completo usamos PyInstaller. Primero **compila** cada archivo .py a bytecode .pyc, que es el código objeto de Python."

## A4. Enlace (3:00 – 3:20)

**Mostrar el pantallazo (c)** y luego la carpeta `dist\MercaFacil\_internal` en el explorador.

> "Después viene el **enlace**: PyInstaller sigue todos los import y reúne las bibliotecas externas, el intérprete de Python, el logo, la gramática y el manual en un solo ejecutable. Por eso funciona en un computador sin Python."

## A5. Pruebas y correcciones (3:20 – 4:00)

**Mostrar el pantallazo (a).**

> "Tenemos 33 pruebas automáticas, y si una falla no se genera el ejecutable. Estos son errores reales que encontramos y corregimos:
> - Una prueba descubrió que la validación aceptaba números en escritura arábiga. La ajustamos para aceptar solo dígitos del 0 al 9.
> - Con el redondeo a $50, las filas del desglose no sumaban el precio final. Lo corregimos.
> - Al empaquetar, el script de construcción mostraba los acentos dañados en la consola; era un problema de codificación del archivo.
> - Y en la primera versión, la gráfica vacía mostraba un '-0' en el eje.
>
> Después de cada corrección volvimos a probar y a compilar."

## A6. Empaquetado y documentación (4:00 – 4:20)

**Mostrar el pantallazo (d)** y, rápido, `empaquetado/instalador.iss`.

> "Para distribuirlo hicimos un **instalador con Inno Setup**, que instalamos con winget, y una versión **portable** de un solo archivo. La documentación incluye un manual de usuario en PDF, que se abre desde el mismo programa, y un README técnico."

---

# PARTE B: FUNCIONAL (4:20 – 7:50)

Todo se hace en el **programa instalado**, abierto desde el acceso directo del escritorio.

## B1. Inicio y navegación (4:20 – 4:35)

> "Al abrir, MercaFácil saluda y muestra el resumen del día. A la izquierda está el menú; arriba, Volver y Ayuda."

**Mostrar:** el aviso rojo "2 producto(s) por reponer" abajo a la izquierda.

## B2. Calcular precio (4:35 – 5:25)

1. Vayan a **Calcular precio**. En Costo escriban `abc`: el campo se pone rojo con el mensaje en español.
   > "El programa nunca se cierra: valida todo."
2. Borren y escriban:
   - Producto: `Café molido 250 g`
   - Costo: `8.400`
   - Margen: `30`
   - Descuento: `5`
   - Redondeo: A $50

   Presionen **Enter**. El precio final es **$ 13.600**.
   > "Muestra el desglose paso a paso, la ganancia por unidad y la barra de qué parte del precio es costo, ganancia e IVA."
3. Hagan clic en **Imprimir / PDF**. Se abre el PDF; ciérrenlo.
4. Abran la pestaña **¿Cuánto gano con mi precio?**:
   - Costo: `8.400`
   - Precio: `12.500`

   Presionen Enter.
   > "Ganamos 20 % de margen: está en el rango normal de una tienda."

## B3. Caja y venta (5:25 – 6:15)

1. En **Caja**, escriban `100.000` y presionen **Abrir caja**.
2. En **Vender**:
   - Busquen `arroz` y agreguen 2 unidades con Enter.
   - Busquen `café` y agreguen 1.
   - Presionen **COBRAR** sin escribir el pago: aparece un aviso.
   - En "Paga con" escriban `20.000`: muestra *Faltan*.
   - Cambien a `50.000`: muestra un cambio de $ 31.900 en verde.
   - Presionen **F12**.
3. Respondan **Sí** al recibo: se abre el PDF tipo tirilla.
4. Vayan a **Inventario**.
   > "El arroz bajó de 40 a 38. El inventario se descontó solo."

   Hagan doble clic en un producto para mostrar el formulario y el botón **Sugerir precio**, y cancelen.
5. Vuelvan a **Caja**, escriban en Contado `118.000` y presionen **Cerrar caja**.
   > "Faltan 100 pesos."

   (Los $118.100 esperados son la base de $100.000 más esta venta de $18.100.)

## B4. Cotización (6:15 – 6:40)

En **Cotizaciones**:

- Cliente: `Restaurante El Sazón`.
- Agreguen `Aceite girasol 1 L` × 6.
- Agreguen un ítem libre: `Domicilio`, $5.000.
- Presionen **Guardar y generar PDF**.

> "La cotización sale con el logo, la fecha de validez y el IVA."

## B5. Indicadores (6:40 – 7:10)

**Punto de equilibrio:**
- Gastos fijos: `3.550.000`
- Precio: `5.000`
- Costo: `3.600`

Presionen Enter.
> "Hay que vender 2.536 unidades al mes. La gráfica muestra dónde se cruzan ingresos y costos."

Luego abran **Utilidad del mes**, escriban `3.500.000` en Gastos fijos y presionen Calcular.
> "Toma las ventas reales registradas en el mes."

## B6. Fórmulas (7:10 – 7:30)

1. En **Fórmulas**, carguen el ejemplo **"Precio con margen e IVA"**. Muestren las pestañas **1. Tokens** y **2. Árbol**.
   > "Estas son las fases del compilador funcionando dentro del programa."
2. Carguen **"Ejemplo con error"**.
   > "Marca la línea en rojo y explica: falta cerrar un paréntesis."

## B7. Historial, Excel y modo oscuro (7:30 – 7:50)

1. En **Historial** se ve todo lo que hicimos. Presionen **Excel**: se abre la hoja.
2. Presionen **Ctrl + D** para el modo oscuro.
3. En **Acerca de**, presionen **Manual de usuario**: se abre el PDF.

---

## Cierre (7:50 – 8:00)

> "MercaFácil funciona en Windows 10 y 11, con instalador y versión portable, sin instalar Python. Gracias."

---

## Lista de verificación: todo debe ser real

Antes de entregar, confirmen en el video:

- [ ] Los pantallazos de la Parte A son de su propio build, con la fecha de su equipo.
- [ ] Las cifras dichas coinciden con lo que se ve: $ 13.600, cambio de $ 31.900, arroz de 40 a 38, faltan $100 en caja, 2.536 unidades, 33 pruebas y 3.572 líneas. Estas cifras solo salen así si empiezan con datos limpios (paso 3 de la preparación).
- [ ] La Parte B se grabó con el programa **instalado**, no ejecutando `python calculadora.py`.
- [ ] Los nombres del equipo ya están en `mercafacil/config.py`, en "Acerca de" y en la portada del manual (hay que reconstruir después de cambiarlos).
- [ ] El video dura menos de 10 minutos.
