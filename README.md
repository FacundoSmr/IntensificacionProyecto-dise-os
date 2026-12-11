# Turnero para lavadero de autos (SQLite)

Aplicativo de escritorio para gestionar turnos de lavado, clientes y servicios.
Tecnologías: Python, Tkinter y SQLite (incluidos en Python, no hay que instalar nada).

## Puesta en marcha
1. Ejecutar: `python main.py`
2. La primera vez se crea solo el archivo `turnos.db` con las tablas y cuatro servicios de ejemplo.

## Funciones
- Alta, listado y baja de clientes y servicios.
- Agendar turnos con vehículo (auto, camioneta o moto) y patente.
- Valida la fecha, la patente y no permite dos lavados en el mismo día y horario.
- Estados del turno: pendiente, en proceso, terminado y cancelado (terminado y cancelado liberan el horario).
- Filtro de turnos por fecha.
- No deja eliminar clientes o servicios que ya tienen turnos.

## Estructura
```
lavadero-app/
├── main.py              # Interfaz Tkinter
├── db.py                # Acceso a SQLite
├── tests/test_db.py     # Pruebas de la capa de datos
├── docs/                # Requisitos y prompts para Cline
├── .clinerules/         # Reglas del proyecto para Cline
└── .gitignore
```

## Pruebas
```
python -m unittest discover -s tests -v
```
