from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from pathlib import Path

from sofia_bots.config import (
    DEFAULT_TASK_NAME,
    cargar_config,
    guardar_config,
    normalizar_hora,
    resolver_ruta_destino,
)
from sofia_bots.settings import PROJECT_ROOT

LOG = logging.getLogger(__name__)

BAT_DIARIO = PROJECT_ROOT / "ejecutar_inasistencias_diaria.bat"
TASK_DESCRIPTION = "SOFIABOT - Descarga diaria de inasistencias y actualizacion del tablero"


def _ejecutar(
    comando: list[str], timeout: int = 120, encoding: str | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        timeout=timeout,
    )


def _powershell(script: str, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    # La salida se fuerza a UTF-8 para que las rutas con tildes (por ejemplo
    # "Software con códex") se comparen sin mojibake, sin importar la página
    # de códigos de la consola desde la que se ejecute el bot.
    prelude = (
        "$ProgressPreference = 'SilentlyContinue'; "
        "try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }; "
        "$OutputEncoding = [System.Text.Encoding]::UTF8; "
    )
    return _ejecutar(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            prelude + script,
        ],
        timeout=timeout,
        encoding="utf-8",
    )


def _ps_quote(valor: str) -> str:
    return "'" + str(valor).replace("'", "''") + "'"


def _nombre_tarea(config: dict) -> str:
    return str(config.get("nombre_tarea") or DEFAULT_TASK_NAME)


def _crear_con_schtasks(nombre: str, bat: Path, hora: str) -> subprocess.CompletedProcess[str]:
    return _ejecutar(
        [
            "schtasks.exe",
            "/Create",
            "/TN",
            nombre,
            "/TR",
            str(bat),
            "/SC",
            "DAILY",
            "/ST",
            hora,
            "/RL",
            "LIMITED",
            "/F",
        ]
    )


def _crear_con_powershell(nombre: str, bat: Path, hora: str) -> subprocess.CompletedProcess[str]:
    script = f"""
$ErrorActionPreference = 'Stop'
$action = New-ScheduledTaskAction -Execute {_ps_quote(str(bat))}
$trigger = New-ScheduledTaskTrigger -Daily -At {_ps_quote(hora)}
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 4) `
    -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName {_ps_quote(nombre)} `
    -Action $action -Trigger $trigger -Settings $settings `
    -Description {_ps_quote(TASK_DESCRIPTION)} -Force | Out-Null
Write-Output 'OK'
"""
    return _powershell(script)


def _accion_coincide(nombre: str, bat: Path) -> bool:
    """Compara la acción registrada dentro de PowerShell.

    La comparación se hace en PowerShell para no depender de la codificación de
    la consola: las rutas pueden tener tildes (por ejemplo "Software con códex").
    """
    script = f"""
$t = Get-ScheduledTask -TaskName {_ps_quote(nombre)} -ErrorAction SilentlyContinue
if ($null -eq $t) {{ Write-Output 'NO'; exit 0 }}
$exe = ($t.Actions | Select-Object -First 1).Execute
$esperado = {_ps_quote(str(bat))}
if ($exe -and ([IO.Path]::GetFullPath($exe) -eq [IO.Path]::GetFullPath($esperado))) {{
    Write-Output 'OK'
}} else {{
    Write-Output 'NO'
}}
"""
    resultado = _powershell(script)
    return resultado.returncode == 0 and resultado.stdout.strip() == "OK"


def programar_tarea_diaria(
    hora_hhmm: str,
    *,
    config_path: str | Path | None = None,
    bat: str | Path | None = None,
) -> dict:
    """Crea o reemplaza la tarea diaria de Windows y guarda la hora.

    ``schtasks`` no admite rutas con espacios en ``/TR``: las parte en dos y la
    tarea falla al ejecutarse. Por eso se usa ``Register-ScheduledTask`` cuando
    la ruta del lanzador contiene espacios y ``schtasks`` en caso contrario.
    """
    hora = normalizar_hora(hora_hhmm)
    config = cargar_config(config_path)
    config["hora_ejecucion"] = hora
    config["modo_diario_activo"] = True

    bat = Path(bat) if bat is not None else BAT_DIARIO
    if not bat.exists():
        raise FileNotFoundError(f"No existe el lanzador diario: {bat}")

    nombre = _nombre_tarea(config)
    if " " in str(bat):
        metodos = [("powershell", _crear_con_powershell)]
    else:
        metodos = [
            ("schtasks", _crear_con_schtasks),
            ("powershell", _crear_con_powershell),
        ]

    errores: list[str] = []
    metodo = ""
    detalle = ""
    for candidato, creador in metodos:
        resultado = creador(nombre, bat, hora)
        detalle = (resultado.stdout or "").strip() or (resultado.stderr or "").strip()
        if resultado.returncode == 0 and _accion_coincide(nombre, bat):
            metodo = candidato
            break
        errores.append(f"{candidato}: {detalle or 'sin detalle'}")
        LOG.warning("%s no dejó la tarea esperada: %s", candidato, detalle)
    else:
        raise RuntimeError(
            "No se pudo registrar la tarea diaria.\n" + "\n".join(errores)
        )

    # Solo se persiste la configuración cuando la tarea quedó registrada.
    guardar_config(config, config_path)
    LOG.info("Tarea %s programada a las %s con %s", nombre, hora, metodo)
    return {
        "ok": True,
        "metodo": metodo,
        "nombre": nombre,
        "hora": hora,
        "detalle": detalle,
        "config": config,
    }


def cancelar_tarea(*, config_path: str | Path | None = None) -> dict:
    """Elimina la tarea diaria y marca el modo diario como inactivo."""
    config = cargar_config(config_path)
    nombre = _nombre_tarea(config)
    resultado = _ejecutar(["schtasks.exe", "/Delete", "/TN", nombre, "/F"])
    detalle = (resultado.stdout or "").strip() or (resultado.stderr or "").strip()

    if resultado.returncode != 0:
        # Si la tarea no existe, PowerShell también fallará; se informa sin
        # romper el flujo para que el usuario pueda corregir la configuración.
        LOG.warning("No se pudo eliminar con schtasks: %s", detalle)
        borrado = _powershell(
            f"$t = Get-ScheduledTask -TaskName {_ps_quote(nombre)} -ErrorAction SilentlyContinue; "
            "if ($null -ne $t) { Unregister-ScheduledTask -TaskName "
            f"{_ps_quote(nombre)} -Confirm:$false; Write-Output 'OK' }}"
        )
        detalle = (borrado.stdout or "").strip() or (borrado.stderr or "").strip()
        if borrado.returncode != 0:
            raise RuntimeError(f"No se pudo eliminar la tarea {nombre}: {detalle}")

    config["modo_diario_activo"] = False
    guardar_config(config, config_path)
    return {"ok": True, "nombre": nombre, "detalle": detalle, "config": config}


def verificar_estado(*, config_path: str | Path | None = None) -> dict:
    """Consulta la tarea en Windows y la combina con config.json."""
    config = cargar_config(config_path)
    nombre = _nombre_tarea(config)
    script = f"""
$t = Get-ScheduledTask -TaskName {_ps_quote(nombre)} -ErrorAction SilentlyContinue
if ($null -eq $t) {{
    @{{ existe = $false }} | ConvertTo-Json -Compress
}} else {{
    $i = Get-ScheduledTaskInfo -TaskName {_ps_quote(nombre)}
    $proxima = if ($i.NextRunTime -and $i.NextRunTime.Year -gt 2000) {{ $i.NextRunTime.ToString('yyyy-MM-dd HH:mm') }} else {{ '' }}
    $ultima = if ($i.LastRunTime -and $i.LastRunTime.Year -gt 2000) {{ $i.LastRunTime.ToString('yyyy-MM-dd HH:mm') }} else {{ '' }}
    @{{
        existe = $true
        estado = [string]$t.State
        hora = [string]$t.Triggers[0].StartBoundary
        proxima = $proxima
        ultima = $ultima
        resultado = $i.LastTaskResult
    }} | ConvertTo-Json -Compress
}}
"""
    resultado = _powershell(script)
    tarea: dict = {"existe": False}
    if resultado.returncode == 0 and resultado.stdout.strip():
        try:
            tarea = json.loads(resultado.stdout.strip().splitlines()[-1])
        except json.JSONDecodeError:
            tarea = {"existe": False, "error": resultado.stdout.strip()}

    return {
        "config": config,
        "ruta_destino": str(resolver_ruta_destino(config)),
        "tarea": tarea,
        "detalle": (resultado.stderr or "").strip(),
    }


def ejecutar_descarga_automatizada(
    *,
    config_path: str | Path | None = None,
    reintentos: bool = True,
    solo_dashboard: bool = False,
) -> int:
    """Ejecuta la rutina diaria en el proceso actual.

    La GUI debe llamarla desde un hilo para no congelar Tkinter.
    """
    from sofia_bots import daily_job  # importación diferida para evitar ciclos

    return daily_job.run_daily(
        config_path=config_path,
        reintentos=reintentos,
        solo_dashboard=solo_dashboard,
    )


def resumen_legible(estado: dict) -> str:
    tarea = estado.get("tarea", {})
    config = estado.get("config", {})
    estados = {
        "Ready": "Listo",
        "Running": "En ejecución",
        "Disabled": "Deshabilitada",
        "Queued": "En cola",
    }
    lineas = [
        f"Modo diario: {'activado' if config.get('modo_diario_activo') else 'desactivado'}",
        f"Hora configurada: {config.get('hora_ejecucion', '')}",
        f"Carpeta destino: {estado.get('ruta_destino', '')}",
    ]
    if tarea.get("existe"):
        estado_tarea = estados.get(str(tarea.get("estado", "")), tarea.get("estado", "registrada"))
        lineas.append(f"Tarea Windows: {estado_tarea}")
        lineas.append(f"Próxima ejecución: {tarea.get('proxima') or 'sin dato'}")
        lineas.append(f"Última ejecución: {tarea.get('ultima') or 'nunca'}")
        resultado = tarea.get("resultado")
        if resultado in (267011, 267009, None) or not str(resultado).strip():
            lineas.append("Último resultado: sin ejecuciones registradas")
        else:
            lineas.append(f"Último resultado: {resultado}")
    else:
        lineas.append("Tarea Windows: no registrada")
    return "\n".join(lineas)
