from __future__ import annotations

import json
import os
import re
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from sofia_bots.settings import PROJECT_ROOT, default_inasistencias_dir

CONFIG_NAME = "config.json"
DEFAULT_TASK_NAME = "SOFIABOT_Inasistencias_Diaria"
DEFAULT_HORA = "13:00"
DEFAULT_REINTENTOS = [5, 15, 30]

DEFAULT_CONFIG: dict = {
    "modo_diario_activo": True,
    "hora_ejecucion": DEFAULT_HORA,
    "ruta_destino": "",
    "reintentos_minutos": DEFAULT_REINTENTOS,
    "headless": True,
    "nombre_tarea": DEFAULT_TASK_NAME,
    "dashboard_habilitado": True,
    "generar_portal_local": True,
    "conservar_historico_dias": 30,
    "zona_horaria": "SA Pacific Standard Time",
}

_HORA_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def normalizar_hora(valor: str) -> str:
    """Valida y devuelve una hora en formato HH:MM de 24 horas."""
    if not isinstance(valor, str):
        raise ValueError("La hora debe ser texto en formato HH:MM.")
    coincidencia = _HORA_RE.match(valor.strip())
    if not coincidencia:
        raise ValueError(f"Hora inválida: {valor!r}. Use formato HH:MM (24 horas).")
    hora, minuto = (int(parte) for parte in coincidencia.groups())
    if not 0 <= hora <= 23:
        raise ValueError(f"Hora fuera de rango: {hora}. Debe estar entre 0 y 23.")
    if not 0 <= minuto <= 59:
        raise ValueError(f"Minuto fuera de rango: {minuto}. Debe estar entre 0 y 59.")
    return f"{hora:02d}:{minuto:02d}"


def config_path(path: str | Path | None = None) -> Path:
    return Path(path) if path is not None else PROJECT_ROOT / CONFIG_NAME


def _normalizar_reintentos(valor) -> list[int]:
    if not isinstance(valor, (list, tuple)) or not valor:
        return list(DEFAULT_REINTENTOS)
    limpios: list[int] = []
    for item in valor:
        try:
            minutos = int(item)
        except (TypeError, ValueError):
            continue
        if 0 < minutos <= 24 * 60:
            limpios.append(minutos)
    return limpios or list(DEFAULT_REINTENTOS)


def resolver_ruta_destino(config: dict) -> Path:
    """Resuelve la carpeta operativa del bot.

    ``INASISTENCIAS_SALIDA`` tiene prioridad (igual que en el bot). Si no está
    definida, ``ruta_destino`` vacío significa detección automática del
    Escritorio. Una ruta relativa se interpreta desde la carpeta del usuario
    (por ejemplo ``Desktop/Inasistencias``).
    """
    override = os.getenv("INASISTENCIAS_SALIDA", "").strip()
    if override:
        return Path(override).expanduser()
    valor = str(config.get("ruta_destino") or "").strip()
    if not valor:
        return default_inasistencias_dir()
    ruta = Path(os.path.expandvars(valor)).expanduser()
    if not ruta.is_absolute():
        ruta = Path.home() / ruta
    return ruta


def normalizar_config(datos: dict | None) -> dict:
    """Completa claves faltantes y valida los valores editables."""
    base = deepcopy(DEFAULT_CONFIG)
    if datos:
        if not isinstance(datos, dict):
            raise ValueError("config.json debe contener un objeto JSON.")
        base.update({k: v for k, v in datos.items() if v is not None})

    base["hora_ejecucion"] = normalizar_hora(str(base.get("hora_ejecucion") or DEFAULT_HORA))
    base["reintentos_minutos"] = _normalizar_reintentos(base.get("reintentos_minutos"))
    base["modo_diario_activo"] = bool(base.get("modo_diario_activo", True))
    base["headless"] = bool(base.get("headless", True))
    base["dashboard_habilitado"] = bool(base.get("dashboard_habilitado", True))
    base["generar_portal_local"] = bool(base.get("generar_portal_local", True))
    base["nombre_tarea"] = str(base.get("nombre_tarea") or DEFAULT_TASK_NAME).strip()

    try:
        dias = int(base.get("conservar_historico_dias", 30))
    except (TypeError, ValueError):
        dias = 30
    base["conservar_historico_dias"] = max(1, min(dias, 3650))

    base["ruta_destino"] = str(base.get("ruta_destino") or "").strip()
    base["zona_horaria"] = str(base.get("zona_horaria") or "SA Pacific Standard Time")
    return base


def ensure_config(path: str | Path | None = None) -> Path:
    """Crea config.json con valores iniciales si todavía no existe."""
    destino = config_path(path)
    if destino.exists():
        return destino
    datos = deepcopy(DEFAULT_CONFIG)
    datos["ruta_destino"] = str(default_inasistencias_dir())
    datos["actualizado_en"] = datetime.now().isoformat(timespec="seconds")
    guardar_config(datos, destino)
    return destino


def cargar_config(path: str | Path | None = None) -> dict:
    """Lee config.json y devuelve una configuración completa y validada."""
    destino = ensure_config(path)
    try:
        datos = json.loads(destino.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"config.json no es JSON válido: {exc}") from exc
    return normalizar_config(datos)


def guardar_config(datos: dict, path: str | Path | None = None) -> Path:
    """Guarda la configuración de forma atómica."""
    destino = config_path(path)
    destino.parent.mkdir(parents=True, exist_ok=True)
    limpio = normalizar_config(datos)
    limpio["actualizado_en"] = datetime.now().isoformat(timespec="seconds")
    temporal = destino.with_suffix(destino.suffix + ".tmp")
    temporal.write_text(
        json.dumps(limpio, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temporal, destino)
    return destino
