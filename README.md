# Bots Sofia Plus

Base modular para bots de Sena Sofia Plus.

## Documentacion

- `docs/Manual_de_Usuario.md`: manual para operar el bot, el tablero y la
  automatizacion diaria (primera ejecucion, configuracion, seguridad y
  solucion de problemas).
- `docs/Manual_de_Usuario.docx`: version Word del manual, pensada para personal
  no tecnico. Se regenera con `tools/generar_manual_docx.py`.
- `README.md`: guia tecnica completa (este archivo).
- `AGENTS.md`: resumen operativo para agentes de IA.

## Modulos creados

- `sofia_bots/settings.py`: configuracion, credenciales por variables de entorno y carpetas.
- `sofia_bots/browser.py`: sesion Playwright con reinicio automatico y reintentos.
- `sofia_bots/sofia.py`: login, seleccion de rol, apertura de rutas de menu y validacion basica de sesion.
- `sofia_bots/downloads.py`: descargas con `expect_download`, nombres unicos y opcion de sobrescritura.
- `sofia_bots/control.py`: bitacora Excel para evitar duplicados y registrar errores.
- `sofia_bots/credential_store.py`: guarda y reutiliza credenciales en `.env`.
- `sofia_bots/inasistencias_cleaner.py`: limpieza FSM del consolidado y salida lista para Power BI.
- `sofia_bots/config.py`: lectura, validacion y escritura atomica de `config.json`.
- `sofia_bots/scheduler_manager.py`: tarea diaria de Windows, estado y ejecucion automatizada.
- `sofia_bots/dashboard_pipeline.py`: despliegue del PBIP, ETL, portales e historico diario.
- `sofia_bots/daily_job.py`: rutina diaria con reintentos 5/15/30 y log rotativo.
- `sofia_bots/multi.py`: utilidad simple para repartir tareas entre varios bots/hilos.
- `bots/descargar_inasistencias.py`: primer bot modular para descargar el consolidado de inasistencias.
- `dashboard/`: PBIP, modelo TMDL, reporte PBIR, ETL y portales HTML consolidados.

## Paquete portatil para otros equipos

El producto listo para instalar se arma en
`dist\entrega\SOFIABOT_Inasistencias` (carpeta ignorada por Git). No necesita
Python instalado, ni el codigo fuente, ni acceso a este repositorio.

| Archivo o carpeta | Para que sirve |
| --- | --- |
| `SOFIABOT_Inasistencias_Completo.exe` | Bot con interfaz y modo `--diario`. |
| `Abrir SOFIABOT.bat` | Inicia el bot y define el Python del tablero. |
| `ejecutar_inasistencias_diaria.bat` | Lanzador que usa el Programador de tareas. |
| `runtime\` | Python 3.14 embebido con pandas, openpyxl y xlrd. |
| `dashboard\` | PBIP, modelo, reporte, scripts y portales. |
| `config.example.json` | Plantilla de configuracion. |
| `Manual_de_Usuario.docx` | Manual para personal no tecnico. |
| `LEEME.txt` | Resumen de uso y ubicacion de archivos. |

Instalacion en el equipo destino:

1. Copie la carpeta completa (no solo el `.exe`) a `C:\` y renómbrela a
   `SOFIABOT`; el ejecutable debe quedar directamente en `C:\SOFIABOT`.
2. Abra `Abrir SOFIABOT.bat` y escriba el usuario y la contrasena de Sofia Plus.
3. Deje que termine. El bot crea `<Escritorio>\Inasistencias`, despliega el
   tablero y registra la tarea `SOFIABOT_Inasistencias_Diaria`.
4. Para actualizar Power BI, abra el PBIP y use Inicio > Actualizar.

El ZIP de entrega se genera con:

```powershell
[IO.Compression.ZipFile]::CreateFromDirectory(
  (Resolve-Path "dist\entrega\SOFIABOT_Inasistencias").Path,
  (Join-Path (Resolve-Path "dist\entrega").Path "SOFIABOT_Inasistencias.zip"),
  [IO.Compression.CompressionLevel]::Optimal,
  $true
)
```

## Credenciales

El bot no deja usuario ni clave escritos dentro del codigo. La forma recomendada
es dejar que el propio bot las guarde en `.env` la primera vez.

### Primera ejecucion (recomendada)

1. Ejecuta el bot interactivo:

   ```powershell
   ejecutar_inasistencias.bat
   ```

2. Ingresa tu documento y contrasena en el cuadro que aparece.
3. El bot escribe `SOFIA_USUARIO` y `SOFIA_PASSWORD` en `.env` y no vuelve a
   pedirlas en las siguientes ejecuciones.
4. En esa misma ejecucion se crea `<Escritorio>\Inasistencias`, se copia el
   tablero Power BI y se registra la tarea diaria (ver *Tablero de inasistencias*).

Vuelve a ejecutarlo con el cuadro solo si SENA Sofia Plus te obliga a cambiar la
contrasena. El bot detecta el rechazo del ingreso y te la pide de nuevo; la clave
nueva reemplaza la anterior en `.env`.

Para forzar el cambio de credenciales manualmente:

```powershell
python -m bots.descargar_inasistencias --pedir-credenciales --forzar-credenciales
```

El archivo `.env` esta en `.gitignore`; la contrasena nunca se imprime en
consola ni se escribe en los logs.

### Opcion manual: archivo .env

Si prefieres escribirlas tu, copia `.env.example` como `.env` en la raiz del
proyecto:

```text
C:\Users\capatino\Documents\Software con códex\.env
```

Contenido minimo:

```text
SOFIA_USUARIO=tu_documento
SOFIA_PASSWORD=tu_clave
```

La carpeta de salida es, por defecto:

```text
<Escritorio>\Inasistencias
```

El bot la crea una sola vez si no existe. Para usar otra ruta:

```text
INASISTENCIAS_SALIDA=C:\Users\capatino\Desktop\Inasistencias
```

El modulo `sofia_bots/settings.py` lee este archivo automaticamente cuando ejecutas el bot desde la carpeta del proyecto.

### Opcion alternativa: variables de Windows

En PowerShell puedes definirlas solo para la terminal actual:

```powershell
$env:SOFIA_USUARIO="tu_documento"
$env:SOFIA_PASSWORD="tu_clave"
```

O dejarlas persistentes para tu usuario de Windows:

```powershell
setx SOFIA_USUARIO "tu_documento"
setx SOFIA_PASSWORD "tu_clave"
```

Despues de usar `setx`, cierra y vuelve a abrir VS Code o la terminal para que las variables aparezcan.

## Ejecutar descarga de inasistencias

### Desde el icono o el boton de Power BI

Para uso manual desde un icono de escritorio, desde el boton de Power BI o
desde el lanzador:

```powershell
ejecutar_inasistencias.bat
```

Ese lanzador abre el cuadro de credenciales **solo si no hay datos guardados en
`.env`** o si Sofia Plus rechaza el ingreso. En ejecuciones posteriores reutiliza
las credenciales y no muestra ningun cuadro.

Comando equivalente:

```powershell
python -m bots.sofiabot_inasistencias_app
```

Para generar un ejecutable de escritorio:

```powershell
crear_ejecutable_sofiabot.bat
```

El ejecutable completo queda en `dist\SOFIABOT_Inasistencias_Completo.exe`.

### Crear ejecutable e icono de escritorio

Procedimiento completo:

1. Abre PowerShell en la raiz del proyecto:

```powershell
cd "C:\Users\capatino\Documents\Software con códex"
```

2. Activa el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

3. Instala o actualiza dependencias:

```powershell
python -m pip install -r requirements.txt
```

4. Genera el ejecutable completo:

```powershell
.\crear_ejecutable_sofiabot.bat
```

Este proceso instala/valida dependencias, instala Chromium de Playwright y empaca el bot con el navegador incluido.

5. El ejecutable completo queda en:

```text
C:\Users\capatino\Documents\Software con códex\dist\SOFIABOT_Inasistencias_Completo.exe
```

6. Para crear manualmente el acceso directo en el escritorio:

```powershell
$WshShell = New-Object -ComObject WScript.Shell
$ShortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'SOFIABOT Inasistencias.lnk'
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = 'C:\Users\capatino\Documents\Software con códex\dist\SOFIABOT_Inasistencias_Completo.exe'
$Shortcut.WorkingDirectory = 'C:\Users\capatino\Documents\Software con códex'
$Shortcut.IconLocation = 'C:\Users\capatino\Documents\Software con códex\assets\SOFIABOT.ico'
$Shortcut.Description = 'Descarga el reporte de inasistencias desde Sofia Plus'
$Shortcut.Save()
```

Nota: el ejecutable reutiliza las credenciales guardadas en `.env` y solo abre el cuadro la primera vez o cuando Sofia Plus rechaza el ingreso. En otros equipos debe existir Microsoft Excel y Playwright/Chromium debe poder ejecutarse correctamente.

La version completa incluye Chromium dentro del `.exe`, por eso pesa mas y puede tardar unos segundos en abrir la primera vez.

### El ejecutable no muestra ventana

El bot **no es headless por defecto**: abre una ventana de Chromium y navega a
Sofia Plus. Si ves el proceso en el Administrador de tareas pero no aparece
ninguna ventana:

1. Revisa el log:

   ```text
   logs\sofiabot_app.log
   ```

   Si ejecutas el `.exe` desde `dist`, el bot usa el `.env` y la carpeta `logs`
   de la raiz del proyecto para no duplicar configuracion. Si copias el `.exe` a
   otra carpeta, usa la carpeta del ejecutable.

2. Cierra todas las instancias anteriores del bot y vuelve a abrirlo. Un
   ejecutable que ya esta corriendo puede quedar en el ciclo de reintentos.
3. La primera apertura puede tardar por la extraccion del `.exe` (372 MB) y el
   analisis de antivirus. Espera al menos 1-2 minutos.
4. Si el log dice que Chromium no inicio, reinstala el navegador:

   ```powershell
   python -m playwright install chromium
   ```

5. Para forzar un fallo rapido en diagnostico:

   ```powershell
   dist\SOFIABOT_Inasistencias_Completo.exe --reintentos-servidor 1 --espera-servidor 5
   ```

El log tambien registra la ruta del ejecutable, los argumentos y la excepcion
completa si algo falla.

### Con credenciales de .env

Para ejecucion automatica sin intervencion del usuario:

```powershell
python -m bots.descargar_inasistencias
```

Opciones utiles:

```powershell
python -m bots.descargar_inasistencias --fecha-inicio 15/01/2026 --fecha-fin 16/06/2026 --salida "$HOME\Desktop\Reportes inasistencias" --intentos 3
```

Si Sofia Plus no esta disponible al iniciar, el bot reintenta por defecto 60 veces, esperando 60 segundos entre intentos. Para cambiarlo:

```powershell
python -m bots.descargar_inasistencias --reintentos-servidor 120 --espera-servidor 60
```

Para reintentar sin limite:

```powershell
python -m bots.descargar_inasistencias --reintentos-servidor 0
```

Este bot crea una sola vez la carpeta y actualiza siempre el archivo:

```text
C:\Users\capatino\Desktop\Inasistencias\Inasistencias.xls
```

Si el Escritorio esta redirigido a OneDrive, el bot detecta la ruta real desde
el registro de Windows. Tambien puedes fijar otra carpeta con `--salida` o con
`INASISTENCIAS_SALIDA` en `.env`.

Si el archivo ya existe, lo reemplaza de forma atomica. Esto permite programarlo
diariamente desde Power Automate o desde el Programador de tareas de Windows.

Despues de descargar, el bot abre el archivo con Microsoft Excel y renombra la primera hoja a `Inasistencias`. Esto es necesario para que los filtros o conexiones que esperan ese nombre de hoja funcionen correctamente.

## Limpieza automatica del reporte

Inmediatamente despues de la descarga, el bot ejecuta el limpiador FSM del proyecto
`Proyecto Limpiador Inasistencias` sobre el mismo archivo. El resultado reemplaza
`Inasistencias.xls` de forma atomica y queda con el esquema que consume Power BI:

```text
Instructor, Ficha, Programa, Apellidos, Nombres,
Identificacion Aprendiz, Fecha Inicio, Fecha Fin, Cant.horas, Justificacion
```

Notas operativas:

- Si el archivo ya tiene ese esquema, el limpiador no lo vuelve a procesar.
- Si la limpieza falla, el archivo original no se reemplaza y el bot registra el
  error en `control_inasistencias.xlsx`; no reporta exito.
- El reporte de Sofia Plus llega como XLSX aunque el archivo se llame `.xls`; el
  limpiador detecta el formato por contenido.
- Para descargar sin limpiar (solo diagnostico), agrega `--omitir-limpieza`.
- Para ejecutar el limpiador de forma independiente:

```powershell
python -m sofia_bots.inasistencias_cleaner "C:\Ruta\Inasistencias.xls"
```

## Tablero de inasistencias (Power BI)

El proyecto del tablero `Inasistencias Sofía Plus` se consolido en `dashboard/`.
Incluye el ETL del modelo estrella, el modelo TMDL, el reporte PBIR de seis
páginas, el portal HTML agregado y el portal local con la consulta nominal. No
incluye la API, Azure Static Web Apps, SharePoint ni GitHub Pages.

### Primera ejecución y despliegue

La primera vez que ejecutas el botón interactivo (o el `.exe`):

1. Se crea `<Escritorio>\Inasistencias` si no existe.
2. Se copia el PBIP, el modelo y el reporte a
   `<Escritorio>\Inasistencias\Dashboard`.
3. Se ajustan las rutas `RutaDatos` y `RutaDatosRestringidos` del TMDL a esa
   carpeta.
4. Se registra la tarea diaria de Windows con la hora de `config.json`.
5. Se piden las credenciales solo si faltan en `.env`.
6. Al terminar la descarga se ejecuta el ETL y se generan los portales.

Si Sofía Plus pide cambiar la contraseña, vuelve a ejecutar el botón o el
lanzador y escribe la clave nueva. La tarea diaria no abre cuadros de diálogo: si
las credenciales faltan o son rechazadas, falla rápido y lo registra.

### Estructura de la carpeta

```text
<Escritorio>\Inasistencias\
  Inasistencias.xls                  Reporte limpio que consume el tablero
  control_inasistencias.xlsx         Bitácora del bot
  Abrir Dashboard Power BI.bat       Abre el PBIP
  historico\
    Inasistencias_AAAAMMDD.xls       Copia diaria (últimos 30 por defecto)
  Dashboard\
    Reporte_Inasistencias_ASTIN.pbip
    CaracterizacionAprendicesASTIN.SemanticModel\
    CaracterizacionAprendicesASTIN.Report\
    data\processed\                  CSV del modelo estrella
    data\restricted\                 Dimensión nominal (PII, solo local)
    outputs\                         Portales HTML
    estado_actualizacion.json        Último corte y resultados
    LEEME.txt
