from __future__ import annotations

import argparse
import json
import logging
import sys
import time
import traceback
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from sofia_bots.config import cargar_config, resolver_ruta_destino
from sofia_bots.dashboard_pipeline import (
    DashboardError,
    actualizar_dashboard,
    archivar_reporte,
    desplegar_dashboard,
    leer_estado,
)
from sofia_bots.settings import PROJECT_ROOT

LOG_FILE = PROJECT_ROOT / "logs" / "ejecucion_diaria.log"
LOG = logging.getLogger("sofia_bots.daily_job")


def configurar_logging(*, verbose: bool = False) -> None:
    """Configura el log rotativo de la ejecución diaria una sola vez."""
    if LOG.handlers:
        LOG.setLevel(logging.DEBUG if verbose else logging.INFO)
        return

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    formato = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    archivo = RotatingFileHandler(
        LOG_FILE,
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    archivo.setFormatter(formato)
    consola = logging.StreamHandler()
    consola.setFormatter(formato)
    consola.setLevel(logging.DEBUG if verbose else logging.INFO)

    LOG.addHandler(archivo)
    LOG.addHandler(consola)
    LOG.setLevel(logging.DEBUG if verbose else logging.INFO)
    LOG.propagate = False


def _es_reintentable(error: BaseException) -> bool:
    """No reintenta credenciales inválidas ni solicitudes de cambio de clave.

    Reintentar un login rechazado puede agravar un bloqueo de cuenta. Los
    fallos de red, navegador o servidor sí se reintentan con la espera
    configurada.
    """
    from sofia_bots.sofia import SofiaLoginError

    if isinstance(error, SofiaLoginError):
        return False
    texto = str(error).lower()
    definitivos = (
        "faltan credenciales",
        "cancelada por el usuario",
        "--forzar-credenciales requiere",
    )
    return not any(frase in texto for frase in definitivos)


def _ejecutar_bot(config: dict) -> Path:
    """Llama al bot existente sin abrir el cuadro de credenciales."""
    from bots.descargar_inasistencias import main as bot_main

    salida = resolver_ruta_destino(config)
    argumentos = [
        "--salida",
        str(salida),
        "--reintentos-servidor",
        "120",
        "--espera-servidor",
        "60",
        "--intentos",
        "3",
    ]
    if config.get("headless", True):
        argumentos.append("--headless")

    LOG.info("Ejecutando bot de Sofía Plus (headless=%s)", config.get("headless", True))
    archivo = bot_main(argumentos)
    if archivo is None:
        raise RuntimeError("La ejecución del bot fue cancelada por el usuario.")
    archivo = Path(archivo)
    if not archivo.exists():
        raise RuntimeError(f"El bot terminó pero no se encontró {archivo}")
    return archivo


def _preparar_dashboard(config: dict) -> None:
    destino = resolver_ruta_destino(config) / "Dashboard"
    pbip = destino / "Reporte_Inasistencias_ASTIN.pbip"
    if not pbip.exists():
        LOG.info("Primer despliegue del tablero en %s", destino)
        desplegar_dashboard(destino, forzar=False)


def run_daily(
    *,
    config_path: str | Path | None = None,
    reintentos: bool = True,
    solo_dashboard: bool = False,
    verbose: bool = False,
) -> int:
    """Ejecuta la rutina diaria completa con reintentos.

    Devuelve 0 si terminó bien y 1 si se agotaron los intentos o hubo un fallo
    definitivo. No lanza excepciones para que el Programador de tareas reciba
    un código de salida claro.
    """
    configurar_logging(verbose=verbose)
    try:
        config = cargar_config(config_path)
    except Exception as exc:
        LOG.error("No se pudo leer config.json: %s", exc)
        return 1

    esperas = [0] + (list(config["reintentos_minutos"]) if reintentos else [])
    LOG.info("=" * 70)
    LOG.info("Inicio de ejecución diaria. Hora configurada: %s", config["hora_ejecucion"])
    LOG.info("Destino: %s", resolver_ruta_destino(config))
    LOG.info("Intentos previstos: %s", len(esperas))

    for indice, espera in enumerate(esperas, start=1):
        if espera:
            LOG.warning(
                "Reintento %s/%s en %s minutos...",
                indice - 1,
                len(esperas) - 1,
                espera,
            )
            time.sleep(int(espera) * 60)

        try:
            if solo_dashboard:
                fuente = resolver_ruta_destino(config) / "Inasistencias.xls"
                if not fuente.exists():
                    raise DashboardError(f"No existe {fuente} para actualizar el tablero.")
                LOG.info("Modo solo-dashboard: se omite la descarga.")
            else:
                fuente = _ejecutar_bot(config)
                copia = archivar_reporte(
                    fuente,
                    conservar=int(config.get("conservar_historico_dias", 30)),
                )
                LOG.info("Histórico guardado: %s", copia)

            if config.get("dashboard_habilitado", True):
                _preparar_dashboard(config)
                estado = actualizar_dashboard(fuente, config=config)
                LOG.info(
                    "Tablero actualizado. Corte: %s | Registros: %s",
                    estado.get("corte", "sin dato"),
                    estado.get("registros_validos", 0),
                )
                LOG.info(
                    "Power BI no se refresca solo: abra %s y use Inicio > Actualizar.",
                    Path(estado["dashboard"]) / "Reporte_Inasistencias_ASTIN.pbip",
                )
            else:
                LOG.info("Dashboard deshabilitado en config.json; solo se descargó el reporte.")

            LOG.info("Ejecución diaria completada correctamente.")
            return 0
        except Exception as exc:
            LOG.error("Intento %s/%s falló: %s", indice, len(esperas), exc)
            LOG.debug("Detalle:\n%s", traceback.format_exc())
            if not _es_reintentable(exc):
                LOG.error("Fallo definitivo (no se reintenta): %s", exc)
                return 1

    LOG.error("Se agotaron los intentos. Revise el log: %s", LOG_FILE)
    return 1


def estado_actual() -> dict:
    config = cargar_config()
    return {
        "config": config,
        "destino": str(resolver_ruta_destino(config)),
        "log": str(LOG_FILE),
        "ultima_actualizacion": leer_estado(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Rutina diaria: bot de inasistencias + tablero Power BI."
    )
    parser.add_argument("--config", type=Path, help="config.json alternativo.")
    parser.add_argument(
        "--sin-reintentos",
        action="store_true",
        help="No espera los reintentos de 5/15/30 minutos.",
    )
    parser.add_argument(
        "--solo-dashboard",
        action="store_true",
        help="No descarga de Sofía Plus; solo reprocesa Inasistencias.xls.",
    )
    parser.add_argument("--verbose", action="store_true", help="Log detallado.")
    parser.add_argument(
        "--estado",
        action="store_true",
        help="Muestra la configuración y el último estado, sin ejecutar.",
    )
    args = parser.parse_args(argv)

    if args.estado:
        print(json.dumps(estado_actual(), ensure_ascii=False, indent=2, default=str))
        return 0

    return run_daily(
        config_path=args.config,
        reintentos=not args.sin_reintentos,
        solo_dashboard=args.solo_dashboard,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    raise SystemExit(main())
