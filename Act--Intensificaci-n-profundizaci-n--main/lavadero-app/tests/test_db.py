"""Pruebas de la capa de datos. Ejecutar con: python -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402


class PruebasDB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.original = db.DB_PATH
        db.DB_PATH = os.path.join(self.tmp.name, "test.db")
        db.inicializar()
        self.cliente = db.agregar_cliente("Ana", "2291123456")
        self.servicio = db.listar_servicios()[0]["id"]

    def tearDown(self):
        db.DB_PATH = self.original
        self.tmp.cleanup()

    def agendar(self, vehiculo="Auto", patente="ABC123", fecha="2030-01-01", hora="09:00"):
        return db.agendar_turno(self.cliente, self.servicio, vehiculo, patente, fecha, hora)

    def test_inicializar_carga_servicios(self):
        self.assertGreaterEqual(len(db.listar_servicios()), 1)

    def test_agendar_y_horario_ocupado(self):
        self.agendar()
        self.assertTrue(db.horario_ocupado("2030-01-01", "09:00"))
        with self.assertRaises(ValueError):
            self.agendar(vehiculo="Moto", patente="XYZ789")

    def test_terminar_o_cancelar_libera_horario(self):
        tid = self.agendar()
        db.cambiar_estado(tid, "en proceso")
        self.assertTrue(db.horario_ocupado("2030-01-01", "09:00"))
        db.cambiar_estado(tid, "terminado")
        self.assertFalse(db.horario_ocupado("2030-01-01", "09:00"))
        tid2 = self.agendar()
        db.cambiar_estado(tid2, "cancelado")
        self.assertFalse(db.horario_ocupado("2030-01-01", "09:00"))

    def test_estado_invalido(self):
        tid = self.agendar()
        with self.assertRaises(ValueError):
            db.cambiar_estado(tid, "inexistente")

    def test_no_elimina_cliente_ni_servicio_con_turnos(self):
        self.agendar()
        with self.assertRaises(ValueError):
            db.eliminar_cliente(self.cliente)
        with self.assertRaises(ValueError):
            db.eliminar_servicio(self.servicio)

    def test_filtro_por_fecha(self):
        self.agendar()
        self.agendar(vehiculo="Camioneta", patente="AB123CD", fecha="2030-01-02", hora="10:00")
        self.assertEqual(len(db.listar_turnos()), 2)
        filas = db.listar_turnos("2030-01-02")
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["patente"], "AB123CD")

    def test_telefono_max_10_digitos(self):
        self.assertRaises(ValueError, db.agregar_cliente, "Luis", "12345678901")
        self.assertRaises(ValueError, db.agregar_cliente, "Luis", "abc1234567")
        self.assertRaises(ValueError, db.agregar_cliente, "Luis", "2291-1234")
        cid = db.agregar_cliente("Luis", "2291123456")
        self.assertRaises(ValueError, db.editar_cliente, cid, "Luis", "12345678901")
        self.assertRaises(ValueError, db.editar_cliente, cid, "Luis", "abc1234567")

    def test_editar_cliente(self):
        cid = db.agregar_cliente("Ana", "2291123456")
        db.editar_cliente(cid, "Ana García", "33344455")
        filas = db.listar_clientes()
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["nombre"], "Ana García")
        self.assertEqual(filas[0]["telefono"], "33344455")

    def test_editar_servicio(self):
        sid = db.agregar_servicio("Lavado rápido", 20, 5000)
        db.editar_servicio(sid, "Lavado exprés", 25, 6000)
        filas = db.listar_servicios()
        self.assertEqual(len(filas), 5)
        mod = next(s for s in filas if s["id"] == sid)
        self.assertEqual(mod["nombre"], "Lavado exprés")
        self.assertEqual(mod["duracion_min"], 25)
        self.assertEqual(mod["precio"], 6000)

    def test_editar_turno_libera_horario_propio(self):
        tid = self.agendar()
        otro = db.agendar_turno(self.cliente, self.servicio, "Moto", "XYZ789", "2030-01-01", "10:00")
        db.editar_turno(tid, self.cliente, self.servicio, "Auto", "ABC123", "2030-01-01", "11:00")
        self.assertTrue(db.horario_ocupado("2030-01-01", "11:00"))
        self.assertFalse(db.horario_ocupado("2030-01-01", "09:00", excluir_id=tid))


if __name__ == "__main__":
    unittest.main()
