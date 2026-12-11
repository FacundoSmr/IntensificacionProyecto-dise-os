"""Capa de acceso a datos (SQLite). La base se crea sola en turnos.db."""
import os
import re
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "turnos.db")

ESTADOS = ("pendiente", "en proceso", "terminado", "cancelado")
ESTADOS_ACTIVOS = ("pendiente", "en proceso")  # ocupan el horario
VEHICULOS = ("Auto", "Camioneta", "Moto")

# Teléfono: solo dígitos numéricos, máximo 10 cifras.
TELEFONO_RE = re.compile(r"^\d{1,10}$")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    telefono TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS servicios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    duracion_min INTEGER NOT NULL DEFAULT 30,
    precio REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS turnos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    servicio_id INTEGER NOT NULL REFERENCES servicios(id),
    vehiculo TEXT NOT NULL,        -- Auto, Camioneta o Moto
    patente TEXT NOT NULL,
    fecha TEXT NOT NULL,           -- AAAA-MM-DD
    hora TEXT NOT NULL,            -- HH:MM
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'en proceso', 'terminado', 'cancelado'))
);
"""


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inicializar():
    """Crea las tablas si no existen y carga servicios de ejemplo."""
    conn = conectar()
    try:
        conn.executescript(ESQUEMA)
        if conn.execute("SELECT COUNT(*) FROM servicios").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO servicios (nombre, duracion_min, precio) VALUES (?, ?, ?)",
                [
                    ("Lavado exterior", 30, 6000),
                    ("Lavado completo (exterior e interior)", 60, 12000),
                    ("Lavado de motor", 45, 9000),
                    ("Pulido y encerado", 120, 30000),
                ],
            )
        conn.commit()
    finally:
        conn.close()


def _ejecutar(sql, params=(), consulta=False):
    conn = conectar()
    try:
        cur = conn.execute(sql, params)
        if consulta:
            return [dict(fila) for fila in cur.fetchall()]
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# ---------- Clientes ----------
def listar_clientes():
    return _ejecutar("SELECT * FROM clientes ORDER BY nombre", consulta=True)


def agregar_cliente(nombre, telefono):
    if not nombre or not nombre.strip():
        raise ValueError("El nombre es obligatorio.")
    tel = telefono.strip()
    if not TELEFONO_RE.match(tel):
        raise ValueError("El teléfono debe contener solo dígitos numéricos (máximo 10 cifras).")
    return _ejecutar("INSERT INTO clientes (nombre, telefono) VALUES (?, ?)", (nombre.strip(), tel))


def editar_cliente(cliente_id, nombre, telefono):
    if not nombre or not nombre.strip():
        raise ValueError("El nombre es obligatorio.")
    tel = telefono.strip()
    if not TELEFONO_RE.match(tel):
        raise ValueError("El teléfono debe contener solo dígitos numéricos (máximo 10 cifras).")
    _ejecutar(
        "UPDATE clientes SET nombre = ?, telefono = ? WHERE id = ?",
        (nombre.strip(), tel, cliente_id),
    )
    return True


def eliminar_cliente(cliente_id):
    try:
        _ejecutar("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    except sqlite3.IntegrityError:
        raise ValueError("No se puede eliminar: el cliente tiene turnos asociados.")


# ---------- Servicios ----------
def listar_servicios():
    return _ejecutar("SELECT * FROM servicios ORDER BY nombre", consulta=True)


def agregar_servicio(nombre, duracion, precio):
    return _ejecutar(
        "INSERT INTO servicios (nombre, duracion_min, precio) VALUES (?, ?, ?)",
        (nombre, duracion, precio),
    )


def eliminar_servicio(servicio_id):
    try:
        _ejecutar("DELETE FROM servicios WHERE id = ?", (servicio_id,))
    except sqlite3.IntegrityError:
        raise ValueError("No se puede eliminar: el servicio tiene turnos asociados.")


def editar_servicio(servicio_id, nombre, duracion, precio):
    if not nombre or not nombre.strip():
        raise ValueError("El nombre es obligatorio.")
    try:
        dur = int(duracion)
        precio = float(precio)
    except (TypeError, ValueError):
        raise ValueError("Duración y precio deben ser numéricos.")
    if dur <= 0 or precio < 0:
        raise ValueError("La duración debe ser > 0 y el precio ≥ 0.")
    _ejecutar(
        "UPDATE servicios SET nombre = ?, duracion_min = ?, precio = ? WHERE id = ?",
        (nombre.strip(), dur, precio, servicio_id),
    )
    return True


# ---------- Turnos ----------
def listar_turnos(fecha=None):
    sql = """
        SELECT t.id, t.fecha, t.hora, c.nombre AS cliente, t.vehiculo, t.patente,
               s.nombre AS servicio, t.estado
        FROM turnos t
        JOIN clientes c ON c.id = t.cliente_id
        JOIN servicios s ON s.id = t.servicio_id
    """
    params = ()
    if fecha:
        sql += " WHERE t.fecha = ?"
        params = (fecha,)
    sql += " ORDER BY t.fecha, t.hora"
    return _ejecutar(sql, params, consulta=True)


def horario_ocupado(fecha, hora, excluir_id=None):
    marcas = ",".join("?" * len(ESTADOS_ACTIVOS))
    sql = f"SELECT id FROM turnos WHERE fecha = ? AND hora = ? AND estado IN ({marcas})"
    params = [fecha, hora, *ESTADOS_ACTIVOS]
    if excluir_id is not None:
        sql += " AND id <> ?"
        params.append(excluir_id)
    filas = _ejecutar(sql, tuple(params), consulta=True)
    return len(filas) > 0


def agendar_turno(cliente_id, servicio_id, vehiculo, patente, fecha, hora):
    if horario_ocupado(fecha, hora):
        raise ValueError("Ese día y horario ya tiene un lavado reservado.")
    return _ejecutar(
        "INSERT INTO turnos (cliente_id, servicio_id, vehiculo, patente, fecha, hora) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (cliente_id, servicio_id, vehiculo, patente, fecha, hora),
    )


def editar_turno(turno_id, cliente_id, servicio_id, vehiculo, patente, fecha, hora):
    if horario_ocupado(fecha, hora, excluir_id=turno_id):
        raise ValueError("Ese día y horario ya tiene un lavado reservado.")
    _ejecutar(
        "UPDATE turnos SET cliente_id = ?, servicio_id = ?, vehiculo = ?, patente = ?, "
        "fecha = ?, hora = ? WHERE id = ?",
        (cliente_id, servicio_id, vehiculo, patente, fecha, hora, turno_id),
    )
    return True


def cambiar_estado(turno_id, estado):
    if estado not in ESTADOS:
        raise ValueError(f"Estado inválido: {estado}")
    _ejecutar("UPDATE turnos SET estado = ? WHERE id = ?", (estado, turno_id))