```

### Actualización diaria automática

El módulo `sofia_bots/scheduler_manager.py` usa el Programador de tareas de
Windows (`schtasks` y, si falla, `Register-ScheduledTask`). La rutina completa
está en `sofia_bots/daily_job.py`:

- Ejecuta el bot en modo `headless` (configurable).
- Guarda una copia diaria en `historico\`.
- Ejecuta el ETL y los portales del tablero.
- Reintenta a los 5, 15 y 30 minutos ante fallos de red, navegador o servidor.
- No reintenta credenciales inválidas, cuentas bloqueadas ni cancelaciones.
- Escribe `logs\ejecucion_diaria.log` (rotativo, 2 MB x 5).

La configuración vive en `config.json`, que se crea en la primera ejecución con
estos valores (la plantilla de referencia es `config.example.json`):

```json
{
  "modo_diario_activo": true,
  "hora_ejecucion": "13:00",
  "ruta_destino": "",
  "reintentos_minutos": [5, 15, 30],
  "headless": true,
  "nombre_tarea": "SOFIABOT_Inasistencias_Diaria",
  "dashboard_habilitado": true,
  "generar_portal_local": true,
  "conservar_historico_dias": 30,
  "zona_horaria": "SA Pacific Standard Time"
}
```

`ruta_destino` vacío significa detección automática del Escritorio (respetando
OneDrive). `INASISTENCIAS_SALIDA` tiene prioridad sobre ese valor.

Comandos de consola:

```powershell
# Ver estado de la tarea y la última actualización
python test_scheduler.py

