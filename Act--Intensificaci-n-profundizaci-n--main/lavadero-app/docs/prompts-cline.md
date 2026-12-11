# Prompts para Cline (usar en orden, empezando cada uno en modo Plan)

## 1. Base de datos
Leé docs/requisitos.md y las reglas de .clinerules. Creá la rama feature/base-de-datos.
Creá db.py con SQLite: creación automática de tablas (clientes, servicios, turnos),
claves foráneas activadas, servicios de ejemplo de lavadero si la tabla está vacía y las
funciones de alta, baja y listado de clientes y servicios, y de agendar, listar y cambiar
estado de turnos (con vehículo y patente). Agregá en tests/ pruebas con unittest sobre una
base temporal. Corré las pruebas y hacé el commit.

## 2. Clientes y servicios
Creá la rama feature/abm. En main.py armá la ventana principal con ttk.Notebook y las
pestañas Clientes y Servicios, cada una con formulario, tabla (Treeview) y botón Eliminar.
Validá los datos y mostrá los errores con messagebox. Explicame cómo probarla y hacé el
commit cuando te lo confirme.

## 3. Turnos
Creá la rama feature/turnos. Agregá la pestaña Turnos: combos de cliente, servicio, vehículo
(Auto, Camioneta, Moto) y hora (08:00 a 17:30 cada 30 min), campos de patente y fecha, botón
Agendar turno y tabla de turnos con botones Iniciar lavado, Marcar terminado y Cancelar
turno. Hacé el commit al terminar.

## 4. Validaciones y filtro
Creá la rama feature/validaciones. Validá la fecha (AAAA-MM-DD y no pasada), la patente
(6 o 7 letras/números) y rechazá turnos en un horario ya ocupado por un turno pendiente
o en proceso. Agregá filtro por fecha y botón "Ver todos". Agregá pruebas y hacé el commit.

## 5. Documentación
Creá la rama docs/readme. Escribí el README con descripción, funciones, cómo ejecutar,
estructura de carpetas y cómo correr las pruebas. Hacé el commit.
