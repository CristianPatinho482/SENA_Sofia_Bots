# -*- coding: utf-8 -*-
"""Rutas compartidas del tablero de inasistencias.

El bot deja el reporte limpio en ``<Escritorio>\\Inasistencias``. El tablero
desplegado vive en ``<Escritorio>\\Inasistencias\\Dashboard`` y puede moverse o
convivir con OneDrive. Por eso todas las rutas se resuelven por variables de
entorno, con valores por defecto razonables.

Variables reconocidas (todas opcionales):

``INASISTENCIAS_SALIDA``
    Carpeta operativa del bot. Por defecto ``<Escritorio>\\Inasistencias``.
``INASISTENCIAS_SOURCE``
    Archivo de entrada del ETL. Por defecto ``<salida>\\Inasistencias.xls``.
``INASISTENCIAS_DASHBOARD_DIR``
    Carpeta del tablero desplegado. Por defecto ``<salida>\\Dashboard``.
``INASISTENCIAS_DASHBOARD_DATA``
    Carpeta de CSV procesados. Por defecto ``<tablero>\\data\\processed``.
``INASISTENCIAS_DASHBOARD_RESTRICTED``
    Carpeta con la dimensión nominal. Por defecto ``<data>\\..\\restricted``.
``INASISTENCIAS_DASHBOARD_OUTPUTS``
    Carpeta de portales HTML. Por defecto ``<tablero>\\outputs``.
``INASISTENCIAS_PORTAL_AGREGADO``
    HTML agregado. Por defecto ``<outputs>\\portal_astin.html``.
``INASISTENCIAS_PORTAL_LOCAL``
    HTML local con la consulta nominal. Por defecto
    ``<outputs>\\portal_local_completo.html``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# dashboard/scripts/rutas.py -> dashboard/
BASE = Path(__file__).resolve().parents[1]

DEFAULT_FOLDER = "Inasistencias"
DEFAULT_SOURCE_NAME = "Inasistencias.xls"


def _env_path(name: str) -> Path | None:
    value = os.environ.get(name, "").strip()
    if not value:
        return None
    return Path(value).expanduser()


def desktop_dir() -> Path:
    """Escritorio real del usuario, respetando la redirección de OneDrive.

    En Windows se consulta el registro; si no está disponible se usa
    ``~/Desktop``. No depende de que el paquete ``sofia_bots`` esté importable
    para que este tablero también funcione de forma aislada.
    """
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                value, _ = winreg.QueryValueEx(key, "Desktop")
            expanded = os.path.expandvars(value)
            if expanded:
                return Path(expanded)
        except Exception:
            pass
    return Path.home() / "Desktop"


def carpeta_inasistencias() -> Path:
    """Carpeta donde el bot guarda ``Inasistencias.xls``."""
    override = _env_path("INASISTENCIAS_SALIDA")
    return override if override is not None else desktop_dir() / DEFAULT_FOLDER


def dashboard_dir() -> Path:
    """Carpeta del proyecto Power BI desplegado."""
    override = _env_path("INASISTENCIAS_DASHBOARD_DIR")
    return override if override is not None else carpeta_inasistencias() / "Dashboard"


def data_dir() -> Path:
    """Carpeta de CSV procesados.

    Sin variable de entorno se usa ``dashboard/data/processed`` para que los
    scripts puedan ejecutarse en desarrollo sin desplegar nada.
    """
    override = _env_path("INASISTENCIAS_DASHBOARD_DATA")
    return override if override is not None else BASE / "data" / "processed"


def restricted_dir() -> Path:
    """Carpeta de la dimensión nominal (PII, solo local)."""
    override = _env_path("INASISTENCIAS_DASHBOARD_RESTRICTED")
    if override is not None:
        return override
    return data_dir().parent / "restricted"


def outputs_dir() -> Path:
    """Carpeta de portales HTML generados."""
    override = _env_path("INASISTENCIAS_DASHBOARD_OUTPUTS")
    return override if override is not None else BASE / "outputs"


def source_file() -> Path:
    """Archivo limpio que produce el bot."""
    override = _env_path("INASISTENCIAS_SOURCE")
    if override is not None:
        return override
    return carpeta_inasistencias() / DEFAULT_SOURCE_NAME


def portal_agregado() -> Path:
    override = _env_path("INASISTENCIAS_PORTAL_AGREGADO")
    return override if override is not None else outputs_dir() / "portal_astin.html"


def portal_local() -> Path:
    override = _env_path("INASISTENCIAS_PORTAL_LOCAL")
    return override if override is not None else outputs_dir() / "portal_local_completo.html"


def ensure_dirs() -> dict[str, Path]:
    """Crea las carpetas de trabajo y devuelve las rutas resueltas."""
    paths = {
        "salida": carpeta_inasistencias(),
        "dashboard": dashboard_dir(),
        "data": data_dir(),
        "restricted": restricted_dir(),
        "outputs": outputs_dir(),
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths
