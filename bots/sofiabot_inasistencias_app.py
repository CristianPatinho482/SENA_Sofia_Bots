from __future__ import annotations

import sys
import traceback
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

from bots.descargar_inasistencias import main
from sofia_bots.config import cargar_config, resolver_ruta_destino
from sofia_bots.credential_store import load_saved_credentials
from sofia_bots.dashboard_pipeline import (
    actualizar_dashboard,
    archivar_reporte,
    desplegar_dashboard,
)
from sofia_bots.scheduler_manager import programar_tarea_diaria, verificar_estado
from sofia_bots.settings import PROJECT_ROOT


def _configurar_diagnostico():
    """Redirige la salida a un log, incluso en el ejecutable sin consola."""
    log_dir = PROJECT_ROOT / "logs"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        handle = open(
            log_dir / "sofiabot_app.log",
            "a",
            encoding="utf-8",
            buffering=1,
        )
    except Exception:
        return None

    sys.stdout = handle
    sys.stderr = handle
    print("\n" + "=" * 70)
    print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print(f"Ejecutable: {sys.executable}")
    print(f"Argumentos: {sys.argv}")
    print(f"Congelado: {getattr(sys, 'frozen', False)}")
    print(f"Carpeta del proyecto: {PROJECT_ROOT}")
    return handle


def _preparar_despliegue() -> dict:
    """Crea la carpeta operativa, copia el tablero y registra la tarea diaria."""
    resumen: dict = {"advertencias": []}
    try:
        config = cargar_config()
        destino = resolver_ruta_destino(config)
        destino.mkdir(parents=True, exist_ok=True)
        resumen["config"] = config
        resumen["destino"] = destino

        try:
            info = desplegar_dashboard(destino / "Dashboard", forzar=False)
            resumen["dashboard"] = info["dashboard"]
        except Exception as exc:
            resumen["advertencias"].append(f"No se pudo preparar el tablero: {exc}")
            print(f"ADVERTENCIA: no se pudo preparar el tablero: {exc}")

        if config.get("modo_diario_activo", True):
            estado = verificar_estado()
            if not estado.get("tarea", {}).get("existe"):
                try:
                    programar_tarea_diaria(config["hora_ejecucion"])
                    estado = verificar_estado()
                except Exception as exc:
                    resumen["advertencias"].append(
                        f"No se pudo programar la tarea diaria: {exc}"
                    )
                    print(f"ADVERTENCIA: no se pudo programar la tarea diaria: {exc}")
            resumen["estado_tarea"] = estado
    except Exception as exc:
        resumen["advertencias"].append(f"Fallo la preparación inicial: {exc}")
        print(f"ADVERTENCIA: fallo la preparación inicial: {exc}")
        traceback.print_exc()
    return resumen


def _frase_programacion(resumen: dict) -> str:
    estado = resumen.get("estado_tarea") or {}
    config = resumen.get("config") or {}
    if not config.get("modo_diario_activo", True):
        return "La ejecución diaria está desactivada en config.json."
    tarea = estado.get("tarea") or {}
    if tarea.get("existe"):
        return (
            f"Actualización diaria activa a las {config.get('hora_ejecucion', '')}. "
            "Windows la ejecutará aunque cierres este programa."
        )
    if any("programar la tarea" in aviso for aviso in resumen.get("advertencias", [])):
        return (
            "No se pudo registrar la tarea diaria. Ejecuta test_scheduler.py "
            "--programar HH:MM desde el proyecto."
        )
    return "Actualización diaria no registrada."


def run_app() -> None:
    """Entrada grafica para ejecutar el bot desde un icono o un .exe.

    El cuadro de credenciales solo aparece cuando no hay datos guardados en
    ``.env`` o cuando Sofia Plus rechaza la clave (por ejemplo, porque exige
    cambiarla). En ejecuciones posteriores el bot reutiliza las credenciales.
    """
    log_handle = _configurar_diagnostico()

    default_args = [
        "--pedir-credenciales",
        "--reintentos-servidor",
        "120",
        "--espera-servidor",
        "60",
    ]
    sys.argv = [sys.argv[0], *default_args, *sys.argv[1:]]

    resumen: dict = {}
    archivo: Path | None = None

    try:
        resumen = _preparar_despliegue()
        config = resumen.get("config") or {}

        if load_saved_credentials() is None:
            messagebox.showinfo(
                "SOFIABOT - Primer uso",
                "Este botón solo necesita ejecutarse la primera vez.\n\n"
                "Ingresa tu documento y contraseña de Sofia Plus. Se guardarán en "
                "el archivo .env del proyecto para reutilizarlas en las próximas "
                "ejecuciones.\n\n"
                "Vuelve a ejecutarlo si Sofia Plus te pide cambiar la contraseña.",
            )

        resultado = main()
        if resultado is None:
            messagebox.showinfo(
                "SOFIABOT - Sin cambios",
                "La ejecución terminó sin un archivo nuevo. Si cancelaste el "
                "cuadro de credenciales, vuelve a ejecutar el botón cuando "
                "tengas la contraseña vigente.",
            )
            return
        archivo = Path(resultado)

        if archivo.exists():
            try:
                archivar_reporte(
                    archivo,
                    conservar=int(config.get("conservar_historico_dias", 30)),
                )
            except Exception as exc:
                print(f"ADVERTENCIA: no se pudo guardar el histórico: {exc}")

        if config.get("dashboard_habilitado", True) and archivo.exists():
            try:
                estado = actualizar_dashboard(archivo, config=config)
                resumen["actualizacion"] = estado
            except Exception as exc:
                print(f"ADVERTENCIA: el tablero no se pudo actualizar: {exc}")
                traceback.print_exc()
                resumen.setdefault("advertencias", []).append(
                    f"El reporte se descargó, pero el tablero no se actualizó: {exc}"
                )

        detalle = [
            "Descarga y limpieza completadas.",
            "",
            f"Archivo para Power BI:\n{archivo}",
        ]
        dashboard = resumen.get("dashboard")
        if dashboard:
            detalle.extend(["", f"Tablero Power BI:\n{dashboard}"])
        detalle.extend(["", _frase_programacion(resumen)])
        if resumen.get("advertencias"):
            detalle.extend(["", "Advertencias:"] + [f"- {a}" for a in resumen["advertencias"]])
        detalle.extend(
            [
                "",
                "Después de cada actualización abre el PBIP y usa Inicio > Actualizar.",
            ]
        )
        messagebox.showinfo("SOFIABOT - Listo", "\n".join(detalle))
    except Exception as exc:
        traceback.print_exc()
        messagebox.showerror(
            "SOFIABOT - Error",
            f"No fue posible completar la descarga.\n\n{exc}\n\n"
            f"Revisa el log: {PROJECT_ROOT / 'logs' / 'sofiabot_app.log'}",
        )
    finally:
        if log_handle is not None:
            try:
                log_handle.flush()
                log_handle.close()
            except Exception:
                pass


if __name__ == "__main__":
    # Modo sin interfaz para la tarea diaria del paquete portatil:
    #   SOFIABOT_Inasistencias_Completo.exe --diario [--estado|--sin-reintentos|...]
    if "--diario" in sys.argv[1:]:
        from sofia_bots.daily_job import main as daily_main

        _configurar_diagnostico()
        argumentos = [arg for arg in sys.argv[1:] if arg != "--diario"]
        raise SystemExit(daily_main(argumentos))

    run_app()
