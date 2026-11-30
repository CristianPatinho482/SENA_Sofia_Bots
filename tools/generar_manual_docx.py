"""Genera el Manual de Usuario en Word para el paquete portable.

Uso:
    .\\.venv\\Scripts\\python.exe tools\\generar_manual_docx.py

Salida:
    docs\\Manual_de_Usuario.docx

Requiere python-docx (solo para generar el documento, no para ejecutar el bot):
    .\\.venv\\Scripts\\python.exe -m pip install python-docx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "assets" / "SOFIABOT.png"
SALIDA = ROOT / "docs" / "Manual_de_Usuario.docx"

AZUL = RGBColor(0x1F, 0x38, 0x64)
AZUL_MEDIO = RGBColor(0x2E, 0x74, 0xB5)
GRIS = RGBColor(0x59, 0x59, 0x59)
GRIS_CLARO = RGBColor(0x7F, 0x7F, 0x7F)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)

FONDO_AZUL = "EAF1FB"
FONDO_GRIS = "F2F2F2"
FONDO_AMBAR = "FFF4E0"
FONDO_VERDE = "E6F6EC"
BORDE_AZUL = "2E74B5"


# ---------------------------------------------------------------------------
# Utilidades de formato
# ---------------------------------------------------------------------------


def _sombra_celda(celda, color: str) -> None:
    tc_pr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def _borde_inferior(parrafo, color: str = BORDE_AZUL, tamano: int = 8) -> None:
    p_pr = parrafo._p.get_or_add_pPr()
    bordes = OxmlElement("w:pBdr")
    borde = OxmlElement("w:bottom")
    borde.set(qn("w:val"), "single")
    borde.set(qn("w:sz"), str(tamano))
    borde.set(qn("w:space"), "4")
    borde.set(qn("w:color"), color)
    bordes.append(borde)
    p_pr.append(bordes)


def _campo(parrafo, instruccion: str, tamano: float = 8.5, color=GRIS_CLARO) -> None:
    run = parrafo.add_run()
    run.font.size = Pt(tamano)
    run.font.color.rgb = color
    inicio = OxmlElement("w:fldChar")
    inicio.set(qn("w:fldCharType"), "begin")
    texto = OxmlElement("w:instrText")
    texto.set(qn("xml:space"), "preserve")
    texto.text = instruccion
    fin = OxmlElement("w:fldChar")
    fin.set(qn("w:fldCharType"), "end")
    run._r.append(inicio)
    run._r.append(texto)
    run._r.append(fin)


def _tabla(documento, encabezados, filas, anchos=None, estilo="Table Grid"):
    tabla = documento.add_table(rows=1, cols=len(encabezados))
    tabla.style = estilo
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabla.autofit = False

    for indice, texto in enumerate(encabezados):
        celda = tabla.rows[0].cells[indice]
        celda.text = ""
        parrafo = celda.paragraphs[0]
        run = parrafo.add_run(texto)
        run.bold = True
        run.font.color.rgb = BLANCO
        run.font.size = Pt(10)
        _sombra_celda(celda, "1F3864")

    for fila in filas:
        celdas = tabla.add_row().cells
        for indice, texto in enumerate(fila):
            celdas[indice].text = ""
            parrafo = celdas[indice].paragraphs[0]
            run = parrafo.add_run(str(texto))
            run.font.size = Pt(10)

    if anchos:
        for fila in tabla.rows:
            for indice, ancho in enumerate(anchos):
                fila.cells[indice].width = Cm(ancho)

    return tabla


def _caja(documento, titulo: str, lineas: list[str], color: str = FONDO_AZUL) -> None:
    tabla = documento.add_table(rows=1, cols=1)
    tabla.style = "Table Grid"
    celda = tabla.rows[0].cells[0]
    celda.width = Cm(16.6)
    _sombra_celda(celda, color)
    celda.text = ""
    parrafo = celda.paragraphs[0]
    run = parrafo.add_run(titulo)
    run.bold = True
    run.font.color.rgb = AZUL
    for linea in lineas:
        parrafo = celda.add_paragraph()
        parrafo.paragraph_format.space_after = Pt(2)
        parrafo.add_run(linea).font.size = Pt(10.5)
    documento.add_paragraph().paragraph_format.space_after = Pt(2)


def _parrafo(documento, texto: str, *, negrita: bool = False, tamano: float = 11):
    parrafo = documento.add_paragraph()
    run = parrafo.add_run(texto)
    run.bold = negrita
    run.font.size = Pt(tamano)
    return parrafo


def _vineta(documento, texto: str) -> None:
    parrafo = documento.add_paragraph(style="List Bullet")
    parrafo.paragraph_format.space_after = Pt(3)
    parrafo.add_run(texto).font.size = Pt(11)


def _numero(documento, numero: int, titulo: str, texto: str = "") -> None:
    parrafo = documento.add_paragraph()
    parrafo.paragraph_format.space_before = Pt(6)
    parrafo.paragraph_format.space_after = Pt(2)
    run = parrafo.add_run(f"{numero}. {titulo}")
    run.bold = True
    run.font.color.rgb = AZUL_MEDIO
    if texto:
        parrafo = documento.add_paragraph(texto)
        parrafo.paragraph_format.left_indent = Cm(0.6)


def _check(documento, texto: str) -> None:
    parrafo = documento.add_paragraph()
    parrafo.paragraph_format.left_indent = Cm(0.4)
    parrafo.paragraph_format.space_after = Pt(3)
    parrafo.add_run("□  ").font.name = "Segoe UI Symbol"
    parrafo.add_run(texto).font.size = Pt(11)


def _salto(documento) -> None:
    documento.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def _titulo(documento, texto: str, nivel: int = 1):
    parrafo = documento.add_heading(texto, level=nivel)
    parrafo.paragraph_format.keep_with_next = True
    return parrafo


# ---------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------


def _configurar_estilos(documento: Document) -> None:
    estilos = documento.styles

    normal = estilos["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12

    for nombre, tamano, color in (
        ("Heading 1", 20, AZUL),
        ("Heading 2", 14, AZUL_MEDIO),
        ("Heading 3", 12, AZUL_MEDIO),
    ):
        estilo = estilos[nombre]
        estilo.font.name = "Calibri"
        estilo.font.size = Pt(tamano)
        estilo.font.bold = True
        estilo.font.color.rgb = color
        estilo.paragraph_format.space_before = Pt(16 if nombre == "Heading 1" else 10)
        estilo.paragraph_format.space_after = Pt(6)
        estilo.paragraph_format.keep_with_next = True


def _portada(documento: Document) -> None:
    seccion = documento.sections[0]
    seccion.different_first_page_header_footer = True
    seccion.top_margin = Cm(2.2)
    seccion.bottom_margin = Cm(2.0)
    seccion.left_margin = Cm(2.2)
    seccion.right_margin = Cm(2.2)

    for _ in range(3):
        documento.add_paragraph()

    if LOGO.exists():
        parrafo = documento.add_paragraph()
        parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        parrafo.add_run().add_picture(str(LOGO), width=Cm(4.2))

    documento.add_paragraph()

    titulo = documento.add_paragraph()
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = titulo.add_run("SOFIABOT Inasistencias")
    run.bold = True
    run.font.size = Pt(30)
    run.font.color.rgb = AZUL

    subtitulo = documento.add_paragraph()
    subtitulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitulo.add_run("Manual de usuario")
    run.font.size = Pt(20)
    run.font.color.rgb = AZUL_MEDIO

    linea = documento.add_paragraph()
    linea.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _borde_inferior(linea)

    descripcion = documento.add_paragraph()
    descripcion.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = descripcion.add_run(
        "Descarga automática del consolidado de inasistencias\ny tablero de caracterización de aprendices"
    )
    run.font.size = Pt(12)
    run.font.color.rgb = GRIS

    for _ in range(5):
        documento.add_paragraph()

    centro = documento.add_paragraph()
    centro.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = centro.add_run("Centro ASTIN · SENA")
    run.bold = True
    run.font.size = Pt(14)
    run.font.color.rgb = AZUL

    version = documento.add_paragraph()
    version.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = version.add_run("Versión 1.0 · 30 de noviembre de 2026")
    run.font.size = Pt(10.5)
    run.font.color.rgb = GRIS_CLARO

    publico = documento.add_paragraph()
    publico.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = publico.add_run("Para usuarios sin conocimientos técnicos")
    run.italic = True
    run.font.size = Pt(10)
    run.font.color.rgb = GRIS_CLARO

    _salto(documento)


def _encabezado_y_pie(documento: Document) -> None:
    seccion = documento.sections[0]

    encabezado = seccion.header.paragraphs[0]
    encabezado.text = ""
    encabezado.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = encabezado.add_run("SOFIABOT Inasistencias · Manual de usuario")
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRIS_CLARO

    pie = seccion.footer.paragraphs[0]
    pie.text = ""
    pie.paragraph_format.tab_stops.clear_all()
    pie.paragraph_format.tab_stops.add_tab_stop(
        Cm(16.6), alignment=WD_TAB_ALIGNMENT.RIGHT
    )
    run = pie.add_run("Centro ASTIN · SENA")
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRIS_CLARO
    pie.add_run("\t")
    run = pie.add_run("Página ")
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRIS_CLARO
    _campo(pie, "PAGE")
    run = pie.add_run(" de ")
    run.font.size = Pt(8.5)
    run.font.color.rgb = GRIS_CLARO
    _campo(pie, "NUMPAGES")


def _control_documento(documento: Document) -> None:
    _titulo(documento, "Control del documento", 2)
    _tabla(
        documento,
        ["Dato", "Valor"],
        [
            ["Nombre", "Manual de usuario de SOFIABOT Inasistencias"],
            ["Versión", "1.0"],
            ["Fecha", "30 de noviembre de 2026"],
            ["Audiencia", "Usuarios del Centro ASTIN sin conocimientos técnicos"],
            [
                "Alcance",
                "Instalación, uso diario, tablero, seguridad y solución de problemas",
            ],
            ["Programa", "SOFIABOT_Inasistencias_Completo.exe (paquete portátil)"],
        ],
        anchos=[4.0, 12.6],
    )
    _parrafo(
        documento,
        "Este manual acompaña al paquete SOFIABOT_Inasistencias. Si el programa se "
        "actualiza, solicite la versión más reciente del manual.",
    )
    _salto(documento)


def _contenido(documento: Document) -> None:
    _titulo(documento, "Contenido", 1)
    secciones = [
        "1. Para qué sirve este programa",
        "2. Lo que necesita el computador",
        "3. Instalación paso a paso",
        "4. Uso de todos los días",
        "5. Cómo abrir y actualizar el tablero",
        "6. Dónde quedan los archivos",
        "7. Seguridad y datos de los aprendices",
        "8. Si algo sale mal",
        "9. Preguntas frecuentes",
        "10. Cómo pedir ayuda",
        "11. Glosario",
        "12. Listas de verificación",
        "Anexo. Información para el área de sistemas",
    ]
    for seccion in secciones:
        parrafo = documento.add_paragraph()
        parrafo.paragraph_format.space_after = Pt(4)
        run = parrafo.add_run(seccion)
        run.font.size = Pt(11.5)

    _salto(documento)


def _seccion_1(documento: Document) -> None:
    _titulo(documento, "1. Para qué sirve este programa", 1)
    _parrafo(
        documento,
        "SOFIABOT es un asistente que hace por usted una tarea repetitiva: entrar a "
        "Sofía Plus, descargar el reporte de inasistencias, limpiarlo y dejarlo listo "
        "para el tablero de caracterización de aprendices del Centro ASTIN.",
    )
    _parrafo(
        documento,
        "Usted no necesita saber programar ni entender cómo funciona por dentro. Solo "
        "debe instalar el programa una vez, escribir su usuario y contraseña, y dejar "
        "que Windows lo ejecute todos los días.",
    )

    _titulo(documento, "Lo que el programa hace por usted", 2)
    _vineta(documento, "Descarga el consolidado de inasistencias de Sofía Plus.")
    _vineta(documento, "Limpia el archivo y lo deja con las columnas que necesita Power BI.")
    _vineta(documento, "Guarda una copia diaria en la carpeta histórico.")
    _vineta(documento, "Actualiza los datos del tablero de caracterización.")
    _vineta(documento, "Genera dos páginas de consulta: una agregada y una nominal.")
    _vineta(documento, "Registra cada ejecución en un archivo de control.")

    _titulo(documento, "Lo que el programa no hace", 2)
    _vineta(
        documento,
        "No cambia su contraseña de Sofía Plus. Si el portal la exige, debe cambiarla usted.",
    )
    _vineta(
        documento,
        "No actualiza Power BI solo. Después de cada ejecución hay que abrir el tablero "
        "y usar Inicio > Actualizar.",
    )
    _vineta(documento, "No publica datos en Internet. Todo queda en el equipo.")
    _vineta(
        documento,
        "No funciona con el equipo apagado ni con la sesión de Windows cerrada.",
    )
    _vineta(
        documento,
        "No reemplaza su revisión. El tablero es una ayuda; las decisiones académicas "
        "deben confirmarse con las fuentes oficiales.",
    )

    _caja(
        documento,
        "En resumen",
        [
            "Sofía Plus → el bot descarga y limpia → Inasistencias.xls → el tablero se alimenta solo.",
            "Usted solo abre el tablero y pulsa Inicio > Actualizar.",
        ],
        FONDO_VERDE,
    )
    _salto(documento)


def _seccion_2(documento: Document) -> None:
    _titulo(documento, "2. Lo que necesita el computador", 1)
    _parrafo(
        documento,
        "Antes de instalar, revise esta lista. Si algo falta, pida apoyo al área de "
        "sistemas del Centro ASTIN.",
    )
    _tabla(
        documento,
        ["Requisito", "Detalle", "¿Lo tiene?"],
        [
            ["Windows", "Windows 10 u 11, de 64 bits.", "□"],
            ["Microsoft Excel", "Obligatorio. El programa lo usa para preparar el archivo.", "□"],
            ["Power BI Desktop", "Necesario para abrir y ver el tablero.", "□"],
            ["Internet", "Para entrar a Sofía Plus y descargar el reporte.", "□"],
            ["Espacio en disco", "Al menos 1 GB libre.", "□"],
            ["Permiso", "Poder crear una tarea en el Programador de tareas de Windows.", "□"],
            ["Sesión de Windows", "El equipo debe quedar encendido y con la sesión iniciada.", "□"],
        ],
        anchos=[3.6, 10.6, 2.4],
    )
    _parrafo(
        documento,
        "El programa no requiere instalar Python ni ninguna otra herramienta: todo lo "
        "necesario viaja dentro de la carpeta del paquete.",
    )
    _caja(
        documento,
        "Importante",
        [
            "Si el equipo es nuevo, instale primero Excel y Power BI Desktop.",
            "El programa no puede abrir el tablero si Power BI Desktop no está instalado.",
        ],
        FONDO_AMBAR,
    )
    _salto(documento)


def _seccion_3(documento: Document) -> None:
    _titulo(documento, "3. Instalación paso a paso", 1)
    _parrafo(
        documento,
        "La instalación se hace una sola vez por equipo. Siga los pasos en orden y no "
        "mueva la carpeta después de terminar.",
    )

    _numero(
        documento,
        1,
        "Copie la carpeta y renómbrela",
        "Copie la carpeta SOFIABOT_Inasistencias a C:\\ y cámbiele el nombre a SOFIABOT. "
        "El archivo SOFIABOT_Inasistencias_Completo.exe debe quedar directamente dentro "
        "de C:\\SOFIABOT. Si viene en ZIP, primero descomprímalo. No la deje en "
        "Descargas, en el escritorio ni dentro del ZIP.",
    )
    _numero(
        documento,
        2,
        "Abra el programa",
        "Dentro de C:\\SOFIABOT, haga doble clic en Abrir SOFIABOT.bat. Si Windows muestra "
        "un aviso de seguridad, elija Más información y luego Ejecutar de todas formas.",
    )
    _numero(
        documento,
        3,
        "Escriba su usuario y contraseña",
        "La primera vez, el programa pedirá su documento y su contraseña de Sofía Plus. "
        "Escríbalos con cuidado. Si la contraseña cambia, vuelva a abrir Abrir SOFIABOT.bat "
        "y el programa pedirá la nueva.",
    )
    _numero(
        documento,
        4,
        "Espere a que termine",
        "El navegador puede abrirse y cerrarse solo. No cierre la ventana del programa ni "
        "apague el equipo mientras trabaja. La primera vez puede tardar entre 5 y 15 "
        "minutos; las siguientes será más rápido.",
    )
    _numero(
        documento,
        5,
        "Verifique que quedó listo",
        "Al terminar debe aparecer una carpeta llamada Inasistencias en el Escritorio, con "
        "el archivo Inasistencias.xls y la carpeta Dashboard.",
    )
    _numero(
        documento,
        6,
        "Abra el tablero",
        "Entre a la carpeta Inasistencias, abra Dashboard y haga doble clic en "
        "Reporte_Inasistencias_ASTIN.pbip. Cuando Power BI termine de cargar, use "
        "Inicio > Actualizar.",
    )

    _caja(
        documento,
        "Qué debe ver al finalizar",
        [
            "En el Escritorio: una carpeta llamada Inasistencias.",
            "Dentro: Inasistencias.xls, la carpeta Dashboard y la carpeta histórico.",
            "En C:\\SOFIABOT: las carpetas logs y runtime, y el archivo config.json.",
            "En el Programador de tareas: SOFIABOT_Inasistencias_Diaria, a la 1:00 p.m.",
        ],
    )

    _titulo(documento, "Si Windows muestra un aviso azul", 2)
    _parrafo(
        documento,
        "Es normal la primera vez, porque el programa no tiene firma digital. Pulse Más "
        "información y luego Ejecutar de todas formas. Si el antivirus lo bloquea, pida a "
        "sistemas que autorice la carpeta C:\\SOFIABOT.",
    )

    _titulo(documento, "Si necesita reinstalar o mover el programa", 2)
    _parrafo(
        documento,
        "Cierre el programa, copie la carpeta completa a la nueva ubicación y abra de "
        "nuevo Abrir SOFIABOT.bat. No copie solo el archivo .exe: el programa necesita las "
        "carpetas dashboard y runtime que están a su lado.",
    )
    _salto(documento)


def _seccion_4(documento: Document) -> None:
    _titulo(documento, "4. Uso de todos los días", 1)
    _parrafo(
        documento,
        "Después de la instalación, el trabajo diario es muy sencillo: dejar el equipo "
        "listo y revisar el tablero cuando termine la ejecución.",
    )

    _titulo(documento, "Qué hace el programa solo", 2)
    _parrafo(
        documento,
        "Windows ejecuta la tarea SOFIABOT_Inasistencias_Diaria todos los días a la 1:00 "
        "p.m. La tarea abre el programa, descarga el reporte, lo limpia, guarda el "
        "histórico y actualiza los datos del tablero.",
    )

    _titulo(documento, "Qué debe hacer usted", 2)
    _check(documento, "Dejar el equipo encendido a la hora de la ejecución.")
    _check(documento, "Mantener la sesión de Windows iniciada (puede estar bloqueada).")
    _check(documento, "Cerrar Excel si tiene abierto Inasistencias.xls.")
    _check(documento, "Verificar que haya conexión a Internet.")

    _titulo(documento, "Qué pasa si el equipo estaba apagado", 2)
    _parrafo(
        documento,
        "La tarea no se ejecuta mientras el equipo está apagado. Si al encenderlo no ve "
        "datos nuevos, abra Abrir SOFIABOT.bat para ejecutarla a mano. El programa avisa "
        "si algo falla y deja el detalle en el registro.",
    )

    _titulo(documento, "Después de la ejecución", 2)
    _numero(documento, 1, "Abra el tablero", "Use el acceso Abrir Dashboard Power BI.bat o el archivo .pbip.")
    _numero(documento, 2, "Actualice", "En Power BI, use Inicio > Actualizar y espere a que termine.")
    _numero(documento, 3, "Revise la fecha", "Confirme que la fecha de corte sea la del día.")
    _numero(documento, 4, "Guarde", "Si hizo cambios de vista, guarde el archivo.")

    _caja(
        documento,
        "Regla de oro",
        [
            "El bot actualiza los datos, pero Power BI no se refresca solo.",
            "Cada día, después de la ejecución, hay que abrir el tablero y usar Inicio > Actualizar.",
        ],
        FONDO_AMBAR,
    )
    _salto(documento)


def _seccion_5(documento: Document) -> None:
    _titulo(documento, "5. Cómo abrir y actualizar el tablero", 1)

    _titulo(documento, "Cómo abrirlo", 2)
    _numero(documento, 1, "Abra la carpeta Inasistencias", "Está en el Escritorio.")
    _numero(documento, 2, "Entre a la carpeta Dashboard", "")
    _numero(
        documento,
        3,
        "Haga doble clic en Reporte_Inasistencias_ASTIN.pbip",
        "También puede usar el acceso Abrir Dashboard Power BI.bat que está en la carpeta Inasistencias.",
    )
    _numero(documento, 4, "Espere a que cargue", "Power BI puede tardar uno o dos minutos.")

    _titulo(documento, "Cómo actualizarlo", 2)
    _parrafo(
        documento,
        "Con el tablero abierto, use Inicio > Actualizar. Power BI leerá los archivos que "
        "dejó el bot y mostrará los datos nuevos. Espere a que termine antes de navegar "
        "entre las páginas.",
    )

    _titulo(documento, "Qué contiene el tablero", 2)
    _tabla(
        documento,
        ["Página", "Qué muestra"],
        [
            ["00 Inicio", "Resumen general y fecha de corte."],
            ["01 Caracterización Aprendices", "Perfil de los aprendices del Centro ASTIN."],
            ["02 Fichas y Programas en Riesgo", "Fichas y programas con más inasistencias."],
            ["03 Análisis Detallado", "Detalle por instructor, ficha y periodo."],
            ["04 Calidad de Datos", "Registros incompletos o inconsistentes."],
            ["05 Consulta semanal", "Consulta agregada por semana."],
        ],
        anchos=[5.0, 11.6],
    )

    _titulo(documento, "Si Power BI muestra un aviso de vista previa", 2)
    _parrafo(
        documento,
        "Algunas versiones de Power BI piden activar la vista previa de proyectos PBIP. "
        "Vaya a Archivo > Opciones > Características de vista previa, active la opción y "
        "vuelva a abrir el archivo. Si no la encuentra, actualice Power BI Desktop.",
    )
    _salto(documento)


def _seccion_6(documento: Document) -> None:
    _titulo(documento, "6. Dónde quedan los archivos", 1)
    _tabla(
        documento,
        ["Archivo o carpeta", "Qué contiene", "¿Se comparte?"],
        [
            ["Inasistencias.xls", "Reporte limpio del día. Es la fuente del tablero.", "No"],
            ["Dashboard", "Tablero de Power BI y datos procesados.", "Solo el tablero agregado"],
            ["histórico", "Copias diarias del reporte con nombres de aprendices.", "No"],
            ["control_inasistencias.xlsx", "Registro de descargas y errores.", "No"],
            ["logs", "Registro técnico de cada ejecución.", "Solo a soporte"],
            ["outputs\\portal_astin.html", "Portal con indicadores agregados.", "Sí"],
            ["outputs\\portal_local_completo.html", "Consulta nominal con datos personales.", "No"],
            ["data\\restricted", "Nombres y documentos de aprendices.", "No"],
        ],
        anchos=[5.2, 8.6, 2.8],
    )
    _parrafo(
        documento,
        "La carpeta operativa completa está en el Escritorio, dentro de Inasistencias. El "
        "programa y sus registros están en C:\\SOFIABOT.",
    )
    _caja(
        documento,
        "No borre",
        [
            "Inasistencias.xls: sin este archivo el tablero no puede actualizarse.",
            "Dashboard\\data: sin estos datos Power BI no puede refrescar.",
            "config.json: guarda la hora y la carpeta de trabajo.",
            ".env: guarda sus credenciales. No se comparte, pero tampoco se borra sin volver a configurarlas.",
        ],
    )
    _salto(documento)


def _seccion_7(documento: Document) -> None:
    _titulo(documento, "7. Seguridad y datos de los aprendices", 1)

    _titulo(documento, "Su contraseña", 2)
    _parrafo(
        documento,
        "La contraseña se guarda en el equipo para que la tarea diaria pueda ejecutarse "
        "sin preguntarle. No se muestra en pantalla ni se escribe en los registros, pero "
        "cualquier persona que use su sesión de Windows podría leerla. Por eso:",
    )
    _vineta(documento, "Bloquee la pantalla cuando se aleje del equipo.")
    _vineta(documento, "No comparta su usuario ni su contraseña.")
    _vineta(documento, "No copie la carpeta C:\\SOFIABOT a equipos compartidos.")
    _vineta(documento, "Si sospecha que alguien vio su contraseña, cámbiela en Sofía Plus y vuelva a ejecutar el bot.")

    _titulo(documento, "Datos personales", 2)
    _parrafo(
        documento,
        "Varios archivos contienen nombres, documentos y fechas de los aprendices. "
        "Trátelos como información confidencial:",
    )
    _vineta(documento, "No los envíe por correo, chat o mensajería.")
    _vineta(documento, "No los suba a servicios en la nube no autorizados.")
    _vineta(documento, "No los deje en equipos compartidos ni en memorias USB sin cifrar.")
    _vineta(documento, "Borre el portal nominal cuando termine una revisión.")
    _vineta(documento, "Use solo el portal agregado para presentaciones o informes.")

    _caja(
        documento,
        "Qué se puede compartir",
        [
            "Sí: portal_astin.html, con indicadores agregados y sin nombres.",
            "No: portal_local_completo.html, la carpeta histórico, data\\restricted y los archivos .xls con nombres.",
        ],
        FONDO_AMBAR,
    )
    _salto(documento)


def _seccion_8(documento: Document) -> None:
    _titulo(documento, "8. Si algo sale mal", 1)
    _parrafo(
        documento,
        "Busque en la primera columna lo que ve en pantalla. Si no encuentra el caso, "
        "revise la sección 10 y pida ayuda con la información indicada.",
    )
    _tabla(
        documento,
        ["Lo que ve", "Por qué pasa", "Qué hacer"],
        [
            [
                "No aparece el cuadro de contraseña",
                "Ya hay credenciales guardadas",
                "Abra Abrir SOFIABOT.bat. Si necesita cambiarlas, pida apoyo a sistemas.",
            ],
            [
                "Sofía Plus rechaza la contraseña",
                "La clave cambió, caducó o está mal escrita",
                "Verifique la clave en el portal. Vuelva a abrir el programa y escriba la nueva.",
            ],
            [
                "El programa se queda en el navegador",
                "El portal está lento o no hay Internet",
                "Espere unos minutos. Revise la conexión y el registro de ejecución.",
            ],
            [
                "Dice que no encontró Excel",
                "Excel no está instalado o está bloqueado",
                "Instale Excel, ciérrelo y vuelva a ejecutar el programa.",
            ],
            [
                "El archivo está en uso",
                "Excel o Power BI tienen abierto Inasistencias.xls",
                "Cierre el programa que lo tenga abierto y vuelva a ejecutar.",
            ],
            [
                "La tarea no se ejecutó",
                "El equipo estaba apagado, la sesión cerrada o la tarea deshabilitada",
                "Encienda el equipo, inicie sesión y ejecute Abrir SOFIABOT.bat a mano.",
            ],
            [
                "El tablero no muestra datos nuevos",
                "Falta actualizar Power BI",
                "Abra el tablero y use Inicio > Actualizar.",
            ],
            [
                "Power BI no abre el archivo",
                "Versión antigua o vista previa desactivada",
                "Actualice Power BI Desktop y active la vista previa de PBIP.",
            ],
            [
                "Faltan los datos del tablero",
                "Falló la actualización de datos",
                "Revise el registro y vuelva a ejecutar el programa.",
            ],
            [
                "El portal local no abre",
                "El archivo se movió o se borró",
                "Vuelva a ejecutar el programa para regenerarlo.",
            ],
            [
                "Windows bloquea el programa",
                "Aviso de seguridad o antivirus",
                "Elija Más información > Ejecutar de todas formas o pida autorización a sistemas.",
            ],
            [
                "No se pudo crear la tarea diaria",
                "Faltan permisos en el equipo",
                "Pida a sistemas que revise el Programador de tareas.",
            ],
        ],
        anchos=[5.2, 5.4, 6.0],
    )

    _titulo(documento, "Cómo revisar el registro", 2)
    _numero(documento, 1, "Abra C:\\SOFIABOT\\logs", "")
    _numero(documento, 2, "Abra ejecucion_diaria.log con el Bloc de notas", "")
    _numero(documento, 3, "Mire las últimas líneas", "Las más recientes están al final.")
    _numero(documento, 4, "No modifique el archivo", "Solo lectura.")
    _salto(documento)


def _seccion_9(documento: Document) -> None:
    _titulo(documento, "9. Preguntas frecuentes", 1)

    preguntas = [
        (
            "¿Puedo cambiar la hora de ejecución?",
            "Sí, pero no basta con editar un archivo: hay que reprogramar la tarea de "
            "Windows. Solicite el cambio al área de sistemas.",
        ),
        (
            "¿El programa funciona si cierro la sesión de Windows?",
            "No. La tarea necesita la sesión iniciada. El equipo puede estar bloqueado, "
            "pero no cerrado.",
        ),
        (
            "¿Power BI se actualiza solo?",
            "No. El programa deja los datos listos, pero el refresco se hace a mano con "
            "Inicio > Actualizar.",
        ),
        (
            "¿Puedo ejecutar el programa dos veces el mismo día?",
            "Sí. La copia del histórico de ese día se reemplaza y el archivo principal "
            "también se actualiza.",
        ),
        (
            "¿Puedo compartir el tablero?",
            "Puede compartir el portal agregado. No comparta el portal nominal, la "
            "carpeta histórico ni data\\restricted.",
        ),
        (
            "¿Qué pasa si Sofía Plus cambia su página?",
            "El programa puede fallar en la navegación. Avise a sistemas con el mensaje "
            "de error y la fecha.",
        ),
        (
            "¿Puedo mover la carpeta C:\\SOFIABOT?",
            "Sí, pero debe volver a abrir Abrir SOFIABOT.bat desde la nueva ubicación. No "
            "mueva solo el .exe.",
        ),
        (
            "¿Cómo desinstalo el programa?",
            "Pida a sistemas que cancele la tarea SOFIABOT_Inasistencias_Diaria. Luego "
            "puede borrar C:\\SOFIABOT y la carpeta Inasistencias del Escritorio. Haga "
            "copia del histórico antes de borrar.",
        ),
    ]
    for pregunta, respuesta in preguntas:
        _titulo(documento, pregunta, 2)
        _parrafo(documento, respuesta)
    _salto(documento)


def _seccion_10(documento: Document) -> None:
    _titulo(documento, "10. Cómo pedir ayuda", 1)
    _parrafo(
        documento,
        "Si el programa no funciona, reúna esta información antes de contactar al área de "
        "sistemas o al responsable del proyecto:",
    )
    _check(documento, "La fecha y la hora en que ocurrió el problema.")
    _check(documento, "Una captura de pantalla del mensaje.")
    _check(documento, "Las últimas 40 líneas de C:\\SOFIABOT\\logs\\ejecucion_diaria.log.")
    _check(documento, "La versión de Windows, Excel y Power BI.")
    _check(documento, "Si el equipo estaba encendido y con sesión iniciada.")

    _caja(
        documento,
        "Nunca envíe",
        [
            "Su contraseña de Sofía Plus.",
            "El archivo .env.",
            "Archivos .xls con nombres de aprendices.",
            "El portal nominal (portal_local_completo.html).",
        ],
        FONDO_AMBAR,
    )
    _parrafo(
        documento,
        "Canal de atención: mesa de ayuda del Centro ASTIN o el responsable del proyecto "
        "de inasistencias.",
    )
    _salto(documento)


def _seccion_11(documento: Document) -> None:
    _titulo(documento, "11. Glosario", 1)
    _tabla(
        documento,
        ["Palabra", "Qué significa"],
        [
            ["Sofía Plus", "Portal del SENA donde están los reportes de inasistencias."],
            ["Consolidado", "Reporte que reúne las inasistencias de varias fichas."],
            ["Tablero", "Conjunto de gráficos y tablas en Power BI para analizar los datos."],
            ["Power BI", "Programa de Microsoft para abrir y actualizar el tablero."],
            ["Actualizar", "Volver a leer los datos para ver los cambios del día."],
            ["Tarea programada", "Orden que Windows ejecuta sola a una hora fija."],
            ["Histórico", "Carpeta con las copias diarias del reporte."],
            ["Portal agregado", "Página con totales, sin nombres de aprendices."],
            ["Portal nominal", "Página con nombres y documentos; es confidencial."],
            ["Datos personales", "Información que identifica a una persona, como nombre o documento."],
        ],
        anchos=[4.2, 12.4],
    )
    _salto(documento)


def _seccion_12(documento: Document) -> None:
    _titulo(documento, "12. Listas de verificación", 1)

    _titulo(documento, "Cada día", 2)
    for texto in (
        "El equipo está encendido y con la sesión iniciada.",
        "Hay conexión a Internet.",
        "Excel está cerrado.",
        "La tarea se ejecutó a la 1:00 p.m.",
        "El tablero se actualizó con Inicio > Actualizar.",
        "La fecha de corte es la del día.",
    ):
        _check(documento, texto)

    _titulo(documento, "Cada semana", 2)
    for texto in (
        "Revisar el registro en busca de errores.",
        "Confirmar que el histórico tiene las copias recientes.",
        "Abrir el tablero y validar los indicadores.",
        "Revisar el espacio libre en disco.",
    ):
        _check(documento, texto)

    _titulo(documento, "Cada mes", 2)
    for texto in (
        "Verificar que la contraseña de Sofía Plus siga vigente.",
        "Confirmar que la tarea siga activa en Windows.",
        "Probar que Power BI abre el tablero sin errores.",
        "Borrar los portales nominales que ya no se necesiten.",
    ):
        _check(documento, texto)
    _salto(documento)


def _anexo(documento: Document) -> None:
    _titulo(documento, "Anexo. Información para el área de sistemas", 1)
    _parrafo(
        documento,
        "Esta página es para quien administra el equipo. El usuario final no necesita "
        "leerla.",
    )
    _tabla(
        documento,
        ["Tema", "Detalle"],
        [
            ["Carpeta del programa", "C:\\SOFIABOT (no requiere instalador)."],
            ["Ejecutable", "SOFIABOT_Inasistencias_Completo.exe."],
            ["Python del tablero", "Incluido en runtime\\python.exe."],
            ["Datos del tablero", "dashboard\\ (PBIP, modelo, reporte y scripts)."],
            ["Tarea de Windows", "SOFIABOT_Inasistencias_Diaria, todos los días a las 13:00."],
            ["Lanzador de la tarea", "ejecutar_inasistencias_diaria.bat."],
            ["Registro diario", "logs\\ejecucion_diaria.log (rotativo, 2 MB × 5)."],
            ["Registro de la interfaz", "logs\\sofiabot_app.log."],
            ["Configuración", "config.json (hora, carpeta destino, reintentos)."],
            ["Credenciales", ".env (SOFIA_USUARIO y SOFIA_PASSWORD)."],
            ["Salida", "<Escritorio>\\Inasistencias."],
            ["Puerto / red", "Acceso HTTPS/HTTP a senasofiaplus.edu.co."],
            ["Requisito", "Microsoft Excel instalado para renombrar la hoja."],
        ],
        anchos=[5.0, 11.6],
    )
    _parrafo(
        documento,
        "Para cambiar la hora: abra el Programador de tareas de Windows, busque la tarea "
        "SOFIABOT_Inasistencias_Diaria, entre a Propiedades > Desencadenadores y edite el "
        "horario. Para revisar el estado, consulte esa misma ventana o el registro diario.",
    )
    _caja(
        documento,
        "Seguridad pendiente",
        [
            "Las credenciales se guardan en .env en texto plano. Se recomienda migrarlas al Administrador de credenciales de Windows (keyring/DPAPI).",
            "El portal de Sofía Plus se sirve por HTTP; confirme con TI si el inicio de sesión viaja cifrado.",
        ],
        FONDO_AMBAR,
    )


def main() -> int:
    documento = Document()
    _configurar_estilos(documento)
    _portada(documento)
    _encabezado_y_pie(documento)
    _control_documento(documento)
    _contenido(documento)
    _seccion_1(documento)
    _seccion_2(documento)
    _seccion_3(documento)
    _seccion_4(documento)
    _seccion_5(documento)
    _seccion_6(documento)
    _seccion_7(documento)
    _seccion_8(documento)
    _seccion_9(documento)
    _seccion_10(documento)
    _seccion_11(documento)
    _seccion_12(documento)
    _anexo(documento)

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    documento.save(SALIDA)
    print(f"Manual generado: {SALIDA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
