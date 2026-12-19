"""
Conexión y estructura de la base de datos SQLite.

SQLite guarda toda la información en un solo archivo (mercafacil.db), no necesita
instalar ningún servidor y viene incluido en Python: ideal para un ejecutable.
"""
import sqlite3
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS productos (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo        TEXT    NOT NULL UNIQUE,
    nombre        TEXT    NOT NULL,
    categoria     TEXT    NOT NULL DEFAULT 'General',
    costo         REAL    NOT NULL CHECK (costo > 0),
    precio        REAL    NOT NULL CHECK (precio > 0),   -- precio final al cliente, IVA incluido
    stock         REAL    NOT NULL DEFAULT 0 CHECK (stock >= 0),
    stock_minimo  REAL    NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0),
    activo        INTEGER NOT NULL DEFAULT 1,
    imagen        TEXT    NOT NULL DEFAULT ''   -- foto elegida por el usuario ('' = ícono por defecto)
);

CREATE TABLE IF NOT EXISTS ventas (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    subtotal       REAL    NOT NULL,     -- suma de precios con IVA, antes del descuento
    descuento_pct  REAL    NOT NULL DEFAULT 0,
    descuento      REAL    NOT NULL DEFAULT 0,
    total          REAL    NOT NULL,     -- lo que paga el cliente
    base           REAL    NOT NULL,     -- total sin IVA
    iva            REAL    NOT NULL,
    costo          REAL    NOT NULL,     -- costo de la mercancía vendida
    metodo_pago    TEXT    NOT NULL DEFAULT 'Efectivo',
    recibido       REAL    NOT NULL DEFAULT 0,
    cambio         REAL    NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS detalle_venta (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    venta_id     INTEGER NOT NULL REFERENCES ventas(id) ON DELETE CASCADE,
    producto_id  INTEGER REFERENCES productos(id) ON DELETE SET NULL,
    nombre       TEXT    NOT NULL,
    cantidad     REAL    NOT NULL,
    precio       REAL    NOT NULL,
    costo        REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS movimientos_inventario (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    producto_id  INTEGER REFERENCES productos(id) ON DELETE CASCADE,
    cantidad     REAL    NOT NULL,       -- positivo = entrada, negativo = salida
    motivo       TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS caja (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha       TEXT    NOT NULL UNIQUE,  -- AAAA-MM-DD: una caja por día
    base        REAL    NOT NULL,         -- dinero con el que se abre la caja
    abierta_en  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    cerrada_en  TEXT,
    esperado    REAL,
    contado     REAL,
    diferencia  REAL
);

CREATE TABLE IF NOT EXISTS cotizaciones (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    cliente        TEXT    NOT NULL,
    documento      TEXT    NOT NULL DEFAULT '',
    telefono       TEXT    NOT NULL DEFAULT '',
    descuento_pct  REAL    NOT NULL DEFAULT 0,
    subtotal       REAL    NOT NULL,
    descuento      REAL    NOT NULL,
    total          REAL    NOT NULL,
    base           REAL    NOT NULL,
    iva            REAL    NOT NULL,
    validez_dias   INTEGER NOT NULL DEFAULT 15
);

CREATE TABLE IF NOT EXISTS detalle_cotizacion (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    cotizacion_id   INTEGER NOT NULL REFERENCES cotizaciones(id) ON DELETE CASCADE,
    nombre          TEXT    NOT NULL,
    cantidad        REAL    NOT NULL,
    precio          REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS historial (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    tipo         TEXT    NOT NULL,
    descripcion  TEXT    NOT NULL,
    resultado    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS ajustes (
    clave  TEXT PRIMARY KEY,
    valor  TEXT NOT NULL
);
"""

# Productos de ejemplo, con precios típicos de una tienda de barrio en Colombia.
# (codigo, nombre, categoria, costo, precio con IVA, stock, stock mínimo)
PRODUCTOS_INICIALES = [
    ("7701001", "Arroz Diana 500 g", "Granos", 1900, 2800, 40, 10),
    ("7701002", "Aceite girasol 1 L", "Despensa", 8200, 11900, 18, 6),
    ("7701003", "Leche entera bolsa 1 L", "Lácteos", 3300, 4500, 30, 12),
    ("7701004", "Huevos AA x 30", "Huevos", 14500, 19900, 8, 4),
    ("7701005", "Pan tajado 500 g", "Panadería", 4100, 5900, 12, 5),
    ("7701006", "Café molido 250 g", "Despensa", 8400, 12500, 15, 5),
    ("7701007", "Azúcar 1 kg", "Despensa", 3500, 4900, 25, 8),
    ("7701008", "Panela 500 g", "Despensa", 2100, 3200, 20, 8),
    ("7701009", "Gaseosa 1,5 L", "Bebidas", 3600, 5500, 24, 10),
    ("7701010", "Agua en botella 600 ml", "Bebidas", 1000, 1900, 36, 12),
    ("7701011", "Papel higiénico x 4", "Aseo", 5300, 7900, 14, 6),
    ("7701012", "Jabón de loza 500 g", "Aseo", 2900, 4300, 3, 5),
    ("7701013", "Atún en lata 170 g", "Enlatados", 4600, 6800, 22, 8),
    ("7701014", "Pasta spaghetti 250 g", "Granos", 1400, 2300, 30, 10),
    ("7701015", "Fríjol bola roja 500 g", "Granos", 4300, 6200, 4, 6),
    ("7701016", "Galletas de soda x 6", "Snacks", 2500, 3800, 18, 6),
    ("7701017", "Papas fritas 110 g", "Snacks", 2700, 4200, 26, 8),
    ("7701018", "Detergente en polvo 1 kg", "Aseo", 7600, 10900, 9, 4),
]


def conectar(ruta: Path | str) -> sqlite3.Connection:
    """Abre (o crea) la base de datos y deja lista su estructura."""
    conexion = sqlite3.connect(str(ruta))
    conexion.row_factory = sqlite3.Row          # filas accesibles por nombre de columna
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.executescript(ESQUEMA)
    _migrar(conexion)
    _datos_iniciales(conexion)
    return conexion


def _migrar(conexion: sqlite3.Connection) -> None:
    """
    Actualiza bases de datos creadas por versiones anteriores del programa
    sin perder la información que ya tienen.
    """
    columnas = {fila["name"] for fila in conexion.execute("PRAGMA table_info(productos)")}
    if "imagen" not in columnas:   # versión 1.0.0 -> 1.1.0: imágenes de productos
        with conexion:
            conexion.execute("ALTER TABLE productos ADD COLUMN imagen TEXT NOT NULL DEFAULT ''")


def _datos_iniciales(conexion: sqlite3.Connection) -> None:
    """La primera vez carga un inventario de ejemplo para que el programa no arranque vacío."""
    ya_inicializada = conexion.execute(
        "SELECT valor FROM ajustes WHERE clave = 'inicializada'"
    ).fetchone()
    if ya_inicializada:
        return
    with conexion:
        conexion.executemany(
            "INSERT OR IGNORE INTO productos (codigo, nombre, categoria, costo, precio, stock, stock_minimo) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            PRODUCTOS_INICIALES,
        )
        conexion.execute("INSERT INTO ajustes (clave, valor) VALUES ('inicializada', '1')")
