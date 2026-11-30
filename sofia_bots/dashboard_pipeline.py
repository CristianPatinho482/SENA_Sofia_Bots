from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from sofia_bots.config import cargar_config, resolver_ruta_destino
from sofia_bots.settings import PROJECT_ROOT

LOG = logging.getLogger(__name__)

DASHBOARD_SOURCE = PROJECT_ROOT / "dashboard"
PBIP_NAME = "Reporte_Inasistencias_ASTIN.pbip"
MODEL_NAME = "CaracterizacionAprendicesASTIN.SemanticModel"
REPORT_NAME = "CaracterizacionAprendicesASTIN.Report"
ESTADO_NAME = "estado_actualizacion.json"

_IGNORAR = {
    ".pbi",
    "__pycache__",
    "cache.abf",
    "localSettings.json",
}


class DashboardError(RuntimeError):
    """Falla controlada del despliegue o de la actualización del tablero."""


def _ignorar_copia(_directorio: str, nombres: list[str]) -> set[str]:
    return {
        nombre
        for nombre in nombres
        if nombre in _IGNORAR
        or nombre.endswith(".pbix")
        or nombre.endswith(".pyc")
    }


def python_para_dashboard() -> Path:
    """Devuelve un intérprete capaz de ejecutar los scripts del tablero.

    El .exe de PyInstaller no puede ejecutar scripts sueltos. Por eso el
    despliegue usa el ``.venv`` del proyecto o, en su defecto, el Python que
    esté ejecutando la aplicación.
    """
    override = os.getenv("SOFIABOT_PYTHON", "").strip()
    if override:
        ruta = Path(override)
        if ruta.exists():
            return ruta
        raise DashboardError(f"SOFIABOT_PYTHON apunta a un archivo inexistente: {ruta}")

    venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return venv_python

    # Paquete portatil: runtime propio junto al ejecutable.
    runtime_python = PROJECT_ROOT / "runtime" / "python.exe"
    if runtime_python.exists():
        return runtime_python

    if not getattr(sys, "frozen", False):
        return Path(sys.executable)

    raise DashboardError(
        "No se encontró un Python para el tablero. Se buscó .venv\\Scripts\\python.exe "
        "y runtime\\python.exe. Ejecute el bot desde la carpeta del proyecto, use el "
        "paquete portatil o defina SOFIABOT_PYTHON."
    )


def dashboard_destino(config: dict | None = None) -> Path:
    """Carpeta del PBIP desplegado dentro de la carpeta operativa."""
    datos = config or cargar_config()
    override = os.getenv("INASISTENCIAS_DASHBOARD_DIR", "").strip()
    if override:
        return Path(override)
    return resolver_ruta_destino(datos) / "Dashboard"


def _leeme(destino: Path) -> str:
    return f"""TABLERO DE INASISTENCIAS - CENTRO ASTIN
=======================================

Este tablero se actualiza solo todos los días con el bot de Sofía Plus.

CÓMO ABRIRLO
------------
1. Abra "{PBIP_NAME}" con Power BI Desktop.
2. Cuando el proceso diario termine, use Inicio > Actualizar.
3. El archivo de datos está en:
   {destino / 'data' / 'processed'}

QUÉ SE ACTUALIZA AUTOMÁTICAMENTE
--------------------------------
- Inasistencias.xls (carpeta padre de este Dashboard).
- Los CSV del modelo estrella en data\\processed.
- El histórico diario en ..\\historico.
- Los portales HTML en outputs.

QUÉ NO SE AUTOMATIZA
--------------------
Power BI Desktop no se refresca solo porque cambien los CSV. Después de cada
ejecución diaria debe abrir el PBIP y usar Inicio > Actualizar. Si el modelo ya
estaba abierto, cierre Power BI antes de una redespliegue del tablero.

DATOS SENSIBLES
---------------
data\\restricted contiene nombres de aprendices. No comparta esa carpeta ni los
portales de outputs fuera del equipo autorizado.

Registro de ejecuciones: logs\\ejecucion_diaria.log en la carpeta del proyecto
del bot (no dentro de esta carpeta).
"""


