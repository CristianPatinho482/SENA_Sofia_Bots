# Portal local completo con la página 05 nominal

Este modo reemplaza la publicación en Azure como ruta principal de entrega. Genera
un **único archivo HTML autocontenido** con las seis vistas del portal, incluida la
página **05 · Consulta semanal** con nombres de aprendices. El archivo se abre con
doble clic en el equipo del instructor o coordinador autorizado, sin servidor web y
sin conexión a Internet.

> **Regla de oro:** el HTML local contiene datos personales. No se versiona, no se
> publica, no se comparte por correo, chat, WhatsApp ni almacenamiento en la nube
> abierto. Úselo solo en el equipo autorizado y bórrelo cuando termine la revisión.

## 1. Qué incluye

| Vista | Contenido | Datos sensibles |
|---|---|---|
| 00 · Inicio | KPIs, tendencia mensual, justificación, fichas y programas | No |
| 01 · Caracterización | Riesgo por aprendiz, programas y líneas de formación | No |
| 02 · Fichas y programas en riesgo | Índice de riesgo y priorización | No |
| 03 · Análisis detallado | Programas, motivos y participación | No |
| 04 · Calidad de datos | Duplicados, revisión, cobertura y límites | No |
| 05 · Consulta semanal | Filtros por ficha, instructor, fechas y búsqueda; KPIs; semáforo; CSV | **Sí** |

Las cinco primeras vistas son las mismas del portal agregado. La página 05 se
calcula con la lógica compartida `web/assets/aggregate.js`, para que el semáforo
y los totales coincidan.

## 2. Requisitos

- Python 3.10 o superior con las dependencias del ETL (`pandas`, `xlrd`).
- El archivo de inasistencias ya descargado por el bot en `<Escritorio>\Inasistencias`.
- `data/processed/FACT_INASISTENCIAS.csv` y `data/restricted/DIM_APRENDIZ_PII.csv`
  generados por el ETL. Ambos están excluidos de Git.
- Chart.js local en `tools/chartjs/chart.umd.min.js` (ya incluido en el proyecto).

## 3. Generación manual

Desde PowerShell, en la carpeta del proyecto:

```powershell
python .\scripts\12_generar_portal_local.py
```

Salida:

```text
outputs\portal_local_completo.html
```

El comando informa el número de registros, aprendices, rango de fechas y tamaño.
El archivo queda excluido por `.gitignore` mediante `/outputs/portal_local*.html`.

Para abrirlo:

```powershell
Start-Process .\outputs\portal_local_completo.html
```

También puede abrirlo con doble clic desde el Explorador de Windows. No necesita
`localhost`, un servidor HTTP ni conexión a Internet: los datos, Chart.js, el logo
y la lógica de consulta están embebidos en el mismo HTML.

## 4. Generación automática

El pipeline del bot ejecuta el ETL y, al final, genera el portal local completo:

```powershell
python -m sofia_bots.dashboard_pipeline --actualizar
```

El pipeline actual es:

1. `01_etl_modelo_estrella.py` (obligatorio)
2. `04_generar_portal_html.py` (portal agregado)
3. `12_generar_portal_local.py` (portal completo)

Los scripts `02_generar_modelo_tmdl.py` y `03_generar_reporte_pbir.py` solo se
ejecutan cuando cambia el diseño del modelo o del reporte, no en cada descarga.
La tarea diaria (`ejecutar_inasistencias_diaria.bat`) aplica el mismo pipeline
sobre el tablero desplegado en `<Escritorio>\Inasistencias\Dashboard`.

## 5. Demostración sintética

Para revisar la interfaz sin datos reales:

```powershell
python .\scripts\12_generar_portal_local.py --demo
```

Salida:

```text
outputs\portal_local_demo.html
```

Usa `web/data/demo_consulta.json` (453 registros y 72 aprendices sintéticos). Este
archivo sí puede compartirse para revisión de interfaz, pero no debe presentarse
como información institucional.

## 6. Uso de la página 05

