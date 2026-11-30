# Manual de usuario — SOFIABOT Inasistencias y Tablero ASTIN

| Dato | Valor |
| --- | --- |
| Versión del manual | 1.0 |
| Fecha | 30 de noviembre de 2026 |
| Audiencia | Usuarios del tablero, responsables del bot y personal de apoyo técnico |
| Alcance | Descarga automática del consolidado de inasistencias, tablero Power BI y portales HTML locales |
| Repositorio | `SENA_Sofia_Bots` |

---

## Contenido

1. [Qué hace este sistema](#1-qué-hace-este-sistema)
2. [Requisitos](#2-requisitos)
3. [Primera puesta en marcha](#3-primera-puesta-en-marcha)
4. [Uso diario](#4-uso-diario)
5. [Configuración](#5-configuración)
6. [Carpetas, archivos y registros](#6-carpetas-archivos-y-registros)
7. [Credenciales, privacidad y seguridad](#7-credenciales-privacidad-y-seguridad)
8. [Solución de problemas](#8-solución-de-problemas)
9. [Preguntas frecuentes](#9-preguntas-frecuentes)
10. [Mantenimiento y traslado de equipo](#10-mantenimiento-y-traslado-de-equipo)
11. [Glosario](#11-glosario)
12. [Anexos](#12-anexos)

---

## 1. Qué hace este sistema

El sistema automatiza la descarga y preparación del **Consolidado de Inasistencias**
de SENA Sofia Plus y mantiene actualizado el **tablero de caracterización de
aprendices del Centro ASTIN**.

En cada ejecución:

1. Abre Sofia Plus con las credenciales guardadas.
2. Descarga el reporte de inasistencias.
3. Limpia el archivo y lo deja con las 10 columnas que consume Power BI.
4. Guarda el archivo como `<Escritorio>\Inasistencias\Inasistencias.xls`.
5. Guarda una copia diaria en la carpeta `historico`.
6. Genera el modelo estrella (CSV) que alimenta el tablero.
7. Genera dos portales HTML: uno agregado y uno local con datos nominales.
8. Deja el aviso para refrescar Power BI.

Flujo resumido:

```text
Sofia Plus
  -> bot descarga y limpia
  -> <Escritorio>\Inasistencias\Inasistencias.xls
  -> copia en historico\
  -> ETL genera CSV en Dashboard\data\processed
  -> portales en Dashboard\outputs
  -> Power BI: Inicio > Actualizar (manual)
```

### Lo que el sistema sí hace

- Ejecuta la descarga todos los días a la hora configurada.
- Reintenta ante fallos de red, navegador o servidor.
- Conserva un histórico de los últimos 30 días (configurable).
- Actualiza los datos del tablero sin intervención manual.
- Registra cada ejecución en un archivo de log.

### Lo que el sistema no hace

- **No refresca Power BI automáticamente.** Hay que abrir el PBIP y usar
  **Inicio > Actualizar**.
- **No cambia la contraseña de Sofia Plus.** Si el portal exige cambiarla, el
  usuario debe hacerlo y luego volver a ejecutar el bot.
- **No publica datos en Internet.** Los portales son locales.
- **No funciona con el equipo apagado o con la sesión cerrada.** La tarea de
  Windows requiere que el usuario tenga sesión iniciada.
- **No reemplaza la validación humana.** El tablero es una ayuda para el análisis;
  las decisiones académicas deben confirmarse con las fuentes oficiales.

---

## 2. Requisitos

### 2.1 Equipo y programas

| Requisito | Detalle |
| --- | --- |
| Sistema operativo | Windows 10 u 11, 64 bits |
| Microsoft Excel | **Obligatorio.** El bot usa Excel para renombrar la hoja del reporte. |
| Power BI Desktop | Necesario para abrir el tablero PBIP. Debe ser una versión compatible con PBIP/PBIR. |
| Conexión a Internet | Necesaria para acceder a Sofia Plus y descargar el reporte. |
| Espacio en disco | Al menos 1 GB libre (el ejecutable pesa aproximadamente 373 MB). |
| Sesión de Windows | El equipo debe estar encendido y con la sesión del usuario iniciada a la hora programada. |
| Permisos | El usuario debe poder crear una tarea en el Programador de tareas de Windows. |

### 2.2 Si se usa el ejecutable

El archivo es:

```text
dist\SOFIABOT_Inasistencias_Completo.exe
```

Ventajas:

- No requiere instalar Python para descargar el reporte.
- Incluye el navegador Chromium de Playwright.
- Reutiliza `.env`, `config.json` y `logs` del proyecto cuando el `.exe` está
  dentro de la carpeta `dist`.

Limitación importante: **el ejecutable no puede ejecutar los scripts sueltos del
tablero**. Para actualizar el dashboard necesita:

- El entorno virtual `.venv` en la raíz del proyecto, o
- La variable `SOFIABOT_PYTHON` apuntando a un Python con `pandas`, `openpyxl` y
  `xlrd`.

Si el `.exe` se copia fuera del proyecto, usa su propia carpeta para `.env`,
`config.json` y `logs`, y necesita `SOFIABOT_PYTHON` para el tablero.

### 2.3 Si se usa Python directamente

Se requiere Python 3.10 o superior y las dependencias del archivo
`requirements.txt`:

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

Si no existe `.venv`, se puede crear:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

---

## 3. Primera puesta en marcha

La primera ejecución es la más importante: crea la carpeta operativa, despliega el
tablero, registra la tarea diaria y guarda las credenciales.

### 3.1 Antes de empezar

1. Cierra Excel y Power BI.
2. Verifica que tienes tu documento y contraseña vigentes de Sofia Plus.
3. Confirma que el equipo tiene conexión a Internet.
4. Si vas a usar el ejecutable, verifica que exista:

   ```text
   dist\SOFIABOT_Inasistencias_Completo.exe
   ```

### 3.2 Opción A: ejecutar el programa con interfaz

1. Abre la carpeta del proyecto.
2. Haz doble clic en:

   ```text
   dist\SOFIABOT_Inasistencias_Completo.exe
   ```

   También puedes ejecutarlo desde PowerShell:

   ```powershell
   cd "C:\Users\capatino\Documents\Software con códex"
   .\dist\SOFIABOT_Inasistencias_Completo.exe
   ```

3. En la primera ejecución aparece un mensaje de bienvenida. Léelo y acepta.
4. Escribe tu **documento** y **contraseña** de Sofia Plus en el cuadro de
   credenciales.
5. El navegador se abrirá y comenzará la descarga. **No cierres el navegador ni la
   ventana del programa** mientras trabaja.
6. Al terminar, aparecerá un mensaje con:
   - La ruta del archivo descargado.
   - La ruta del tablero.
   - El estado de la tarea diaria.
   - Las advertencias, si hubo alguna.

### 3.3 Opción B: ejecutar con Python

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
.\.venv\Scripts\python.exe -m bots.sofiabot_inasistencias_app
```

El comportamiento es el mismo: crea la carpeta, despliega el tablero, registra la
tarea, pide credenciales si faltan y descarga el reporte.

### 3.4 Qué debe crearse

Al finalizar la primera ejecución debe existir esta estructura:

```text
<Escritorio>\Inasistencias\
  Inasistencias.xls
  control_inasistencias.xlsx
  Abrir Dashboard Power BI.bat
  historico\
    Inasistencias_AAAAMMDD.xls
  Dashboard\
    Reporte_Inasistencias_ASTIN.pbip
    CaracterizacionAprendicesASTIN.SemanticModel\
    CaracterizacionAprendicesASTIN.Report\
    data\processed\
    data\restricted\
    outputs\
    estado_actualizacion.json
    LEEME.txt
```

### 3.5 Verificar que quedó bien

Ejecuta:

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
.\.venv\Scripts\python.exe test_scheduler.py
```

Debes ver algo similar a:

```text
Modo diario: activado
Hora configurada: 13:00
Carpeta destino: C:\Users\capatino\Desktop\Inasistencias
Tarea Windows: Listo
Próxima ejecución: 2026-11-30 13:00
```

También puedes comprobar la tarea directamente:

```powershell
schtasks /Query /TN "SOFIABOT_Inasistencias_Diaria" /FO LIST
```

### 3.6 Primera apertura del tablero

1. Abre el lanzador:

   ```text
   <Escritorio>\Inasistencias\Abrir Dashboard Power BI.bat
   ```

   O abre directamente:

   ```text
   <Escritorio>\Inasistencias\Dashboard\Reporte_Inasistencias_ASTIN.pbip
   ```

2. Si Power BI muestra un aviso de vista previa para PBIP, actívalo en
   **Archivo > Opciones > Características de vista previa**.
3. Cuando el proyecto cargue, usa **Inicio > Actualizar**.
4. Espera a que termine la actualización y guarda si quieres conservar la vista.

---

## 4. Uso diario

### 4.1 Ejecución automática

La tarea `SOFIABOT_Inasistencias_Diaria` se ejecuta todos los días a la hora
configurada (por defecto, **13:00**).

Antes de la hora programada:

- Deja el equipo encendido.
- Mantén la sesión de Windows iniciada.
- Cierra Excel y Power BI si tienes abierto `Inasistencias.xls`.
- Verifica que haya conexión a Internet.

Durante la ejecución:

- El bot trabaja en segundo plano con el navegador en modo `headless`.
- No es necesario abrir ninguna ventana.
- Puede tardar varios minutos según la velocidad de Sofia Plus.

Después de la ejecución:

1. Abre el tablero.
2. Usa **Inicio > Actualizar**.
3. Revisa la fecha de corte y los indicadores.

### 4.2 Ejecución manual

Si necesitas actualizar fuera de la hora programada:

**Con el ejecutable:**

```text
dist\SOFIABOT_Inasistencias_Completo.exe
```

**Con Python:**

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
.\.venv\Scripts\python.exe -m bots.sofiabot_inasistencias_app
```

**Solo el bot, sin interfaz gráfica:**

```powershell
.\.venv\Scripts\python.exe -m bots.descargar_inasistencias
```

Si el archivo ya está descargado y solo quieres regenerar el tablero:

```powershell
.\.venv\Scripts\python.exe test_scheduler.py --solo-dashboard
```

### 4.3 Abrir el tablero Power BI

1. Abre `Abrir Dashboard Power BI.bat` o el archivo `.pbip`.
2. Espera a que cargue el modelo.
3. Usa **Inicio > Actualizar**.
4. Revisa las seis páginas del reporte.
5. Guarda el archivo si hiciste cambios de vista.

Si el tablero estaba abierto cuando se redesplegó el modelo o el reporte, ciérralo
y vuelve a abrirlo.

### 4.4 Consultar los portales HTML

Los portales se generan en:

```text
<Escritorio>\Inasistencias\Dashboard\outputs\
```

| Archivo | Contenido | ¿Se puede compartir? |
| --- | --- | --- |
| `portal_astin.html` | Indicadores agregados, sin nombres ni documentos de aprendices | Sí, con fines institucionales |
| `portal_local_completo.html` | Consulta nominal: nombres, ficha, instructor, fechas y horas | **No.** Contiene datos personales. |

Para abrirlos, haz doble clic sobre el archivo. No necesitan Internet ni un
servidor local.

Para borrar el portal nominal:

```powershell
Remove-Item "<Escritorio>\Inasistencias\Dashboard\outputs\portal_local_completo.html"
```

### 4.5 Revisar si la ejecución fue exitosa

**Estado de la tarea:**

```powershell
.\.venv\Scripts\python.exe test_scheduler.py
```

**Última actualización del tablero:**

```powershell
Get-Content "<Escritorio>\Inasistencias\Dashboard\estado_actualizacion.json"
```

**Log diario:**

```powershell
Get-Content "logs\ejecucion_diaria.log" -Tail 40
```

Busca líneas como:

```text
Ejecución diaria completada correctamente.
```

o:

```text
Se agotaron los intentos.
```

---

## 5. Configuración

La configuración vive en `config.json`, en la raíz del proyecto. Se crea
automáticamente en la primera ejecución y está excluido de Git.

### 5.1 Campos de `config.json`

| Campo | Valor por defecto | Para qué sirve |
| --- | --- | --- |
| `modo_diario_activo` | `true` | Activa o desactiva la tarea diaria. |
| `hora_ejecucion` | `"13:00"` | Hora de ejecución en formato HH:MM (24 horas). |
| `ruta_destino` | `""` | Carpeta operativa. Vacío = detectar el Escritorio real. |
| `reintentos_minutos` | `[5, 15, 30]` | Minutos de espera antes de cada reintento. |
| `headless` | `true` | `true` = navegador invisible; `false` = navegador visible. |
| `nombre_tarea` | `"SOFIABOT_Inasistencias_Diaria"` | Nombre de la tarea de Windows. |
| `dashboard_habilitado` | `true` | Actualiza el tablero después de descargar. |
| `generar_portal_local` | `true` | Genera el portal nominal con PII. |
| `conservar_historico_dias` | `30` | Cantidad de copias diarias que se conservan. |
| `zona_horaria` | `"SA Pacific Standard Time"` | Zona horaria de referencia (Colombia). |

### 5.2 Cambiar la hora de ejecución

No basta con editar `config.json`: hay que reprogramar la tarea de Windows.

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
.\.venv\Scripts\python.exe test_scheduler.py --programar 06:30
```

El comando actualiza `config.json` y reemplaza la tarea
`SOFIABOT_Inasistencias_Diaria`.

Para confirmar:

```powershell
.\.venv\Scripts\python.exe test_scheduler.py
```

### 5.3 Desactivar y reactivar la ejecución diaria

Desactivar:

```powershell
.\.venv\Scripts\python.exe test_scheduler.py --cancelar
```

Reactivar:

```powershell
.\.venv\Scripts\python.exe test_scheduler.py --programar 13:00
```

Cancelar la tarea no borra los datos ni el tablero. Solo impide que se ejecute
automáticamente.

### 5.4 Cambiar la carpeta destino

1. Edita `config.json` y escribe la nueva ruta en `ruta_destino`. Puedes dejarla
   vacía para usar el Escritorio detectado automáticamente.
2. Despliega el tablero en la nueva ubicación:

   ```powershell
   .\.venv\Scripts\python.exe -m sofia_bots.dashboard_pipeline --desplegar
   ```

3. La próxima ejecución del bot descargará el archivo en la nueva carpeta.

La variable de entorno `INASISTENCIAS_SALIDA` tiene prioridad sobre
`ruta_destino`. Úsala solo si necesitas una ubicación temporal.

### 5.5 Cambiar reintentos, histórico o modo visible

Edita `config.json` y guarda. Estos cambios no requieren reprogramar la tarea:

```json
{
  "reintentos_minutos": [5, 15, 30],
  "headless": true,
  "conservar_historico_dias": 30
}
```

- Para ver el navegador durante una prueba, pon `headless` en `false`.
- Para conservar más histórico, aumenta `conservar_historico_dias`.
- Para no generar el portal nominal, pon `generar_portal_local` en `false`.

### 5.6 Desactivar solo el tablero

Si quieres descargar el reporte pero no actualizar el tablero:

```json
{
  "dashboard_habilitado": false
}
```

El bot seguirá guardando `Inasistencias.xls` y el histórico.

### 5.7 Cambiar el nombre de la tarea

1. Cancela la tarea actual:

   ```powershell
   .\.venv\Scripts\python.exe test_scheduler.py --cancelar
   ```

2. Cambia `nombre_tarea` en `config.json`.
3. Programa la tarea nueva:

   ```powershell
   .\.venv\Scripts\python.exe test_scheduler.py --programar 13:00
   ```

---

## 6. Carpetas, archivos y registros

### 6.1 Carpeta operativa

```text
<Escritorio>\Inasistencias\
```

| Elemento | Descripción |
| --- | --- |
| `Inasistencias.xls` | Reporte limpio que consume Power BI. |
| `control_inasistencias.xlsx` | Bitácora de descargas: clave, estado, detalle y fecha. |
| `Abrir Dashboard Power BI.bat` | Abre el PBIP con doble clic. |
| `historico\` | Copias diarias del reporte. |
| `Dashboard\` | Proyecto Power BI y datos procesados. |

### 6.2 Carpeta del tablero

```text
<Escritorio>\Inasistencias\Dashboard\
```

| Elemento | Descripción |
| --- | --- |
| `Reporte_Inasistencias_ASTIN.pbip` | Punto de entrada del proyecto Power BI. |
| `CaracterizacionAprendicesASTIN.SemanticModel\` | Modelo TMDL. |
| `CaracterizacionAprendicesASTIN.Report\` | Reporte PBIR de seis páginas. |
| `data\processed\` | CSV del modelo estrella. |
| `data\restricted\` | Dimensión nominal con nombres. **PII.** |
| `outputs\` | Portales HTML. |
| `estado_actualizacion.json` | Último corte, resultados y aviso de refresco. |
| `LEEME.txt` | Instrucciones breves para abrir el tablero. |

### 6.3 Histórico

```text
<Escritorio>\Inasistencias\historico\Inasistencias_AAAAMMDD.xls
```

- Se conservan los últimos 30 archivos por defecto.
- Si se ejecuta dos veces el mismo día, se sobrescribe la copia de ese día.
- Para cambiar la retención, edita `conservar_historico_dias`.

### 6.4 Logs

| Archivo | Contenido |
| --- | --- |
| `logs\ejecucion_diaria.log` | Rutina diaria: inicio, reintentos, errores y resultado. Rotativo (2 MB × 5). |
| `logs\sofiabot_app.log` | Diagnóstico del programa con interfaz gráfica. |
| `logs\inasistencias_programada_AAAAMMDD.log` | Solo si se usa el lanzador antiguo, sin tablero. |

### 6.5 Archivos que no se deben borrar

- `Inasistencias.xls`: es la fuente del tablero.
- `control_inasistencias.xlsx`: sirve para auditar las descargas.
- `Dashboard\data\processed\`: sin estos CSV, Power BI no puede refrescar.
- `config.json`: contiene la hora y la ruta operativa.
- `.env`: contiene las credenciales. No se comparte, pero tampoco se borra sin
  volver a configurarlas.

---

## 7. Credenciales, privacidad y seguridad

### 7.1 Dónde se guardan las credenciales

Se guardan en el archivo `.env`, en la raíz del proyecto:

```text
SOFIA_USUARIO=...
SOFIA_PASSWORD=...
```

- `.env` está excluido de Git.
- La contraseña nunca se imprime en consola ni en los logs.
- Cualquier proceso del usuario puede leer el archivo. Protégelo con los permisos
  de Windows y no lo envíes por correo ni por chat.

> **Pendiente de seguridad:** migrar la contraseña al Administrador de credenciales
> de Windows (`keyring`/DPAPI). Está documentado como recomendación, pero aún no
> implementado.

### 7.2 Cambiar la contraseña

Si cambiaste la contraseña en Sofia Plus:

1. Vuelve a ejecutar el programa con interfaz.
2. Cuando Sofia Plus rechace la clave anterior, el bot pedirá la nueva.
3. Escribe la contraseña nueva y guarda.

También puedes forzar el cuadro de credenciales:

```powershell
.\.venv\Scripts\python.exe -m bots.descargar_inasistencias --pedir-credenciales --forzar-credenciales
```

### 7.3 Cuenta bloqueada o contraseña caducada

- **Contraseña caducada:** el bot no puede cambiarla. Ingresa al portal, cámbiala
  y vuelve a ejecutar el bot.
- **Cuenta bloqueada:** no insistas con reintentos. Contacta a Sofia Plus o a la
  mesa de ayuda institucional.
- **Credenciales inválidas:** el bot no reintenta automáticamente para no agravar
  un bloqueo.

### 7.4 Datos personales

Contienen datos personales:

- `Dashboard\data\restricted\DIM_APRENDIZ_PII.csv`
- `Dashboard\outputs\portal_local_completo.html`
- `historico\Inasistencias_AAAAMMDD.xls` (incluye nombres)
- `Inasistencias.xls`

Recomendaciones:

- No los envíes por canales abiertos.
- No los subas a Git, SharePoint público ni servicios en la nube no autorizados.
- No los dejes en equipos compartidos.
- Borra el portal nominal cuando termines una revisión.
- Usa un equipo institucional con disco cifrado y bloqueo de pantalla.

### 7.5 Buenas prácticas

- Cierra Excel antes de la ejecución programada.
- No ejecutes dos instancias del bot al mismo tiempo.
- No edites `Inasistencias.xls` mientras el bot trabaja.
- Revisa el log si el tablero no muestra datos nuevos.
- Mantén actualizado Power BI Desktop.

---

## 8. Solución de problemas

### 8.1 Tabla rápida

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| No aparece el cuadro de credenciales | Ya hay credenciales guardadas en `.env` | Ejecuta con `--forzar-credenciales` o borra las claves de `.env` y vuelve a empezar. |
| Sofia Plus rechaza la contraseña | Cambio de clave, caducidad o error de digitación | Revisa la clave en el portal y vuelve a ejecutar el bot. |
| El bot se queda en el navegador | Portal lento o error de red | Espera; revisa `logs\ejecucion_diaria.log`; verifica Internet. |
| `No se encontró chrome.exe` | Faltan los navegadores de Playwright | Ejecuta `python -m playwright install chromium` o usa el `.exe`. |
| `No se pudo renombrar la hoja` | Excel no está instalado o está bloqueado | Instala Microsoft Excel, ciérralo y reintenta. |
| `El archivo está en uso` | Excel, Power BI u otro programa tiene abierto el archivo | Cierra el programa y vuelve a ejecutar. |
| La tarea no se ejecutó | Equipo apagado, sesión cerrada o tarea deshabilitada | Revisa `test_scheduler.py`; inicia sesión; verifica la hora. |
| La tarea muestra `Último resultado: -2147024891` o `2147942405` | La acción quedó mal registrada (ruta partida por un espacio) | Vuelve a programar la tarea con `test_scheduler.py --programar HH:MM`. |
| El tablero no muestra datos nuevos | Falta el refresco manual de Power BI | Abre el PBIP y usa **Inicio > Actualizar**. |
| Power BI no abre el PBIP | Versión antigua o vista previa desactivada | Actualiza Power BI Desktop y activa la vista previa PBIP. |
| Faltan los CSV del tablero | El ETL falló | Revisa el log y ejecuta `test_scheduler.py --solo-dashboard`. |
| El portal local no abre | Archivo movido o eliminado | Regenera con `--solo-dashboard` o con el pipeline. |
| `config.json no es JSON válido` | Coma, llave o comilla incorrecta | Corrige el JSON o restaura los valores por defecto. |
| No se pudo registrar la tarea | Permisos insuficientes | Ejecuta `test_scheduler.py --programar HH:MM` con tu usuario; revisa el Programador de tareas. |
| El tablero quedó sin datos tras la primera ejecución | No se encontró `.venv` o `SOFIABOT_PYTHON` | Instala las dependencias o define `SOFIABOT_PYTHON`. |

### 8.2 Cómo revisar el log

```powershell
Get-Content "C:\Users\capatino\Documents\Software con códex\logs\ejecucion_diaria.log" -Tail 60
```

Busca la palabra `ERROR` y la hora del fallo. Cada intento registra:

```text
Intento 1/4 falló: ...
```

Si el error es de credenciales, el log lo indica y no se reintenta.

### 8.3 Cómo probar sin esperar los reintentos

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
.\.venv\Scripts\python.exe test_scheduler.py --simular --sin-reintentos
```

> Este comando hace una descarga real y puede reemplazar el archivo del día.
> Úsalo solo cuando sea necesario.

### 8.4 Cómo reprocesar el tablero sin descargar

```powershell
.\.venv\Scripts\python.exe test_scheduler.py --solo-dashboard
```

Útil si el archivo `Inasistencias.xls` ya está actualizado y solo falló el ETL o
los portales.

### 8.5 Qué información enviar a soporte

Incluye:

- Fecha y hora del fallo.
- Captura de pantalla del mensaje.
- Últimas 40 líneas de `logs\ejecucion_diaria.log`.
- Salida de `test_scheduler.py`.
- Versión de Windows, Excel y Power BI.

**Nunca envíes** el archivo `.env`, la contraseña ni el portal nominal.

---

## 9. Preguntas frecuentes

**¿Puedo cambiar la hora de ejecución?**
Sí. Usa `test_scheduler.py --programar HH:MM`. No basta con editar `config.json`.

**¿El bot funciona si cierro la sesión de Windows?**
No. La tarea está configurada como “Solo interactivo”: requiere que el usuario
tenga sesión iniciada. El equipo puede estar bloqueado, pero no cerrado.

**¿Power BI se actualiza solo?**
No. El bot deja los CSV listos, pero el refresco del modelo se hace manualmente
con **Inicio > Actualizar**.

**¿Puedo compartir el tablero?**
Puedes compartir el portal agregado `portal_astin.html`. No compartas
`portal_local_completo.html`, `data\restricted` ni los archivos de `historico`
porque contienen datos personales.

**¿Qué pasa si Sofia Plus cambia su página?**
El bot puede fallar en la navegación. Revisa el log y reporta el cambio para
actualizar los selectores.

**¿Qué pasa si la contraseña cambia?**
Vuelve a ejecutar el programa con interfaz; el bot pedirá la clave nueva cuando
Sofia Plus la rechace.

**¿Puedo ejecutar el bot dos veces el mismo día?**
Sí, pero la copia del histórico de ese día se sobrescribe. El archivo principal
también se reemplaza.

**¿Dónde está el archivo que lee Power BI?**
En `<Escritorio>\Inasistencias\Inasistencias.xls`.

**¿Puedo mover la carpeta a otro equipo?**
Sí, pero debes reinstalar dependencias, copiar `.env` de forma segura, desplegar
el tablero y volver a registrar la tarea.

**¿Cómo desinstalo el sistema?**
Cancela la tarea con `test_scheduler.py --cancelar`. Luego elimina la carpeta
operativa y, si corresponde, la carpeta del proyecto. Haz copia de seguridad antes
de borrar el histórico.

---

## 10. Mantenimiento y traslado de equipo

### 10.1 Lista de verificación diaria

- [ ] El equipo está encendido y con sesión iniciada.
- [ ] Hay conexión a Internet.
- [ ] Excel está cerrado.
- [ ] La tarea se ejecutó a la hora prevista.
- [ ] El tablero se refrescó con **Inicio > Actualizar**.

### 10.2 Lista de verificación semanal

- [ ] Revisar `logs\ejecucion_diaria.log` en busca de errores.
- [ ] Confirmar que el histórico tiene las copias recientes.
- [ ] Abrir el tablero y validar la fecha de corte.
- [ ] Revisar el espacio libre en disco.

### 10.3 Lista de verificación mensual

- [ ] Verificar que la contraseña de Sofia Plus sigue vigente.
- [ ] Revisar que la tarea siga registrada y habilitada.
- [ ] Confirmar que Power BI Desktop abre el PBIP sin errores.
- [ ] Borrar portales nominales antiguos que ya no se necesiten.
- [ ] Revisar que `.env` no se haya compartido ni copiado a otro equipo.

### 10.4 Traslado a otro equipo

1. Instala Python, Excel y Power BI Desktop.
2. Copia el proyecto (sin `.venv`, sin `config.json` y sin `.env` por canales
   seguros).
3. Crea el entorno virtual e instala dependencias:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m playwright install chromium
   ```

4. Copia `.env` de forma segura o vuelve a ingresar las credenciales.
5. Ejecuta el programa con interfaz para desplegar el tablero.
6. Programa la tarea con `test_scheduler.py --programar HH:MM`.
7. Abre el tablero y refresca.

### 10.5 Actualizar el diseño del tablero

Si cambió el modelo o el reporte en el proyecto:

```powershell
.\.venv\Scripts\python.exe -m sofia_bots.dashboard_pipeline --desplegar --forzar
```

Cierra Power BI antes de ejecutar el comando. Después, abre el PBIP y refresca.

---

## 11. Glosario

| Término | Significado |
| --- | --- |
| **PBIP** | Proyecto de Power BI basado en archivos, con modelo y reporte separados. |
| **PBIR** | Formato del reporte de Power BI dentro del PBIP. |
| **TMDL** | Lenguaje de definición del modelo semántico de Power BI. |
| **ETL** | Proceso que extrae, transforma y carga los datos. |
| **Modelo estrella** | Diseño de datos con una tabla de hechos y dimensiones. |
| **PII** | Información personal identificable (nombres, documentos, etc.). |
| **Headless** | Navegador sin ventana visible. |
| **CSV** | Archivo de texto con datos separados por comas. |
| **Tarea programada** | Ejecución automática administrada por Windows. |
| **Portal agregado** | Página HTML con totales e indicadores, sin datos nominales. |
| **Portal local** | Página HTML con consulta nominal; contiene PII. |

---

## 12. Anexos

### Anexo A. Comandos de referencia

```powershell
# Ir a la carpeta del proyecto
cd "C:\Users\capatino\Documents\Software con códex"

# Primera ejecución con interfaz
.\.venv\Scripts\python.exe -m bots.sofiabot_inasistencias_app

# Descarga sin interfaz
.\.venv\Scripts\python.exe -m bots.descargar_inasistencias

# Forzar credenciales nuevas
.\.venv\Scripts\python.exe -m bots.descargar_inasistencias --pedir-credenciales --forzar-credenciales

# Estado de la tarea y última actualización
.\.venv\Scripts\python.exe test_scheduler.py

# Cambiar la hora
.\.venv\Scripts\python.exe test_scheduler.py --programar 06:30

# Cancelar la tarea
.\.venv\Scripts\python.exe test_scheduler.py --cancelar

# Simular la rutina sin esperar reintentos
.\.venv\Scripts\python.exe test_scheduler.py --simular --sin-reintentos

# Reprocesar el tablero sin descargar
.\.venv\Scripts\python.exe test_scheduler.py --solo-dashboard

# Desplegar el tablero
.\.venv\Scripts\python.exe -m sofia_bots.dashboard_pipeline --desplegar

# Actualizar CSV y portales desde Inasistencias.xls
.\.venv\Scripts\python.exe -m sofia_bots.dashboard_pipeline --actualizar

# Ver el log diario
Get-Content "logs\ejecucion_diaria.log" -Tail 60
```

### Anexo B. Contrato de datos del archivo limpio

El archivo `Inasistencias.xls` debe tener:

- Una sola fila de encabezados.
- Hoja llamada `Inasistencias`.
- Contenido XLSX aunque la extensión sea `.xls`.
- Estas 10 columnas, en este orden:

```text
Instructor, Ficha, Programa, Apellidos, Nombres,
Identificacion Aprendiz, Fecha Inicio, Fecha Fin, Cant.horas, Justificacion
```

Power Query no debe aplicar `Table.Skip(1)`: el archivo ya viene limpio.

### Anexo C. Estructura técnica resumida

```text
bots/
  descargar_inasistencias.py      Descarga, limpieza y registro.
  sofiabot_inasistencias_app.py   Interfaz gráfica y despliegue.

sofia_bots/
  config.py                       config.json y rutas.
  scheduler_manager.py            Tarea diaria de Windows.
  dashboard_pipeline.py           Despliegue, ETL y portales.
  daily_job.py                    Rutina diaria y reintentos.

dashboard/
  Reporte_Inasistencias_ASTIN.pbip
  CaracterizacionAprendicesASTIN.SemanticModel/
  CaracterizacionAprendicesASTIN.Report/
  scripts/                        ETL, modelo, reporte y portales.
  web/assets/aggregate.js         Agregación de la página 05.
  docs/                           Documentación del modelo y portales.
```

### Anexo D. Registro de cambios del manual

| Versión | Fecha | Cambio |
| --- | --- | --- |
| 1.0 | 2026-11-30 | Versión inicial: primera ejecución, uso diario, configuración, seguridad y solución de problemas. |

---

## Soporte

Para reportar un problema, reúne la información descrita en la sección 8.5 y
contacta al responsable del proyecto o a la mesa de ayuda institucional.

No envíes credenciales, `.env`, archivos `*.xls` con datos personales ni el portal
nominal.
