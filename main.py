"""Turnero para lavadero de autos - Tkinter + SQLite."""
import re
import sqlite3
import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox, ttk

import db

HORARIOS = [f"{h:02d}:{m:02d}" for h in range(8, 18) for m in (0, 30)]
PATENTE_RE = re.compile(r"^[A-Z0-9]{6,7}$")  # ej. ABC123 o AB123CD


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Turnos - Lavadero de autos")
        self.geometry("960x560")
        self.minsize(820, 480)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_turnos = ttk.Frame(nb)
        self.tab_clientes = ttk.Frame(nb)
        self.tab_servicios = ttk.Frame(nb)
        nb.add(self.tab_turnos, text="Turnos")
        nb.add(self.tab_clientes, text="Clientes")
        nb.add(self.tab_servicios, text="Servicios")

        self._armar_turnos()
        self._armar_clientes()
        self._armar_servicios()
        self.refrescar_todo()

        # Estado de edición por pestaña (id del registro en edición o None)
        self.edit_cliente_id = None
        self.edit_servicio_id = None
        self.edit_turno_id = None

    # ---------- utilidades ----------
    def _tabla(self, parent, columnas):
        frame = ttk.Frame(parent)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columnas], show="headings", height=12)
        for clave, titulo, ancho in columnas:
            tree.heading(clave, text=titulo)
            tree.column(clave, width=ancho, anchor="w")
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return frame, tree

    def _seguro(self, funcion, *args):
        """Ejecuta una operación de BD mostrando errores en un cuadro de diálogo."""
        try:
            return funcion(*args)
        except ValueError as e:
            messagebox.showwarning("Atención", str(e))
        except sqlite3.Error as e:
            messagebox.showerror("Error de base de datos", str(e))

    # ---------- pestaña turnos ----------
    def _armar_turnos(self):
        f = self.tab_turnos
        form = ttk.LabelFrame(f, text="Nuevo turno")
        form.pack(fill="x", padx=8, pady=8)

        ttk.Label(form, text="Cliente").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.cb_cliente = ttk.Combobox(form, state="readonly", width=24)
        self.cb_cliente.grid(row=0, column=1, padx=5)

        ttk.Label(form, text="Servicio").grid(row=0, column=2, padx=5, sticky="w")
        self.cb_servicio = ttk.Combobox(form, state="readonly", width=34)
        self.cb_servicio.grid(row=0, column=3, padx=5)

        ttk.Label(form, text="Vehículo").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.cb_vehiculo = ttk.Combobox(form, values=db.VEHICULOS, state="readonly", width=24)
        self.cb_vehiculo.grid(row=1, column=1, padx=5)

        ttk.Label(form, text="Patente").grid(row=1, column=2, padx=5, sticky="w")
        self.var_patente = tk.StringVar()
        ttk.Entry(form, textvariable=self.var_patente, width=14).grid(row=1, column=3, padx=5, sticky="w")

        ttk.Label(form, text="Fecha (AAAA-MM-DD)").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.var_fecha = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(form, textvariable=self.var_fecha, width=26).grid(row=2, column=1, padx=5)

        ttk.Label(form, text="Hora").grid(row=2, column=2, padx=5, sticky="w")
        self.cb_hora = ttk.Combobox(form, values=HORARIOS, state="readonly", width=10)
        self.cb_hora.grid(row=2, column=3, padx=5, sticky="w")

        self.btn_agendar = ttk.Button(form, text="Agendar turno", command=self.agendar)
        self.btn_agendar.grid(row=0, column=4, rowspan=3, padx=10)

        filtro = ttk.Frame(f)
        filtro.pack(fill="x", padx=8)
        ttk.Label(filtro, text="Filtrar por fecha:").pack(side="left")
        self.var_filtro = tk.StringVar()
        ttk.Entry(filtro, textvariable=self.var_filtro, width=14).pack(side="left", padx=5)
        ttk.Button(filtro, text="Filtrar", command=self.refrescar_turnos).pack(side="left")
        ttk.Button(filtro, text="Ver todos", command=self._ver_todos).pack(side="left", padx=5)
        ttk.Button(filtro, text="Informe PDF del día", command=self.generar_informe_pdf).pack(side="left", padx=5)

        frame, self.tree_turnos = self._tabla(f, [
            ("id", "ID", 40), ("fecha", "Fecha", 90), ("hora", "Hora", 55),
            ("cliente", "Cliente", 150), ("vehiculo", "Vehículo", 85), ("patente", "Patente", 80),
            ("servicio", "Servicio", 240), ("estado", "Estado", 90),
        ])
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        botones = ttk.Frame(f)
        botones.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(botones, text="Iniciar lavado", command=lambda: self.cambiar_estado("en proceso")).pack(side="left")
        ttk.Button(botones, text="Marcar terminado", command=lambda: self.cambiar_estado("terminado")).pack(side="left", padx=5)
        ttk.Button(botones, text="Cancelar turno", command=lambda: self.cambiar_estado("cancelado")).pack(side="left")
        ttk.Button(botones, text="Editar turno", command=self.editar_turno_sel).pack(side="left", padx=5)
        self.btn_turno_cancelar = ttk.Button(botones, text="Cancelar edición", command=self.cancelar_edicion_turno)
        self.btn_turno_cancelar.pack(side="left", padx=5)
        self.btn_turno_cancelar.pack_forget()

    def _ver_todos(self):
        self.var_filtro.set("")
        self.refrescar_turnos()

    def agendar(self):
        if self.edit_turno_id is not None:
            self.guardar_edicion_turno()
            return
        if not (self.cb_cliente.get() and self.cb_servicio.get() and self.cb_vehiculo.get() and self.cb_hora.get()):
            messagebox.showwarning("Atención", "Completá cliente, servicio, vehículo y hora.")
            return
        patente = self.var_patente.get().strip().upper().replace(" ", "").replace("-", "")
        if not PATENTE_RE.match(patente):
            messagebox.showwarning("Atención", "La patente debe tener 6 o 7 letras/números (ej. ABC123 o AB123CD).")
            return
        try:
            fecha = datetime.strptime(self.var_fecha.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            messagebox.showwarning("Atención", "La fecha debe tener formato AAAA-MM-DD.")
            return
        if fecha < date.today():
            messagebox.showwarning("Atención", "No se pueden agendar turnos en fechas pasadas.")
            return
        cliente_id = self.clientes_ids[self.cb_cliente.current()]
        servicio_id = self.servicios_ids[self.cb_servicio.current()]
        resultado = self._seguro(
            db.agendar_turno, cliente_id, servicio_id, self.cb_vehiculo.get(),
            patente, fecha.isoformat(), self.cb_hora.get(),
        )
        if resultado is not None:
            messagebox.showinfo("Listo", "Turno agendado.")
            self.var_patente.set("")
            self.refrescar_turnos()

    def guardar_edicion_turno(self):
        if not (self.cb_cliente.get() and self.cb_servicio.get() and self.cb_vehiculo.get() and self.cb_hora.get()):
            messagebox.showwarning("Atención", "Completá cliente, servicio, vehículo y hora.")
            return
        patente = self.var_patente.get().strip().upper().replace(" ", "").replace("-", "")
        if not PATENTE_RE.match(patente):
            messagebox.showwarning("Atención", "La patente debe tener 6 o 7 letras/números (ej. ABC123 o AB123CD).")
            return
        try:
            fecha = datetime.strptime(self.var_fecha.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            messagebox.showwarning("Atención", "La fecha debe tener formato AAAA-MM-DD.")
            return
        if fecha < date.today():
            messagebox.showwarning("Atención", "No se pueden agendar turnos en fechas pasadas.")
            return
        cliente_id = self.clientes_ids[self.cb_cliente.current()]
        servicio_id = self.servicios_ids[self.cb_servicio.current()]
        if self._seguro(
            db.editar_turno, self.edit_turno_id, cliente_id, servicio_id,
            self.cb_vehiculo.get(), patente, fecha.isoformat(), self.cb_hora.get(),
        ) is not None:
            self.cancelar_edicion_turno()
            self.refrescar_todo()

    def cancelar_edicion_turno(self):
        self.edit_turno_id = None
        self.var_patente.set("")
        self.var_fecha.set(date.today().isoformat())
        self.cb_hora.set("")
        self.btn_agendar.config(text="Agendar turno", command=self.agendar)
        self.btn_turno_cancelar.pack_forget()

    def editar_turno_sel(self):
        sel = self.tree_turnos.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un turno.")
            return
        valores = self.tree_turnos.item(sel[0])["values"]
        turno_id = valores[0]
        # Buscar los objetos cliente/servicio por nombre para setear los combos
        nombre_cliente = valores[3]
        nombre_servicio = valores[6]
        if nombre_cliente in [c["nombre"] for c in self._seguro(db.listar_clientes) or []]:
            idx = [c["nombre"] for c in self._seguro(db.listar_clientes) or []].index(nombre_cliente)
            self.cb_cliente.current(idx)
        if nombre_servicio in [s["nombre"] for s in self._seguro(db.listar_servicios) or []]:
            idx = [s["nombre"] for s in self._seguro(db.listar_servicios) or []].index(nombre_servicio)
            self.cb_servicio.current(idx)
        self.cb_vehiculo.set(valores[4])
        self.var_patente.set(valores[5])
        self.var_fecha.set(valores[1])
        self.cb_hora.set(valores[2])
        self.edit_turno_id = turno_id
        self.btn_agendar.config(text="Guardar cambios", command=self.guardar_edicion_turno)
        self.btn_turno_cancelar.pack(side="left", padx=5)

    def cambiar_estado(self, estado):
        sel = self.tree_turnos.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un turno.")
            return
        turno_id = self.tree_turnos.item(sel[0])["values"][0]
        self._seguro(db.cambiar_estado, turno_id, estado)
        self.refrescar_turnos()

    def refrescar_turnos(self):
        filtro = self.var_filtro.get().strip() or None
        if filtro:
            try:
                datetime.strptime(filtro, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Atención", "El filtro debe tener formato AAAA-MM-DD.")
                return
        filas = self._seguro(db.listar_turnos, filtro) or []
        self.tree_turnos.delete(*self.tree_turnos.get_children())
        for t in filas:
            self.tree_turnos.insert("", "end", values=(
                t["id"], t["fecha"], t["hora"], t["cliente"], t["vehiculo"],
                t["patente"], t["servicio"], t["estado"]))

    def generar_informe_pdf(self):
        """Genera un PDF con los turnos del día de hoy."""
        hoy = date.today().isoformat()
        filas = self._seguro(db.listar_turnos, hoy) or []
        if not filas:
            messagebox.showinfo("Informe PDF", f"No hay turnos registrados para el día {hoy}.")
            return
        from tkinter import filedialog
        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialname=f"informe_turnos_{hoy}.pdf",
            title="Guardar informe de turnos del día",
        )
        if not ruta:
            return
        try:
            _escribir_pdf_turnos(ruta, hoy, filas)
            messagebox.showinfo("Informe PDF", f"Informe guardado en:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar el PDF:\n{e}")

    # ---------- pestaña clientes ----------


    def _armar_clientes(self):
        f = self.tab_clientes
        form = ttk.LabelFrame(f, text="Nuevo cliente")
        form.pack(fill="x", padx=8, pady=8)
        self.var_cnombre, self.var_ctel = tk.StringVar(), tk.StringVar()
        ttk.Label(form, text="Nombre").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(form, textvariable=self.var_cnombre, width=28).grid(row=0, column=1)
        ttk.Label(form, text="Teléfono").grid(row=0, column=2, padx=5)
        ttk.Entry(form, textvariable=self.var_ctel, width=20).grid(row=0, column=3)
        self.btn_cliente_accion = ttk.Button(form, text="Agregar", command=self.agregar_cliente)
        self.btn_cliente_accion.grid(row=0, column=4, padx=10)
        self.btn_cliente_cancelar = ttk.Button(form, text="Cancelar edición", command=self.cancelar_edicion_cliente)
        self.btn_cliente_cancelar.grid(row=0, column=5, padx=5)
        self.btn_cliente_cancelar.grid_remove()

        frame, self.tree_clientes = self._tabla(f, [("id", "ID", 40), ("nombre", "Nombre", 300), ("telefono", "Teléfono", 160)])
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(f, text="Editar seleccionado", command=self.editar_cliente_sel).pack(anchor="w", padx=8, pady=(0, 2))
        ttk.Button(f, text="Eliminar seleccionado", command=self.eliminar_cliente).pack(anchor="w", padx=8, pady=(0, 8))

    def agregar_cliente(self):
        if self.edit_cliente_id is not None:
            self.guardar_edicion_cliente()
            return
        nombre, tel = self.var_cnombre.get().strip(), self.var_ctel.get().strip()
        if not nombre or not tel:
            messagebox.showwarning("Atención", "Completá nombre y teléfono.")
            return
        if self._seguro(db.agregar_cliente, nombre, tel) is not None:
            self.var_cnombre.set("")
            self.var_ctel.set("")
            self.refrescar_clientes()

    def guardar_edicion_cliente(self):
        nombre, tel = self.var_cnombre.get().strip(), self.var_ctel.get().strip()
        if not nombre or not tel:
            messagebox.showwarning("Atención", "Completá nombre y teléfono.")
            return
        if self._seguro(db.editar_cliente, self.edit_cliente_id, nombre, tel) is not None:
            self.cancelar_edicion_cliente()
            self.refrescar_todo()

    def cancelar_edicion_cliente(self):
        self.edit_cliente_id = None
        self.var_cnombre.set("")
        self.var_ctel.set("")
        self.btn_cliente_accion.config(text="Agregar", command=self.agregar_cliente)
        self.btn_cliente_cancelar.grid_remove()

    def editar_cliente_sel(self):
        sel = self.tree_clientes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un cliente.")
            return
        cid, nombre, tel = self.tree_clientes.item(sel[0])["values"]
        self.edit_cliente_id = cid
        self.var_cnombre.set(nombre)
        self.var_ctel.set(tel)
        self.btn_cliente_accion.config(text="Guardar cambios", command=self.guardar_edicion_cliente)
        self.btn_cliente_cancelar.grid()

    def eliminar_cliente(self):
        sel = self.tree_clientes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un cliente.")
            return
        cid = self.tree_clientes.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirmar", "Â¿Eliminar el cliente seleccionado?"):
            self._seguro(db.eliminar_cliente, cid)
            self.refrescar_clientes()

    def refrescar_clientes(self):
        filas = self._seguro(db.listar_clientes) or []
        self.tree_clientes.delete(*self.tree_clientes.get_children())
        for c in filas:
            self.tree_clientes.insert("", "end", values=(c["id"], c["nombre"], c["telefono"]))
        self.clientes_ids = [c["id"] for c in filas]
        self.cb_cliente["values"] = [c["nombre"] for c in filas]

    # ---------- pestaña servicios ----------
    def _armar_servicios(self):
        f = self.tab_servicios
        form = ttk.LabelFrame(f, text="Nuevo servicio")
        form.pack(fill="x", padx=8, pady=8)
        self.var_snombre, self.var_sdur, self.var_sprecio = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(form, text="Nombre").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(form, textvariable=self.var_snombre, width=24).grid(row=0, column=1)
        ttk.Label(form, text="Duración (min)").grid(row=0, column=2, padx=5)
        ttk.Entry(form, textvariable=self.var_sdur, width=8).grid(row=0, column=3)
        ttk.Label(form, text="Precio").grid(row=0, column=4, padx=5)
        ttk.Entry(form, textvariable=self.var_sprecio, width=10).grid(row=0, column=5)
        self.btn_servicio_accion = ttk.Button(form, text="Agregar", command=self.agregar_servicio)
        self.btn_servicio_accion.grid(row=0, column=6, padx=10)
        self.btn_servicio_cancelar = ttk.Button(form, text="Cancelar edición", command=self.cancelar_edicion_servicio)
        self.btn_servicio_cancelar.grid(row=0, column=7, padx=5)
        self.btn_servicio_cancelar.grid_remove()

        frame, self.tree_servicios = self._tabla(f, [
            ("id", "ID", 40), ("nombre", "Nombre", 320), ("duracion", "Duración (min)", 120), ("precio", "Precio", 100)])
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Button(f, text="Editar seleccionado", command=self.editar_servicio_sel).pack(anchor="w", padx=8, pady=(0, 2))
        ttk.Button(f, text="Eliminar seleccionado", command=self.eliminar_servicio).pack(anchor="w", padx=8, pady=(0, 8))

    def agregar_servicio(self):
        if self.edit_servicio_id is not None:
            self.guardar_edicion_servicio()
            return
        nombre = self.var_snombre.get().strip()
        try:
            dur = int(self.var_sdur.get())
            precio = float(self.var_sprecio.get())
            if not nombre or dur <= 0 or precio < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Atención", "Revisá nombre, duración (entero > 0) y precio (número).")
            return
        if self._seguro(db.agregar_servicio, nombre, dur, precio) is not None:
            for v in (self.var_snombre, self.var_sdur, self.var_sprecio):
                v.set("")
            self.refrescar_servicios()

    def guardar_edicion_servicio(self):
        nombre = self.var_snombre.get().strip()
        try:
            dur = int(self.var_sdur.get())
            precio = float(self.var_sprecio.get())
            if not nombre or dur <= 0 or precio < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Atención", "Revisá nombre, duración (entero > 0) y precio (número).")
            return
        if self._seguro(db.editar_servicio, self.edit_servicio_id, nombre, dur, precio) is not None:
            self.cancelar_edicion_servicio()
            self.refrescar_todo()

    def cancelar_edicion_servicio(self):
        self.edit_servicio_id = None
        self.var_snombre.set("")
        self.var_sdur.set("")
        self.var_sprecio.set("")
        self.btn_servicio_accion.config(text="Agregar", command=self.agregar_servicio)
        self.btn_servicio_cancelar.grid_remove()

    def editar_servicio_sel(self):
        sel = self.tree_servicios.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un servicio.")
            return
        sid, nombre, dur, precio = self.tree_servicios.item(sel[0])["values"]
        self.edit_servicio_id = sid
        self.var_snombre.set(nombre)
        self.var_sdur.set(dur)
        self.var_sprecio.set(precio)
        self.btn_servicio_accion.config(text="Guardar cambios", command=self.guardar_edicion_servicio)
        self.btn_servicio_cancelar.grid()

    def eliminar_servicio(self):
        sel = self.tree_servicios.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un servicio.")
            return
        sid = self.tree_servicios.item(sel[0])["values"][0]
        if messagebox.askyesno("Confirmar", "Â¿Eliminar el servicio seleccionado?"):
            self._seguro(db.eliminar_servicio, sid)
            self.refrescar_servicios()

    def refrescar_servicios(self):
        filas = self._seguro(db.listar_servicios) or []
        self.tree_servicios.delete(*self.tree_servicios.get_children())
        for s in filas:
            self.tree_servicios.insert("", "end", values=(s["id"], s["nombre"], s["duracion_min"], f'{s["precio"]:.2f}'))
        self.servicios_ids = [s["id"] for s in filas]
        self.cb_servicio["values"] = [s["nombre"] for s in filas]

    def refrescar_todo(self):
        self.clientes_ids, self.servicios_ids = [], []
        self.refrescar_clientes()
        self.refrescar_servicios()
        self.refrescar_turnos()


if __name__ == "__main__":
    db.inicializar()
    App().mainloop()

def _pdf_escape(texto):
    """Escapa un texto para incluirlo en una cadena de PDF."""
    t = str(texto)
    t = t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return t

def _pdf_texto_lineas(lineas, x, y, tamaño=10, interlineado=12):
    """Construye el contenido de una página con varias líneas de texto."""
    partes = [f"BT /F1 {tamaño} Tf {x} {y} Td"]
    for linea in lineas:
        partes.append(f"({_pdf_escape(linea)}) Tj")
        partes.append(f"0 -{interlineado} Td")
    partes.append("ET")
    return "\n".join(partes)

def _escribir_pdf_turnos(ruta, fecha, filas):
    """Escribe un PDF válido (mínimo, solo stdlib) con el listado de turnos."""
    # Cabecera y filas de la tabla
    ancho_col = [30, 55, 40, 90, 55, 60, 110, 50]
    columnas = ["ID", "Fecha", "Hora", "Cliente", "Vehículo", "Patente", "Servicio", "Estado"]

    lineas_titulo = [
        "INFORME DE TURNOS - LAVADERO DE AUTOS",
        f"Fecha: {fecha}",
        f"Cantidad de turnos: {len(filas)}",
        "",
    ]
    lineas_encabezado = [
        " | ".join(columnas[i].ljust(ancho_col[i] // 3) for i in range(len(columnas))),
        "-" * sum(ancho_col) // 3,
    ]
    lineas_datos = []
    for t in filas:
        valores = [str(t["id"]), t["fecha"], t["hora"], t["cliente"], t["vehiculo"],
                   t["patente"], t["servicio"], t["estado"]]
        lineas_datos.append(" | ".join(valores[i][: ancho_col[i] // 3] for i in range(len(columnas))))
    lineas_datos.append("")
    lineas_datos.append("Generado por Turnero - Lavadero de autos")

    contenido = _pdf_texto_lineas(lineas_titulo, 50, 742, tamaño=12, interlineado=14)
    contenido += "\n"
    contenido += _pdf_texto_lineas(lineas_encabezado, 50, 700, tamaño=9, interlineado=11)
    contenido += "\n"
    contenido += _pdf_texto_lineas(lineas_datos, 50, 670, tamaño=9, interlineado=11)

    # Construcción mínima del PDF (solo stdlib)
    objetos = []

    def obj(cuerpo):
        objetos.append(cuerpo)
        return len(objetos)

    id_contenido = obj(f"<< /Length {len(contenido.encode("latin-1"))} >>\nstream\n{contenido}\nendstream")
    id_fuente = obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    id_recursos = obj(f"<< /Font << /F1 {id_fuente} 0 R >> >>")
    id_pagina = obj(
        f"<< /Type /Page /Parent 3 0 R /Resources {id_recursos} 0 R /Contents {id_contenido} 0 R >>"
    )
    id_paginas = obj(f"<< /Type /Pages /Kids [{id_pagina} 0 R] /Count 1 >>")
    id_catalogo = obj(f"<< /Type /Catalog /Pages {id_paginas} 0 R >>")

    # xref
    xref_offsets = []
    salida = []
    salida.append("%PDF-1.4")
    for i, cuerpo in enumerate(objetos, start=1):
        xref_offsets.append(len("".join(salida)))
        salida.append(f"{i} 0 obj\n{cuerpo}\nendobj\n")
    xref_inicio = len("".join(salida))
    salida.append("xref\n")
    salida.append(f"0 {len(objetos) + 1}\n")
    salida.append("0000000000 65535 f \n")
    for off in xref_offsets:
        salida.append(f"{off:010d} 00000 n \n")
    salida.append("trailer\n")
    salida.append(f"<< /Size {len(objetos) + 1} /Root {id_catalogo} 0 R >>\n")
    salida.append("startxref\n")
    salida.append(f"{xref_inicio}\n")
    salida.append("%%EOF\n")

    with open(ruta, "wb") as f:
        f.write("".join(salida).encode("latin-1"))

