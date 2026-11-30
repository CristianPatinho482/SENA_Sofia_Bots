# -*- coding: utf-8 -*-
"""Ajusta las rutas del modelo semántico TMDL a una carpeta concreta.

Power BI no resuelve de forma fiable las rutas relativas dentro de un PBIP.
Este script escribe las expresiones ``RutaDatos`` y ``RutaDatosRestringidos``
con rutas absolutas, sin regenerar todo el modelo.

Uso:
    python configurar_modelo.py
    python configurar_modelo.py --modelo "C:\\...\\CaracterizacionAprendicesASTIN.SemanticModel"
    python configurar_modelo.py --datos "C:\\...\\data\\processed" --restringidos "C:\\...\\data\\restricted"
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from rutas import BASE, data_dir, restricted_dir

EXPRESION_DATOS = "RutaDatos"
EXPRESION_RESTRINGIDOS = "RutaDatosRestringidos"


def _escapar(path: Path) -> str:
    """TMDL usa comillas dobles; las barras invertidas son literales."""
    return str(path).replace('"', '\\"')


def _reemplazar_expresion(texto: str, nombre: str, valor: str) -> str:
    patron = re.compile(
        rf'(?m)^expression\s+{re.escape(nombre)}\s*=\s*"[^"]*"',
    )
    reemplazo = f'expression {nombre} = "{valor}"'
    nuevo, cambios = patron.subn(lambda _match: reemplazo, texto, count=1)
    if cambios == 0:
        raise ValueError(
            f"No se encontró la expresión {nombre} en expressions.tmdl. "
            "¿El modelo es un TMDL válido?"
        )
    return nuevo


def configurar(
    modelo: Path,
    datos: Path,
    restringidos: Path,
    *,
    dry_run: bool = False,
) -> dict[str, str]:
    expressions = modelo / "definition" / "expressions.tmdl"
    if not expressions.exists():
        raise FileNotFoundError(f"No existe el archivo TMDL: {expressions}")

    original = expressions.read_text(encoding="utf-8-sig")
    actualizado = _reemplazar_expresion(original, EXPRESION_DATOS, _escapar(datos))
    actualizado = _reemplazar_expresion(
        actualizado, EXPRESION_RESTRINGIDOS, _escapar(restringidos)
    )

    resultado = {
        "modelo": str(modelo),
        "datos": str(datos),
        "restringidos": str(restringidos),
        "cambio": actualizado != original,
    }
    if dry_run or not resultado["cambio"]:
        return resultado

    temporal = expressions.with_suffix(expressions.suffix + ".tmp")
    temporal.write_text(actualizado, encoding="utf-8")
    os.replace(temporal, expressions)
    return resultado


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--modelo",
        type=Path,
        default=BASE / "CaracterizacionAprendicesASTIN.SemanticModel",
        help="Carpeta .SemanticModel a configurar.",
    )
    parser.add_argument(
        "--datos",
        type=Path,
        default=data_dir(),
        help="Carpeta con los CSV procesados.",
    )
    parser.add_argument(
        "--restringidos",
        type=Path,
        default=restricted_dir(),
        help="Carpeta con DIM_APRENDIZ_PII.csv.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra el resultado sin escribir el archivo.",
    )
    args = parser.parse_args(argv)

    try:
        resultado = configurar(
            args.modelo.resolve(),
            args.datos.resolve(),
            args.restringidos.resolve(),
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    estado = "actualizado" if resultado["cambio"] else "sin cambios"
    if args.dry_run:
        estado = "simulado"
    print(f"Modelo {estado}: {resultado['modelo']}")
    print(f"  RutaDatos: {resultado['datos']}")
    print(f"  RutaDatosRestringidos: {resultado['restringidos']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