# Cambiar la hora y reprogramar
python test_scheduler.py --programar 06:30

# Desactivar la tarea diaria
python test_scheduler.py --cancelar

# Probar la rutina completa sin esperar reintentos
python test_scheduler.py --simular --sin-reintentos

# Reprocesar el tablero sin descargar de Sofía Plus
python test_scheduler.py --solo-dashboard
```

La tarea ejecuta `ejecutar_inasistencias_diaria.bat`. El lanzador
`ejecutar_inasistencias_programada.bat` se conserva para ejecutar solo el bot.
El `.exe` de PyInstaller no puede ejecutar los scripts del tablero por sí solo:
para actualizar el dashboard necesita `.venv\Scripts\python.exe` en la raíz del
proyecto o la variable `SOFIABOT_PYTHON` apuntando a un Python con `pandas`,
`openpyxl` y `xlrd`.

### Refresco de Power BI

Power BI Desktop no se refresca solo porque cambien los CSV. Después de cada
ejecución diaria:

1. Abre `Reporte_Inasistencias_ASTIN.pbip` (o `Abrir Dashboard Power BI.bat`).
2. Usa **Inicio > Actualizar**.
3. Guarda si quieres conservar la vista.

La automatización deja el aviso en `estado_actualizacion.json` y en el log. No
se automatizan clics de Power BI Desktop.

### Uso manual del tablero

```powershell
# Copiar el PBIP al Escritorio sin ejecutar el bot
python -m sofia_bots.dashboard_pipeline --desplegar

