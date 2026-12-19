# Manual de usuario de MercaFácil

Versión 1.1.0

MercaFácil es la calculadora comercial de tu minimercado. Con ella puedes calcular el precio de venta de cada producto, registrar las ventas del día, controlar el inventario, cuadrar la caja, entregar cotizaciones a tus clientes y saber cuánto ganó la tienda en el mes.

## 1. Instalación

**Opción A: con instalador (recomendada)**

- Haz doble clic en **Instalador_MercaFacil_1.1.0.exe**.
- Si Windows muestra «Windows protegió su PC», haz clic en **Más información** y luego en **Ejecutar de todas formas**. Este aviso sale porque el programa es nuevo y no tiene firma digital comercial.
- Sigue los pasos del asistente. Puedes dejar marcada la opción **Crear un acceso directo en el escritorio**.
- Al terminar, MercaFácil se abre solo. Después lo encuentras en el escritorio o en el menú Inicio.

**Opción B: versión portable (sin instalar)**

- Copia **MercaFacil_portable.exe** a cualquier carpeta o a una memoria USB y ábrelo con doble clic. La primera vez tarda unos segundos en abrir.

No necesitas instalar Python ni ningún otro programa. Funciona en Windows 10 y Windows 11.

**Para desinstalar:** ve a Configuración → Aplicaciones → MercaFácil → Desinstalar. Tus datos no se borran (mira la sección 12).

## 2. La pantalla principal

![Pantalla de inicio](capturas/01_inicio.png)

- **Menú de la izquierda:** te lleva a cada sección. La sección en la que estás aparece resaltada en verde.
- **← Volver:** regresa a la pantalla anterior, como en un navegador de internet. También funciona con **Alt + ←**.
- **? Ayuda:** explica qué hacer en la pantalla actual. También funciona con **F1**.
- **Aviso rojo «productos por reponer»:** aparece cuando a algún producto le queda poco inventario. Haz clic en él para ver cuáles son.
- **Modo oscuro:** cambia los colores para trabajar de noche sin cansar la vista (o **Ctrl + D**).

En **Inicio** ves cuánto se ha vendido hoy, la ganancia, el valor de la compra promedio, los productos por reponer y una gráfica de las ventas de los últimos 7 días.

## 3. Calcular el precio de venta

Usa esta sección cuando llegue un producto nuevo y no sepas a cuánto venderlo.

![Calcular precio](capturas/03_precio.png)

1. Escribe el **costo unitario**, es decir, lo que te cobró el proveedor por cada unidad. Puedes escribir 2500, 2.500 o $2.500: el programa entiende los tres.
2. Elige cómo calcular la ganancia:
   - **Margen:** la ganancia es un porcentaje del precio de venta. Es la forma más usada en el comercio.
   - **Markup:** la ganancia es un porcentaje que se suma sobre el costo.
3. Escribe el **porcentaje de ganancia**. En las tiendas de barrio suele estar entre 15 % y 35 %.
4. Si quieres, escribe un **descuento**. Se aplica antes del IVA, como lo indica la ley.
5. Elige cómo **redondear** el precio final, por ejemplo a múltiplos de $50.
6. Presiona **Calcular** o la tecla **Enter**.

El programa te muestra el **precio final con el IVA del 19 % incluido**, el desglose paso a paso, la ganancia por unidad y una barra de colores con la parte del precio que es costo, ganancia e IVA. Con **Copiar** puedes pegar el resultado en WhatsApp o en un correo, y con **Imprimir / PDF** obtienes una hoja para imprimir.

**¿Ya tienes un precio y quieres saber cuánto ganas?** Abre la pestaña **«¿Cuánto gano con mi precio?»**, escribe el costo y el precio que tienes en la góndola, y el programa te dice tu ganancia real y si el margen es bajo, normal o alto.

**Si escribes un dato incorrecto**, el campo se pone en rojo y te explica qué corregir. El programa nunca se cierra por un error de digitación.

![Campo con error](capturas/02_precio_error.png)

## 4. Vender

![Vender](capturas/04_vender.png)

1. En el buscador escribe el nombre, el código o la categoría del producto. La lista se filtra mientras escribes.
2. Selecciona el producto, escribe la **cantidad** y presiona **Enter** o **Agregar al carrito**. También puedes hacer doble clic sobre el producto.
3. Repite con todos los productos del cliente. Para quitar uno, selecciónalo en el carrito y presiona **Quitar producto**.
4. Si aplica, escribe un **descuento** en porcentaje.
5. Elige el **medio de pago**: Efectivo, Tarjeta o Nequi / Daviplata.
6. Si paga en efectivo, escribe **con cuánto paga** el cliente. El programa muestra el cambio en verde, o cuánto falta en rojo.
7. Presiona **COBRAR** o la tecla **F12**.

Al cobrar pasa lo siguiente:

- La venta queda guardada.
- **El inventario se descuenta automáticamente.**
- Puedes generar el **recibo** en PDF para imprimirlo.
- Si algún producto quedó con poco inventario, aparece un aviso.

El programa no deja vender más unidades de las que hay en inventario.

## 5. Inventario

![Inventario](capturas/05_inventario.png)

