# Requisitos: aplicativo de turnos (lavadero de autos)

- Aplicación de escritorio con ventana, hecha en Python con Tkinter (ttk).
- Base de datos SQLite (archivo turnos.db), con todo el acceso a datos aislado en db.py.
- Entidades: clientes (nombre, teléfono), servicios (nombre, duración en minutos, precio),
  turnos (cliente, servicio, vehículo, patente, fecha, hora, estado).
- Vehículos: Auto, Camioneta, Moto. Patente de 6 o 7 letras/números.
- Estados de turno: pendiente, en proceso, terminado, cancelado.
- Funciones: alta, listado y baja de clientes y servicios; agendar turnos; listado con filtro
  por fecha; cambiar estado (iniciar lavado, marcar terminado, cancelar).
- Validaciones: fecha AAAA-MM-DD y no pasada; patente válida; no permitir dos turnos activos
  (pendiente o en proceso) en la misma fecha y hora; campos obligatorios; no borrar clientes
  ni servicios con turnos.
- Interfaz con pestañas: Turnos, Clientes, Servicios.
- Horario de atención: 08:00 a 17:30, turnos cada 30 minutos.
