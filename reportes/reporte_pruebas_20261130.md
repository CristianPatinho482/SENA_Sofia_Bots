# Reporte de pruebas — SOFIABOT Inasistencias

| Dato | Valor |
| --- | --- |
| Fecha de ejecución | 30 de noviembre de 2026, 14:18 |
| Rama | `perf/navegacion-rapida` |
| Commit | `da261b8` |
| Python | 3.14.5 |
| Sistema | Windows 11 (10.0.26100) |
| Resultado global | **40/40 pruebas aprobadas** |

---

## 1. Resumen

| Indicador | Valor |
| --- | --- |
| Pruebas ejecutadas | 40 |
| Aprobadas | 40 |
| Fallidas | 0 |
| Errores | 0 |
| Omitidas | 0 |
| Tiempo total de las suites | 1,33 s |
| Compilación de módulos | Correcta |
| Esquema del limpiador | Correcto (10 columnas) |
| Arranque de la tarea programada | Correcto (resultado 0) |
| Ejecutable recompilado | Sí (372,6 MB) |

**Conclusión:** la corrección del registro de la tarea diaria quedó incluida en el
ejecutable y no introdujo regresiones. Las 40 pruebas y los tres chequeos
adicionales pasaron sin fallos.

---

## 2. Compilación del ejecutable

Se ejecutó `crear_ejecutable_sofiabot.bat`, que instala dependencias, verifica
Chromium y empaqueta la aplicación con PyInstaller.

| Dato | Valor |
| --- | --- |
| Comando | `crear_ejecutable_sofiabot.bat` |
| PyInstaller | 6.22.2 |
| Hooks contrib | 2026.7 |
| Python del entorno | 3.14.5 |
| Archivo generado | `dist\SOFIABOT_Inasistencias_Completo.exe` |
| Tamaño | 372,6 MB |
| Fecha del binario | 2026-11-30 14:17:31 |
| Resultado | Build complete |

Advertencias no bloqueantes registradas por PyInstaller:

- `greenlet.tests`: no se recolectaron sus submodules porque `psutil` no está
  instalado. Son pruebas internas de la dependencia, no código de la aplicación.
- `jinja2` no encontrado: es una dependencia opcional del estilo de pandas; el
  proyecto no la usa.

Ninguna de las dos advertencias afecta la descarga, la limpieza ni el tablero.

---

## 3. Suites ejecutadas

### 3.1 Integración, credenciales y automatización diaria

Comando:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Métrica | Valor |
| --- | --- |
| Pruebas | 33 |
| Aprobadas | 33 |
| Fallidas | 0 |
| Errores | 0 |
| Omitidas | 0 |
| Duración | 0,216 s |

Cobertura:

- Persistencia y recuperación de credenciales en `.env`.
- La contraseña no se imprime en la salida estándar.
- Resolución de credenciales en modo interactivo y no interactivo.
- Errores de login y de Chromium sin reintentos innecesarios.
- Creación de la carpeta de salida y nombre exacto `Inasistencias.xls`.
- Raíz de datos del `.exe` dentro y fuera de `dist`.
- Limpieza integrada: sobrescritura atómica, archivo separado, fallo sin
  destruir el original e idempotencia.
- Configuración: horas válidas, valores por defecto, normalización y prioridad
  de `INASISTENCIAS_SALIDA`.
- Modelo TMDL: reemplazo de rutas, idempotencia y `dry-run`.
- Histórico: copia diaria y poda por retención.
- Entorno del tablero y existencia del Python del proyecto.
- **Nuevas:** registro de la tarea con ruta que contiene espacios (usa
  PowerShell) y con ruta sin espacios (usa `schtasks`).

### 3.2 FSM original del limpiador

Comando:

```powershell
cd "Proyecto Limpiador Inasistencias"
..\.venv\Scripts\python.exe -m unittest test_fsm_inasistencias -v
```

| Métrica | Valor |
| --- | --- |
| Pruebas | 7 |
| Aprobadas | 7 |
| Fallidas | 0 |
| Errores | 0 |
| Omitidas | 0 |
| Duración | 0,004 s |

Cobertura: fila normal, fila desplazada, descarte de ruido, nombres compuestos,
recuperación de errores y las dos plantillas reales del reporte (dispersa y
compacta).

---

## 4. Chequeos adicionales

| Chequeo | Resultado | Detalle |
| --- | --- | --- |
| `compileall` de `bots`, `sofia_bots`, `tests` y FSM | OK | Todos los módulos compilan. |
| Importación y esquema del limpiador | OK | 10 columnas en el orden esperado. |
| Arranque de tarea con ruta que contiene espacios | OK | Tarea temporal con el mismo lanzador; resultado 0 a las 14:18:23. |

El tercer chequeo reproduce el escenario que fallaba antes: una acción de
Windows con la ruta `...\Software con códex\ejecutar_inasistencias_diaria.bat`.
La tarea temporal se eliminó después de la prueba.

---

## 5. Estado de la tarea diaria

| Dato | Valor |
| --- | --- |
| Nombre | `SOFIABOT_Inasistencias_Diaria` |
| Estado | Listo |
| Modo | Solo interactivo |
| Hora | 13:00 |
| Próxima ejecución | 2026-12-01 13:00 |
| Última ejecución | 2026-11-30 13:06 |
| Último resultado | `2147942405` (`0x80070005`, anterior a la corrección) |

El resultado anterior corresponde a la tarea mal registrada, que partía la ruta
en el espacio de `Software con códex`. La tarea ya fue reemplazada por la versión
correcta; el próximo ciclo es el que valida la ejecución completa.

---

## 6. Pruebas no ejecutadas

| Prueba | Motivo |
| --- | --- |
| Navegación real contra Sofia Plus | Requiere credenciales vigentes y red; se valida con el bot interactivo. |
| Descarga y limpieza de un reporte real | Depende del portal y de Excel; no es determinista en CI. |
| Refresco del modelo en Power BI | Requiere Power BI Desktop y el PBIP abierto. |
| Apertura del `.exe` recompilado | Abre una ventana gráfica e inicia el flujo; se valida manualmente. |

---

## 7. Artefactos generados

| Archivo | Contenido |
| --- | --- |
| `reportes/dashboard_pruebas.html` | Tablero visual con el detalle prueba por prueba. |
| `reportes/resultados_pruebas.json` | Resultados estructurados (estados, duraciones, chequeos). |
| `reportes/reporte_pruebas_20261130.md` | Este reporte. |
| `logs/pruebas_20261130_integracion.log` | Salida completa de las 33 pruebas. |
| `logs/pruebas_20261130_fsm.log` | Salida completa de las 7 pruebas FSM. |
| `dist/SOFIABOT_Inasistencias_Completo.exe` | Ejecutable recompilado con la corrección. |

Para reproducir la corrida:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools\generar_dashboard_pruebas.py
```
