from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "dashboard" / "scripts"))

import configurar_modelo  # noqa: E402
from sofia_bots import config as config_mod  # noqa: E402
from sofia_bots import dashboard_pipeline  # noqa: E402
from sofia_bots import scheduler_manager  # noqa: E402


class HoraTest(unittest.TestCase):
    def test_acepta_formatos_validos(self):
        self.assertEqual(config_mod.normalizar_hora("6:30"), "06:30")
        self.assertEqual(config_mod.normalizar_hora("06:30"), "06:30")
        self.assertEqual(config_mod.normalizar_hora(" 23:59 "), "23:59")
        self.assertEqual(config_mod.normalizar_hora("0:00"), "00:00")

    def test_rechaza_formatos_invalidos(self):
        for valor in ("24:00", "06:60", "6-30", "", "abc", "06:3"):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    config_mod.normalizar_hora(valor)


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "config.json"

    def test_crea_config_con_defaults(self):
        ruta = config_mod.ensure_config(self.path)
        self.assertTrue(ruta.exists())
        datos = config_mod.cargar_config(self.path)
        self.assertEqual(datos["hora_ejecucion"], "13:00")
        self.assertEqual(datos["reintentos_minutos"], [5, 15, 30])
        self.assertTrue(datos["modo_diario_activo"])
        self.assertTrue(datos["headless"])

    def test_guarda_y_normaliza(self):
        datos = {
            "hora_ejecucion": "6:05",
            "reintentos_minutos": [5, "15", 0, -3, 30],
            "conservar_historico_dias": 99999,
            "modo_diario_activo": False,
        }
        config_mod.guardar_config(datos, self.path)
        leido = config_mod.cargar_config(self.path)
        self.assertEqual(leido["hora_ejecucion"], "06:05")
        self.assertEqual(leido["reintentos_minutos"], [5, 15, 30])
        self.assertEqual(leido["conservar_historico_dias"], 3650)
        self.assertFalse(leido["modo_diario_activo"])

    def test_prioriza_variable_de_entorno(self):
        datos = config_mod.normalizar_config({"ruta_destino": "C:\\otra\\ruta"})
        with patch.dict(os.environ, {"INASISTENCIAS_SALIDA": "C:\\temp\\salida"}):
            self.assertEqual(
                config_mod.resolver_ruta_destino(datos),
                Path("C:\\temp\\salida"),
            )

    def test_ruta_relativa_desde_home(self):
        datos = config_mod.normalizar_config({"ruta_destino": "Desktop/Inasistencias"})
        with patch.dict(os.environ, {"INASISTENCIAS_SALIDA": ""}):
            self.assertEqual(
                config_mod.resolver_ruta_destino(datos),
                Path.home() / "Desktop" / "Inasistencias",
            )


class ModeloTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.modelo = Path(self.temp.name) / "Modelo.SemanticModel"
        (self.modelo / "definition").mkdir(parents=True)
        self.tmdl = self.modelo / "definition" / "expressions.tmdl"
        self.tmdl.write_text(
            'expression RutaDatos = "C:\\viejo\\processed" meta [IsParameterQuery=true]\n'
            "\tannotation PBI_ResultType = Text\n"
            'expression RutaDatosRestringidos = "C:\\viejo\\restricted" meta [IsParameterQuery=true]\n'
            "\tannotation PBI_ResultType = Text\n",
            encoding="utf-8",
        )

    def test_reemplaza_y_es_idempotente(self):
        datos = Path(self.temp.name) / "data" / "processed"
        restringidos = Path(self.temp.name) / "data" / "restricted"
        primero = configurar_modelo.configurar(self.modelo, datos, restringidos)
        self.assertTrue(primero["cambio"])
        texto = self.tmdl.read_text(encoding="utf-8")
        self.assertIn(str(datos), texto)
        self.assertIn(str(restringidos), texto)
        self.assertNotIn("C:\\viejo", texto)

        segundo = configurar_modelo.configurar(self.modelo, datos, restringidos)
        self.assertFalse(segundo["cambio"])

    def test_dry_run_no_escribe(self):
        antes = self.tmdl.read_text(encoding="utf-8")
        resultado = configurar_modelo.configurar(
            self.modelo,
            Path(self.temp.name) / "nuevo",
            Path(self.temp.name) / "restringido",
            dry_run=True,
        )
        self.assertTrue(resultado["cambio"])
        self.assertEqual(self.tmdl.read_text(encoding="utf-8"), antes)


class HistoricoTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.raiz = Path(self.temp.name)
        self.historico = self.raiz / "historico"
        self.historico.mkdir()
        for dia in ("20260101", "20260102", "20260103"):
            (self.historico / f"Inasistencias_{dia}.xls").write_text("x", encoding="utf-8")
        self.fuente = self.raiz / "Inasistencias.xls"
        self.fuente.write_text("contenido", encoding="utf-8")

    def test_copia_y_poda(self):
        with patch.object(
            dashboard_pipeline, "cargar_config", return_value={"reintentos_minutos": []}
        ):
            copia = dashboard_pipeline.archivar_reporte(
                self.fuente, destino=self.raiz, conservar=2
            )
        self.assertTrue(copia.exists())
        archivos = sorted(self.historico.glob("Inasistencias_*.xls"))
        self.assertEqual(len(archivos), 2)
        self.assertIn(copia, archivos)


class EntornoTest(unittest.TestCase):
    def test_entorno_define_rutas_del_dashboard(self):
        with tempfile.TemporaryDirectory() as temp:
            raiz = Path(temp) / "Inasistencias"
            destino = raiz / "Dashboard"
            entorno = dashboard_pipeline._entorno(raiz / "Inasistencias.xls", destino)
            self.assertEqual(entorno["INASISTENCIAS_DASHBOARD_DATA"], str(destino / "data" / "processed"))
            self.assertEqual(entorno["INASISTENCIAS_SALIDA"], str(raiz))

    def test_python_del_proyecto_existe(self):
        ruta = dashboard_pipeline.python_para_dashboard()
        self.assertTrue(ruta.exists(), ruta)

    def test_usa_runtime_portatil_si_no_hay_venv(self):
        with tempfile.TemporaryDirectory() as temp:
            raiz = Path(temp)
            runtime = raiz / "runtime" / "python.exe"
            runtime.parent.mkdir()
            runtime.write_text("", encoding="utf-8")
            with patch.object(dashboard_pipeline, "PROJECT_ROOT", raiz), patch.object(
                dashboard_pipeline.sys, "frozen", True, create=True
            ), patch.dict(os.environ, {"SOFIABOT_PYTHON": ""}):
                self.assertEqual(dashboard_pipeline.python_para_dashboard(), runtime)


class ProgramacionTest(unittest.TestCase):
    """La ruta del lanzador no debe partirse en la accion de la tarea."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.raiz = Path(self.temp.name) / "Software con codex"
        self.raiz.mkdir()
        self.bat = self.raiz / "ejecutar_inasistencias_diaria.bat"
        self.bat.write_text("@echo off\n", encoding="utf-8")

    @staticmethod
    def _ok() -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=[], returncode=0, stdout="OK", stderr="")

    def _programar(self, bat: Path):
        with patch.object(
            scheduler_manager, "cargar_config", return_value={"nombre_tarea": "Prueba"}
        ), patch.object(scheduler_manager, "guardar_config"), patch.object(
            scheduler_manager, "_crear_con_powershell", return_value=self._ok()
        ) as powershell, patch.object(
            scheduler_manager, "_crear_con_schtasks", return_value=self._ok()
        ) as schtasks, patch.object(
            scheduler_manager, "_accion_coincide", return_value=True
        ):
            resultado = scheduler_manager.programar_tarea_diaria("13:00", bat=bat)
        return resultado, powershell, schtasks

    def test_ruta_con_espacios_usa_powershell(self):
        resultado, powershell, schtasks = self._programar(self.bat)
        self.assertEqual(resultado["metodo"], "powershell")
        powershell.assert_called_once()
        schtasks.assert_not_called()

    def test_ruta_sin_espacios_usa_schtasks(self):
        bat = Path(self.temp.name) / "ejecutar.bat"
        bat.write_text("@echo off\n", encoding="utf-8")
        resultado, powershell, schtasks = self._programar(bat)
        self.assertEqual(resultado["metodo"], "schtasks")
        schtasks.assert_called_once()
        powershell.assert_not_called()


if __name__ == "__main__":
    unittest.main()