# Regenerar CSV y portales desde el archivo ya descargado
python -m sofia_bots.dashboard_pipeline --actualizar

# Regenerar el ETL en la carpeta del repositorio (desarrollo)
python dashboard\scripts\01_etl_modelo_estrella.py
```

### Privacidad

`Dashboard\data\restricted` y los portales `outputs\portal_local*` contienen
nombres de aprendices. Están excluidos de Git y no deben compartirse ni
publicarse. El portal agregado no incluye datos personales. Los datos del
tablero se regeneran localmente en cada ejecución; no se versionan.



## Integracion con Power BI y Power Automate

Hay dos caminos de Power BI:

- **Tablero consolidado (recomendado):** el PBIP de `dashboard/` se despliega en
  `<Escritorio>\Inasistencias\Dashboard`. La rutina diaria actualiza los CSV y
  los portales; el modelo se refresca manualmente con **Inicio > Actualizar**.
- **Reporte simple v2:** un `.pbix` que lee `Inasistencias.xls` con la consulta
  M de `power_bi\consulta_inasistencias.pq`. Sirve si no necesitas las seis
  páginas del tablero consolidado.

El proyecto tambien incluye dos plantillas de flujo de Power Automate y los
lanzadores que ejecutan los flujos de escritorio:

```text
power_automate\flujo_1_boton_powerbi.json
power_automate\flujo_2_programado_1300.json
power_bi\consulta_inasistencias.pq
ejecutar_inasistencias.bat
ejecutar_inasistencias_programada.bat
ejecutar_inasistencias_diaria.bat
```

Resumen del flujo con Power Automate:

1. El usuario pulsa el boton del reporte en Power BI.
2. Power Automate ejecuta el flujo de escritorio que corre
   `ejecutar_inasistencias.bat`.
3. La primera vez el bot pide credenciales y las guarda en `.env`.
4. El bot descarga, limpia y reemplaza
   `<Escritorio>\Inasistencias\Inasistencias.xls`.
5. Si el reporte es el `.pbix` simple, usa **Inicio > Actualizar** para leer el
   archivo nuevo. Si es el tablero consolidado, ejecuta
   `ejecutar_inasistencias_diaria.bat` o espera la tarea diaria y luego refresca
   el PBIP.
6. Todos los dias a la 1:00 p.m. (hora Colombia) el segundo flujo puede ejecutar
   `ejecutar_inasistencias_diaria.bat` sin intervencion del usuario.

Texto sugerido junto al boton del reporte:

> **Actualizar inasistencias**
> Presiona este boton solo la primera vez. Despues la actualizacion es
> automatica todos los dias a la 1:00 p.m. Vuelve a presionarlo unicamente si
> Sofia Plus te pide cambiar la contrasena.

### Requisitos previos en Power Automate

1. El proyecto debe estar en la maquina donde se ejecuta Power Automate Desktop.
2. Debe existir el entorno virtual `.venv` o Python disponible en el `PATH`.
3. La primera vez, ejecuta manualmente `ejecutar_inasistencias.bat` e ingresa
   usuario y contrasena. Eso crea/actualiza `.env` y la carpeta
   `<Escritorio>\Inasistencias`.
4. Verifica que existan las conexiones **Power BI** (`shared_powerbi`) y
   **Desktop flows** (`shared_uiflow`).

### Crear los flujos de escritorio

En Power Automate Desktop crea dos flujos de escritorio (una sola vez). Ambos
usan **Ejecutar aplicacion** con **Esperar a que termine: Si**:

| Flujo de escritorio | Aplicacion | Directorio de trabajo |
| --- | --- | --- |
| `SOFIABOT - Inasistencias interactivo` | `ejecutar_inasistencias.bat` | raiz del proyecto |
| `SOFIABOT - Inasistencias programado` | `ejecutar_inasistencias_diaria.bat` | raiz del proyecto |

Opcional: si el codigo de salida es distinto de 0, registrar un error en el
flujo.

> El lanzador diario escribe su log en `logs\ejecucion_diaria.log` y no abre el
> cuadro de credenciales: si `.env` no existe o esta incompleto, termina con
> error. Por eso la primera ejecucion se hace con el boton o con el `.bat`
> interactivo. `ejecutar_inasistencias_programada.bat` sigue disponible si solo
> quieres descargar el reporte, sin actualizar el tablero.

### Flujo 1: boton de Power BI

1. En Power Automate, **Crear > Flujo de nube automatizado**.
2. Desencadenador **Cuando se pulsa un boton de Power BI**
   (*On Power BI button clicked*).
3. Accion **Ejecutar un flujo creado con Power Automate for desktop** y
   selecciona `SOFIABOT - Inasistencias interactivo`.
4. Modo de ejecucion: **Con sesion iniciada (attended)**.
5. Guarda como `SOFIABOT - Descargar inasistencias (boton Power BI)`.
6. Publica el reporte en el servicio de Power BI.

Si prefieres pegar la definicion, abre el flujo, usa **Peek code** y reemplaza
el objeto `definition` por el de `flujo_1_boton_powerbi.json`. Ajusta
`DesktopFlowId` al ID real del flujo de escritorio.

### Flujo 2: actualizacion diaria fija a las 13:00 (alternativa)

La via recomendada es la tarea de Windows de *Actualización diaria automática*,
porque permite cambiar la hora desde `config.json`. Esta plantilla de Power
Automate conserva la hora fija de las 13:00.

1. **Crear > Flujo de nube programado**.
2. Frecuencia **Dia**, intervalo **1**, zona horaria
   **SA Pacific Standard Time** (Colombia), hora **13:00**.
3. Accion **Ejecutar un flujo creado con Power Automate for desktop** y
   selecciona `SOFIABOT - Inasistencias programado`.
4. Modo **Sin atender (unattended)** si la maquina esta configurada como maquina
   de Power Automate; si no, usa **attended** y deja la sesion de Windows abierta.
5. Guarda como `SOFIABOT - Inasistencias diario 13:00`.

> Power Automate no ejecuta archivos locales directamente: siempre lo hace a
> traves de un flujo de escritorio en una maquina registrada. Si no tienes
> maquina unattended, usa el Programador de tareas de Windows con
> `ejecutar_inasistencias_diaria.bat` o con `python test_scheduler.py
> --programar HH:MM`.

### Ajustar el .pbix simple (opcional)

> Esta seccion aplica al `Reporte personalizado inasistencias Sofía v2.pbix`,
> que lee el `.xls` con una consulta M. El tablero consolidado usa el PBIP de
> `dashboard/` y no necesita este ajuste.

La consulta actual del reporte debe apuntar a la nueva ruta y **no** debe hacer
`Table.Skip(1)`, porque el archivo limpio ya trae una sola fila de encabezados.
Si se mantiene ese paso, se pierde la primera fila de datos y los encabezados
quedan corridos. La consulta lista para pegar esta en
`power_bi\consulta_inasistencias.pq`.

Pasos:

1. Abre `Reporte personalizado inasistencias Sofía v2.pbix`.
2. **Inicio > Transformar datos** y selecciona la consulta de inasistencias (o
   crea una con **Nueva origen > Consulta en blanco**).
3. **Inicio > Editor avanzado** y pega el contenido de
   `consulta_inasistencias.pq`.
4. Ajusta la variable `Ruta` si tu Escritorio esta en otra ubicacion.
5. **Cerrar y aplicar** y actualiza el reporte.
6. Guarda el `.pbix` y publicalo en el area de trabajo.

Si el reporte ya tenia una consulta al archivo anterior, reemplaza su codigo M
por este y actualiza las referencias visuales si cambian los nombres de columnas.

Para agregar el boton de actualizacion:

1. En la vista **Informe**, inserta un **boton** o el visual **Power Automate**.
2. En las propiedades del boton, elige **Accion > Power Automate**.
3. Selecciona el flujo `SOFIABOT - Descargar inasistencias (boton Power BI)`.
4. Agrega el texto sugerido junto al boton.

> Power BI no puede leer el Escritorio de otra maquina. El reporte debe abrirse
> en el mismo equipo donde corre el bot, o el archivo debe sincronizarse a una
> carpeta compartida. Para el escenario actual (un solo equipo con Power BI
> Desktop), la ruta del Escritorio es la correcta.

### Solucion de problemas en Power BI y Power Automate

- **No aparece el boton en Power BI:** el visual Power Automate necesita que el
  flujo exista y que el reporte se haya publicado con la conexion correcta.
- **La tarea diaria falla:** revisa `logs\ejecucion_diaria.log`; si usas el
  lanzador antiguo (solo bot), revisa `logs\inasistencias_programada_*.log`.
- **Sofia Plus pide cambiar la contrasena:** ejecuta el boton interactivo,
  ingresa la clave nueva y se guardara en `.env`.
- **La maquina estaba apagada a la 1:00 p.m.:** Power Automate no ejecuta el
  flujo hasta que la maquina este disponible si es unattended. Programa el
  equipo para que no se suspenda.

### Plantillas de Power Automate

Los archivos de `power_automate` son plantillas de definicion, no paquetes
`.zip` importables: cada organizacion tiene sus propias conexiones, maquina y
flujo de escritorio, y un paquete con IDs ajenos suele fallar al importar.
`power_automate\LEEME.md` solo describe el contenido de la carpeta y remite a
esta seccion.

## Optimizacion de la navegacion (ajustes manuales)

Estos ajustes reducen el tiempo de navegacion, sobre todo la pausa que aparece
despues de ingresar las credenciales. Son cambios manuales: no se aplican solos.

### Causa principal de la demora

En `sofia_bots/sofia.py`, dentro de `select_role`, se espera `networkidle`:

```python
page.wait_for_load_state("networkidle", timeout=10_000)
```

Sofia Plus suele mantener trafico de red abierto, por lo que esa espera casi
siempre agota los 10 segundos y luego continua. El `TimeoutError` se ignora, asi
que la pausa no se nota en el log.

### 1. No esperar todos los recursos al abrir Sofia Plus

En `sofia_bots/sofia.py`, funcion `find_login_frame`:

```python
page.goto(SOFIA_URL, timeout=timeout_ms, wait_until="domcontentloaded")
```

### 2. Esperar el menu real en lugar de `networkidle`

En `sofia_bots/sofia.py`, funcion `select_role`, reemplaza el bloque de
`wait_for_load_state` por:

```python
    try:
        role_selector.select_option(label=settings.role_label)
    except Exception:
        role_selector.select_option(settings.role_value)

    # Esperar la condicion real: el menu ya disponible.
    page.get_by_role(
        "link", name=accent_tolerant_pattern("Gestion de Tiempos")
    ).wait_for(timeout=30_000)
