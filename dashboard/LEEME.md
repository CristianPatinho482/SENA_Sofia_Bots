# Tablero de inasistencias (núcleo local)

Este directorio contiene el tablero Power BI y el ETL que se consolidaron desde
el proyecto `Inasistencias Sofía Plus`. La guía completa de instalación,
credenciales, despliegue y automatización diaria está en el `README.md` de la
raíz del repositorio.

## Qué incluye

| Ruta | Uso |
| --- | --- |
| `Reporte_Inasistencias_ASTIN.pbip` | Punto de entrada del proyecto Power BI (PBIP). |
| `CaracterizacionAprendicesASTIN.SemanticModel/` | Modelo TMDL: dimensiones, hechos, relaciones y medidas DAX. |
| `CaracterizacionAprendicesASTIN.Report/` | Reporte PBIR de seis páginas. |
| `scripts/01_etl_modelo_estrella.py` | Lee `Inasistencias.xls` y genera el modelo estrella. |
| `scripts/02_generar_modelo_tmdl.py` | Regenera el modelo TMDL (solo si cambia el diseño). |
| `scripts/03_generar_reporte_pbir.py` | Regenera las páginas PBIR (solo si cambia el diseño). |
| `scripts/04_generar_portal_html.py` | Portal HTML agregado, sin datos personales. |
| `scripts/12_generar_portal_local.py` | Portal HTML local con la consulta nominal (PII). |
| `scripts/configurar_modelo.py` | Ajusta `RutaDatos` y `RutaDatosRestringidos` en el TMDL. |
| `scripts/rutas.py` | Resolución centralizada de rutas y variables de entorno. |
| `web/assets/aggregate.js` | Lógica de agregación de la página 05. |
| `tools/chartjs/` | Chart.js local para los portales. |
| `docs/` | Modelo de datos, medidas DAX y portal local. |

## Rutas

El bot deja el reporte limpio en:

```text
<Escritorio>\Inasistencias\Inasistencias.xls
```

El despliegue copia el PBIP a:

```text
<Escritorio>\Inasistencias\Dashboard\
```

Los scripts aceptan estas variables de entorno para no depender de una ruta fija:

- `INASISTENCIAS_SOURCE`: archivo de entrada.
- `INASISTENCIAS_DASHBOARD_DATA`: carpeta de CSV procesados.
- `INASISTENCIAS_DASHBOARD_RESTRICTED`: carpeta de la dimensión nominal.
- `INASISTENCIAS_DASHBOARD_OUTPUTS`: carpeta de portales HTML.
- `INASISTENCIAS_PORTAL_AGREGADO` y `INASISTENCIAS_PORTAL_LOCAL`: rutas de salida.

## Uso manual

```powershell
# Desplegar el PBIP en el Escritorio
python -m sofia_bots.dashboard_pipeline --desplegar

# Regenerar CSV y portales desde el archivo del bot
python -m sofia_bots.dashboard_pipeline --actualizar

# Solo probar el ETL en la carpeta del repositorio (sin desplegar)
python dashboard\scripts\01_etl_modelo_estrella.py
```

## Power BI

El tablero no se refresca solo porque cambien los CSV. Después de cada
actualización:

1. Abre `Reporte_Inasistencias_ASTIN.pbip` o el lanzador
   `Abrir Dashboard Power BI.bat` de la carpeta `Inasistencias`.
2. Usa **Inicio > Actualizar**.
3. Guarda si quieres conservar la vista.

## Privacidad

`data/restricted` y los portales `outputs/portal_local*` contienen nombres de
aprendices. Están excluidos de Git y no deben compartirse ni publicarse. El
portal agregado (`portal_astin.html`) no incluye datos personales.