def _escribir_lanzador(raiz: Path, destino: Path) -> Path:
    lanzador = raiz / "Abrir Dashboard Power BI.bat"
    contenido = (
        "@echo off\r\n"
        "setlocal\r\n"
        f'start "" "{destino / PBIP_NAME}"\r\n'
        "endlocal\r\n"
    )
    lanzador.write_text(contenido, encoding="utf-8", newline="")
    return lanzador


def desplegar_dashboard(
    destino: Path | None = None,
    *,
    forzar: bool = False,
) -> dict[str, Path]:
    """Copia el PBIP, el modelo y el reporte a la carpeta operativa.

    Solo copia definiciones: nunca copia ``data``, ``outputs`` ni cachés de
    Power BI. Es idempotente y no toca los CSV ya generados.
    """
    origen = DASHBOARD_SOURCE
    faltantes = [
        nombre
        for nombre in (PBIP_NAME, MODEL_NAME, REPORT_NAME)
        if not (origen / nombre).exists()
    ]
    if faltantes:
        raise DashboardError(
            "Falta el tablero versionado en dashboard/: " + ", ".join(faltantes)
        )

    config = cargar_config()
    raiz = resolver_ruta_destino(config)
    destino = Path(destino) if destino is not None else raiz / "Dashboard"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (destino / "data" / "restricted").mkdir(parents=True, exist_ok=True)
    (destino / "outputs").mkdir(parents=True, exist_ok=True)

    copiado_pbip = destino / PBIP_NAME
    shutil.copy2(origen / PBIP_NAME, copiado_pbip)

    for nombre in (MODEL_NAME, REPORT_NAME):
        target = destino / nombre
        if forzar and target.exists():
            shutil.rmtree(target)
        shutil.copytree(
            origen / nombre,
            target,
            ignore=_ignorar_copia,
            dirs_exist_ok=True,
        )

    python = python_para_dashboard()
    configurador = origen / "scripts" / "configurar_modelo.py"
    resultado = subprocess.run(
        [
            str(python),
            str(configurador),
            "--modelo",
            str(destino / MODEL_NAME),
            "--datos",
            str(destino / "data" / "processed"),
            "--restringidos",
            str(destino / "data" / "restricted"),
        ],
        cwd=str(origen),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if resultado.returncode != 0:
        raise DashboardError(
            "No se pudieron configurar las rutas del modelo:\n"
            f"{resultado.stdout}\n{resultado.stderr}"
        )

    (destino / "LEEME.txt").write_text(_leeme(destino), encoding="utf-8")
    lanzador = _escribir_lanzador(raiz, destino)
    LOG.info("Tablero desplegado en %s", destino)
    return {
        "raiz": raiz,
        "dashboard": destino,
        "pbip": copiado_pbip,
        "lanzador": lanzador,
    }


def _entorno(source: Path, destino: Path) -> dict[str, str]:
    entorno = os.environ.copy()
    entorno["INASISTENCIAS_SOURCE"] = str(source)
    entorno["INASISTENCIAS_SALIDA"] = str(destino.parent)
    entorno["INASISTENCIAS_DASHBOARD_DIR"] = str(destino)
    entorno["INASISTENCIAS_DASHBOARD_DATA"] = str(destino / "data" / "processed")
    entorno["INASISTENCIAS_DASHBOARD_RESTRICTED"] = str(destino / "data" / "restricted")
    entorno["INASISTENCIAS_DASHBOARD_OUTPUTS"] = str(destino / "outputs")
    return entorno


def _ejecutar(
    script: Path,
    *,
    entorno: dict[str, str],
    timeout: int,
) -> subprocess.CompletedProcess[str]:
    python = python_para_dashboard()
    return subprocess.run(
        [str(python), str(script)],
        cwd=str(DASHBOARD_SOURCE),
        env=entorno,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _log_salida(nombre: str, resultado: subprocess.CompletedProcess[str]) -> None:
    if resultado.stdout.strip():
        LOG.info("%s:\n%s", nombre, resultado.stdout.strip())
    if resultado.returncode != 0:
        LOG.error(
            "%s terminó con código %s:\n%s",
            nombre,
            resultado.returncode,
            resultado.stderr.strip() or resultado.stdout.strip(),
        )


def actualizar_dashboard(
    source: Path | None = None,
    *,
    config: dict | None = None,
    generar_portal_local: bool | None = None,
    timeout: int = 1800,
) -> dict:
    """Ejecuta ETL y portales sobre el tablero desplegado.

    El ETL es obligatorio: si falla, la actualización falla. Los portales HTML
    son complementarios y un fallo se registra como advertencia para no impedir
    el refresco del modelo.
    """
    datos = config or cargar_config()
    raiz = resolver_ruta_destino(datos)
    destino = dashboard_destino(datos)
    source = Path(source) if source is not None else raiz / "Inasistencias.xls"

    if not source.exists():
        raise DashboardError(f"No existe el archivo de entrada: {source}")
    if not (destino / PBIP_NAME).exists():
        desplegar_dashboard(destino, forzar=False)

    if generar_portal_local is None:
        generar_portal_local = bool(datos.get("generar_portal_local", True))

    entorno = _entorno(source, destino)
    scripts = DASHBOARD_SOURCE / "scripts"
    resultados: dict[str, int] = {}

    etl = _ejecutar(scripts / "01_etl_modelo_estrella.py", entorno=entorno, timeout=timeout)
    _log_salida("ETL", etl)
    resultados["etl"] = etl.returncode
    if etl.returncode != 0:
        raise DashboardError(
            "El ETL falló. No se actualizó el tablero.\n"
            f"{etl.stderr.strip() or etl.stdout.strip()}"
        )

    agregado = _ejecutar(
        scripts / "04_generar_portal_html.py", entorno=entorno, timeout=timeout
    )
    _log_salida("Portal agregado", agregado)
    resultados["portal_agregado"] = agregado.returncode

    if generar_portal_local:
        local = _ejecutar(
            scripts / "12_generar_portal_local.py", entorno=entorno, timeout=timeout
        )
        _log_salida("Portal local", local)
        resultados["portal_local"] = local.returncode

    resumen: dict = {}
    resumen_path = destino / "data" / "processed" / "00_resumen_etl.json"
    if resumen_path.exists():
        try:
            resumen = json.loads(resumen_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            resumen = {}

    estado = {
        "actualizado_en": datetime.now().isoformat(timespec="seconds"),
        "fuente": str(source),
        "dashboard": str(destino),
        "corte": resumen.get("corte", ""),
        "registros_validos": resumen.get("registros_validos", 0),
        "resultados": resultados,
        "requiere_actualizar_powerbi": True,
        "nota": "Abra el PBIP y use Inicio > Actualizar para ver los datos nuevos.",
    }
    (destino / ESTADO_NAME).write_text(
        json.dumps(estado, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return estado


def archivar_reporte(
    source: Path,
    *,
    destino: Path | None = None,
    conservar: int = 30,
) -> Path:
    """Guarda una copia diaria del reporte y poda las más antiguas."""
    config = cargar_config()
    raiz = Path(destino) if destino is not None else resolver_ruta_destino(config)
    historico = raiz / "historico"
    historico.mkdir(parents=True, exist_ok=True)

    copia = historico / f"Inasistencias_{datetime.now():%Y%m%d}.xls"
    shutil.copy2(source, copia)

    archivos = sorted(historico.glob("Inasistencias_*.xls"))
    sobrantes = archivos[:-max(1, int(conservar))] if conservar > 0 else []
    for viejo in sobrantes:
        try:
            viejo.unlink()
        except OSError:
            LOG.warning("No se pudo borrar el histórico %s", viejo)
    return copia


def leer_estado(destino: Path | None = None) -> dict:
    destino = destino or dashboard_destino()
    ruta = destino / ESTADO_NAME
    if not ruta.exists():
        return {}
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def main() -> int:
    """Utilidad de consola para desplegar o refrescar sin ejecutar el bot."""
    import argparse

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Despliegue y actualización del tablero.")
    parser.add_argument("--desplegar", action="store_true", help="Solo copia el PBIP.")
    parser.add_argument("--forzar", action="store_true", help="Recopia reporte y modelo.")
    parser.add_argument("--actualizar", action="store_true", help="Ejecuta ETL y portales.")
    parser.add_argument("--source", type=Path, help="Inasistencias.xls alternativo.")
    args = parser.parse_args()

    try:
        if args.desplegar or not args.actualizar:
            info = desplegar_dashboard(forzar=args.forzar)
            print(f"Tablero: {info['dashboard']}")
            print(f"Lanzador: {info['lanzador']}")
        if args.actualizar:
            estado = actualizar_dashboard(args.source)
            print(json.dumps(estado, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