```

Si quitas `networkidle`, elimina tambien `TimeoutError` del import de
`sofia_bots/sofia.py`, porque deja de usarse:

```python
from playwright.sync_api import Frame, Page
```

### 3. Arranque mas rapido de Chromium

En `sofia_bots/browser.py`, metodo `BrowserSession.start`:

```python
self.browser = self.playwright.chromium.launch(
    headless=self.settings.headless,
    slow_mo=self.settings.slow_mo,
    args=[
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-default-apps",
        "--no-default-browser-check",
        "--no-first-run",
    ],
)
```

### 4. Opcional: esperar el campo del formulario

En `sofia_bots/sofia.py`, funcion `content_frame`, se puede esperar el campo real
en vez del `body` del iframe:

```python
def content_frame(page):
    frame = page.frame_locator('iframe[name="contenido"]')
    frame.locator("#fechaInicioEvento").wait_for(timeout=30_000)
    return frame
```

### 5. Opcional: reducir el sondeo del login

En `sofia_bots/sofia.py`, funcion `find_login_frame`:

```python
poll_ms = 250
```

### Como medir el cambio

Agrega tiempos temporales en `bootstrap_sofia` y compara varias ejecuciones
antes y despues, a la misma hora:

```python
import time

t0 = time.perf_counter()
login(page, settings)
print(f"[tiempo] login: {time.perf_counter() - t0:.2f}s")