1. Abra el portal y seleccione **05 · Consulta semanal** en la barra lateral.
2. Elija ficha, instructor, fecha inicial y fecha final. La búsqueda filtra por
   nombre o parte del nombre.
3. Revise los KPIs: aprendices únicos, inasistencias, horas totales y horas no
   justificadas.
4. El semáforo usa la **peor semana del intervalo**:
   - **Verde:** menos de 12 h no justificadas.
   - **Amarillo:** de 12 a 16 h inclusive.
   - **Rojo:** más de 16 h no justificadas.
5. **Exportar CSV** descarga únicamente las filas del filtro actual. El navegador
   pide confirmación porque el archivo contiene nombres y datos personales.
6. **Restablecer** vuelve a todas las fichas, instructores y al rango completo.

La tabla muestra 100 filas por página; el botón **Mostrar más** agrega otras 100.
El conteo inferior distingue parejas aprendiz/ficha, por eso puede ser mayor que
el KPI de aprendices únicos.

## 7. Seguridad y privacidad

- El HTML local se escribe en `outputs/`, fuera de `web/`, `data/` y del sitio
  publicable.
- El generador rechaza rutas de salida dentro de `web/`, `data/`, `api/` o
  `github-pages/`.
- `data/`, `data/private/`, `data/restricted/`, `outputs/consulta_interna.html` y
  `outputs/portal_local*.html` están excluidos de Git.
- El portal agregado (`web/index.html`, `index.html`, `outputs/portal_astin.html`)
  sigue sin PII y puede publicarse.
- No envíe el HTML local por canales abiertos ni lo deje en equipos compartidos.
- Use un equipo institucional con inicio de sesión, disco cifrado y bloqueo de
  pantalla.
- Al terminar, borre las copias locales con `Remove-Item` sobre el archivo
  generado en `Dashboard\outputs` y revise que no queden CSV nominales dentro de
  `web/data/`.

## 8. Actualización de datos

Ciclo recomendado:

1. El bot descarga el archivo limpio en `<Escritorio>\Inasistencias`.
2. Se ejecuta `python -m sofia_bots.dashboard_pipeline --actualizar` (manual) o
   la tarea diaria de Windows.
3. El ETL regenera `Dashboard\data\processed` y `Dashboard\data\restricted`.
4. El paso 12 regenera `Dashboard\outputs\portal_local_completo.html` con el
   corte nuevo.
5. El instructor o coordinador abre el HTML local y revisa la página 05.
6. Al terminar, borra el HTML local si ya no lo necesita.

El encabezado del portal muestra la fecha de última descarga. La página 05 muestra
la fecha de corte del ETL y el intervalo consultado.

## 9. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `No existe ...FACT_INASISTENCIAS.csv` | El ETL no se ha ejecutado | Ejecute `01_etl_modelo_estrella.py` o `python -m sofia_bots.dashboard_pipeline --actualizar` |
| `No existe ...DIM_APRENDIZ_PII.csv` | El ETL no generó la tabla restringida | Revise que el archivo fuente tenga nombres y vuelva a ejecutar el ETL |
| La página 05 no muestra nombres | El HTML se generó con `--demo` o sin registros | Genere el portal real con `12_generar_portal_local.py` |
| El navegador bloquea la descarga CSV | Política del equipo | Permita la descarga para el archivo local o use otro navegador institucional |
| Los filtros no devuelven filas | Combinación de ficha, instructor y fechas | Use **Restablecer** y ajuste el intervalo |
| El archivo no abre en otro equipo | Ruta o política de ejecución | Copie el HTML por un canal autorizado o genérelo en el equipo destino |

## 10. Relación con Azure

La publicación en Azure Static Web Apps queda fuera del alcance de este
repositorio consolidado. El modo local es la entrega principal: el portal se
genera en `Dashboard\outputs` y no se publica en Internet.

## Referencias

- Generador: [`scripts/12_generar_portal_local.py`](../scripts/12_generar_portal_local.py)
- Agregación compartida: [`web/assets/aggregate.js`](../web/assets/aggregate.js)
- Portal agregado: [`scripts/04_generar_portal_html.py`](../scripts/04_generar_portal_html.py)