- Los productos en **rojo** tienen poco inventario: hay que pedirlos al proveedor.
- **Nuevo producto:** crea un producto. Al escribir el costo, el botón **Sugerir precio** calcula un precio con 30 % de margen, IVA incluido y redondeado a $50. Mientras escribes, el programa te muestra la ganancia de cada unidad.
- **Editar:** cambia un producto (o haz doble clic sobre él).
- **Imagen del producto:** cada producto tiene un ícono que se ve en el inventario, en la pantalla de vender y en el aviso de reponer. Los 18 productos de ejemplo traen su propio dibujo; los productos nuevos reciben un ícono con sus iniciales. En la ventana del producto, **Elegir foto…** te deja usar una foto tuya (PNG, JPG, BMP, GIF o WEBP, máximo 15 MB) y **Quitar foto** vuelve al ícono original. La foto se guarda cuando presionas **Guardar**.
- **Agregar stock:** úsalo cuando llegue mercancía. Escribe cuántas unidades llegaron.
- **Eliminar:** quita el producto de la lista. Las ventas anteriores se conservan.
- **Excel:** exporta el inventario a una hoja de Excel.
- Marca **Solo stock bajo** para ver únicamente lo que hay que reponer.

Abajo ves cuánto vale todo tu inventario al costo y a precio de venta.

## 6. Caja

![Caja](capturas/06_caja.png)

**En la mañana:** escribe la **base**, que es el dinero con el que empiezas para dar cambio, y presiona **Abrir caja**.

**En la noche:** cuenta los billetes y monedas, escribe el total en **Efectivo contado** y presiona **Cerrar caja**. El programa calcula cuánto dinero debería haber (la base más las ventas en efectivo) y te dice si **la caja cuadra, sobra dinero o falta dinero**.

A la derecha ves las ventas del día. Puedes ver el recibo de cualquier venta o exportarlas a Excel.

## 7. Cotizaciones

Úsala cuando un cliente pregunta «¿cuánto me sale todo esto?», por ejemplo un restaurante que hace su mercado o una persona que compra para una fiesta.

![Cotizaciones](capturas/07_cotizaciones.png)

1. Escribe el nombre del cliente. La cédula o el NIT y el teléfono son opcionales.
2. Elige productos del inventario y su cantidad, o agrega **ítems libres** que no estén en el inventario, como el domicilio.
3. Si quieres, aplica un descuento y elige por cuántos días es válida la cotización.
4. Presiona **Guardar y generar PDF**. Se abre un documento con el logo de la tienda, listo para enviar o imprimir.

En la pestaña **Guardadas** encuentras todas las cotizaciones anteriores para volver a abrirlas.

## 8. Indicadores del negocio

**Punto de equilibrio:** te dice cuánto debes vender al mes para no perder dinero. Escribe tus gastos fijos (arriendo, servicios y sueldos), el precio promedio y el costo promedio por unidad. La gráfica muestra dónde se cruzan los ingresos con los costos.

![Punto de equilibrio](capturas/08_equilibrio.png)

**Retorno de inversión (ROI):** te dice si valió la pena una compra grande, por ejemplo una nevera o una vitrina.

**Costo por cliente (CAC):** te dice cuánto te costó conseguir cada cliente nuevo con publicidad, como volantes o redes sociales.

**Utilidad del mes:** toma las ventas reales registradas y te muestra cuánto ganó la tienda después de pagar la mercancía y los gastos fijos. También muestra los productos más vendidos y una gráfica por día.

![Utilidad del mes](capturas/09_utilidad.png)

## 9. Fórmulas personalizadas

Si necesitas un cálculo que no está en el programa, puedes escribirlo tú mismo con el lenguaje **FórmulaFácil**.

![Fórmulas](capturas/10_formulas.png)

Reglas del lenguaje:

- Cada cálculo va en una línea, o separado por punto y coma.
- Puedes guardar resultados en variables: `costo = 2500`
- Los decimales se escriben con punto: `12.5`
- Los porcentajes se escriben con %: `30%`
- Lo que va después de `#` es un comentario y no se calcula.
- A la derecha está la lista de funciones disponibles. Haz doble clic en una para insertarla.

Ejemplo:

```
costo = 1900
precio = margen(costo, 25%)
final = con_iva(precio)
subir(final, 50)
```

Presiona **Ejecutar** o **Ctrl + Enter**. Si hay un error, la línea se marca en rojo y abajo se explica qué está mal.

## 10. Historial

Todo lo que calculas, vendes y cotizas queda registrado. Puedes buscar, filtrar por tipo, copiar una fila o exportar todo a Excel.

## 11. Atajos de teclado

- **Enter:** calcular o agregar en el formulario
- **F12:** cobrar la venta
- **Ctrl + Enter:** ejecutar las fórmulas
- **Alt + ←:** volver a la pantalla anterior
- **Ctrl + 1 a Ctrl + 9:** ir a cada sección del menú
- **Ctrl + D:** cambiar entre modo claro y oscuro
- **F1:** ayuda

## 12. Dónde quedan mis datos

- **Base de datos** (productos, ventas, caja, historial): en la carpeta `%APPDATA%\MercaFacil`. Las fotos de los productos quedan en la subcarpeta **imagenes**. Para hacer una copia de seguridad, copia el archivo **mercafacil.db** y la carpeta **imagenes** a una memoria USB.
- **Excel y PDF que generas:** en **Documentos\MercaFacil**. Desde **Acerca de → Abrir carpeta de archivos** llegas a esa carpeta directamente.

## 13. Preguntas frecuentes

**El programa dice que un campo está en rojo.** Lee el mensaje debajo del campo: te dice exactamente qué corregir, por ejemplo «El costo no puede ser cero».

**No me deja vender un producto.** No hay suficientes unidades en el inventario. Usa **Agregar stock** en la sección Inventario.

**No se pudo guardar el archivo de Excel.** Seguramente tienes abierto otro Excel con el mismo nombre. Ciérralo e inténtalo de nuevo.

**¿Por qué el precio en el inventario se escribe con IVA?** Porque en la tienda el precio de la góndola ya incluye el IVA. El programa separa el IVA automáticamente cuando calcula las ganancias.