t1 = time.perf_counter()
select_role(page, settings)
print(f"[tiempo] rol: {time.perf_counter() - t1:.2f}s")

t2 = time.perf_counter()
open_menu_path(page, *module_path)
print(f"[tiempo] menu: {time.perf_counter() - t2:.2f}s")
```

### Recomendaciones

- No reemplazar esperas por `time.sleep()`: se rompe cuando Sofia responde distinto.
- No bajar a la ligera los timeouts de 30 s o 120 s; en horas pico el portal tarda.
- `headless` puede ser mas rapido, pero Sofia puede requerir navegador visible.
- No bloquear imagenes, CSS o JavaScript: puede romper el portal.
- Reutilizar cookies o sesion ahorraria el login, pero cambia el modelo de
  seguridad y debe evaluarse aparte.
- Si se modifica el codigo, recompilar el ejecutable con
  `crear_ejecutable_sofiabot.bat`. El lanzador programado usa `.venv` y toma los
  cambios sin recompilar.

## Dashboard de pruebas

El proyecto incluye un generador de dashboard que ejecuta las pruebas y deja un
reporte visual autocontenido:

```powershell
python tools/generar_dashboard_pruebas.py
```

Salidas:

```text
reportes\dashboard_pruebas.html
reportes\resultados_pruebas.json
```

El dashboard muestra:

- Resumen de pruebas aprobadas, fallidas, errores y omitidas.
- Detalle por suite con descripcion, estado y duracion de cada prueba.
- Rama, commit, version de Python y fecha de la corrida.
- Chequeos de compilacion e importacion del limpiador.

Incluye las pruebas de integracion del bot y el limpiador (credenciales,
carpeta de salida, errores fatales y limpieza del archivo) y las 7 pruebas FSM
originales. El HTML no usa CDN ni servidor: se abre directamente en el navegador.
El JSON se puede consumir desde Power BI si se quiere otro tablero.

## Programador de tareas de Windows

La tarea diaria recomendada (bot + tablero) se describe en *Actualización diaria
automática*, dentro de la sección del tablero. Las variantes siguientes sirven
para ejecutar solo el bot o para flujos manuales.

### Ejecutar y suspender el equipo al finalizar

Usa este lanzador:

- Programa: `C:\Users\capatino\Documents\Software con códex\ejecutar_inasistencias_y_suspender.bat`
- Argumentos: dejar vacio
- Iniciar en: `C:\Users\capatino\Documents\Software con códex`

En la tarea programada activa:

- `Ejecutar solo si el usuario inicio sesion`, recomendado mientras Sofia Plus requiera navegador visible.
- `Reactivar el equipo para ejecutar esta tarea`, en la pestaña Condiciones.
- `Iniciar la tarea solo si el equipo esta conectado a corriente alterna`, si aplica.

Para que Windows permita despertar desde suspension, revisa tambien:

```powershell
powercfg /waketimers
powercfg /devicequery wake_armed
```

### Forma manual, llamando Python directamente

- Programa: `C:\Users\capatino\Documents\Software con códex\.venv\Scripts\python.exe`
- Argumentos: `-m bots.descargar_inasistencias --headless --reintentos-servidor 120 --espera-servidor 60`
- Iniciar en: `C:\Users\capatino\Documents\Software con códex`

Antes de crear la tarea, deja listo el archivo `.env` en la raiz del proyecto o define las variables persistentes con `setx`.

## Programas en Python para oficina

Tambien queda disponible un modulo con utilidades generales para oficina:

- Unir varios archivos Excel o CSV.
- Limpiar filas vacias y duplicadas.
- Separar cada hoja de un Excel en archivos independientes.
- Organizar archivos por tipo.
- Renombrar archivos con prefijo y numeracion.

Ver comandos disponibles:

```powershell
python -m programas_oficina.oficina --help
```

### Unir varios Excel

```powershell
python -m programas_oficina.oficina unir-excel "C:\Ruta\Reportes" --patron "*.xlsx" --salida "C:\Ruta\Reporte_unido.xlsx"
```

Para unir CSV:

```powershell
python -m programas_oficina.oficina unir-excel "C:\Ruta\Reportes" --patron "*.csv" --salida "C:\Ruta\Reporte_unido.xlsx"
```

### Limpiar un Excel o CSV

```powershell
python -m programas_oficina.oficina limpiar-excel "C:\Ruta\archivo.xlsx" --salida "C:\Ruta\archivo_limpio.xlsx"
```

### Separar hojas de un Excel

```powershell
python -m programas_oficina.oficina separar-hojas "C:\Ruta\archivo.xlsx" --salida "C:\Ruta\Hojas"
```

### Organizar archivos por tipo

Por seguridad, el comando copia los archivos. Para moverlos, agrega `--mover`.

```powershell
python -m programas_oficina.oficina organizar-archivos "C:\Ruta\Descargas"
```

### Renombrar archivos

```powershell
python -m programas_oficina.oficina renombrar-archivos "C:\Ruta\Facturas" --prefijo factura --patron "*.pdf"
```

### Renumerar PDF del primer trimestre

Primero revisa la vista previa:

```powershell
python -m programas_oficina.oficina renumerar-pdf
```

Para renombrar realmente los archivos:

```powershell
python -m programas_oficina.oficina renumerar-pdf --aplicar
```

Tambien puedes ejecutar:

```powershell
renumerar_pdfs_primer_trimestre.bat
```
