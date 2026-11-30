#!/usr/bin/env python3
"""
Generador de Documentación Oficial en PDF - Centro Médico Sagrada Familia
Sistema Clínico Inteligente y Expediente Electrónico (NOM-004-SSA3 / NOM-024-SSA3)
"""

import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch, cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
    HRFlowable,
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """Canvas que calcula el total de páginas y agrega encabezado y pie de página institucional."""
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            # Portada: no dibujar encabezado/pie estándar
            return

        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        # Encabezado (Header)
        self.drawString(54, letter[1] - 36, "SAGRADA FAMILIA • CENTRO MÉDICO INTEGRAL")
        self.drawRightString(letter[0] - 54, letter[1] - 36, "Manual de Operación y Documentación Oficial v2.1")
        self.setStrokeColor(colors.HexColor("#008080"))
        self.setLineWidth(1)
        self.line(54, letter[1] - 42, letter[0] - 54, letter[1] - 42)

        # Pie de página (Footer)
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.8)
        self.line(54, 45, letter[0] - 54, 45)

        self.drawString(54, 32, "Confidencial - Cumplimiento NOM-004-SSA3-2012 / NOM-024-SSA3-2012 | Coatepec, Ver.")
        page_text = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(letter[0] - 54, 32, page_text)

        self.restoreState()


def build_documentation_pdf(filename="Documentacion_Sistema_Clinico_Sagrada_Familia.pdf"):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )

    styles = getSampleStyleSheet()

    # Colores corporativos
    C_PRIMARY = colors.HexColor("#008080")       # Teal institucional
    C_SECONDARY = colors.HexColor("#0e7490")     # Cyan oscuro
    C_DARK = colors.HexColor("#0f172a")          # Slate muy oscuro
    C_MUTED = colors.HexColor("#475569")         # Slate neutro
    C_LIGHT_BG = colors.HexColor("#f1f5f9")      # Fondo claro
    C_CARD_BG = colors.HexColor("#f8fafc")       # Fondo tarjetas
    C_BORDER = colors.HexColor("#cbd5e1")        # Bordes
    C_ACCENT_RED = colors.HexColor("#dc2626")    # Alerta roja

    # Estilos de tipografía
    title_cover = ParagraphStyle(
        "CoverTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        textColor=C_PRIMARY,
        alignment=1, # Centrado
    )

    subtitle_cover = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=C_DARK,
        alignment=1,
    )

    meta_cover = ParagraphStyle(
        "CoverMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=C_MUTED,
        alignment=1,
    )

    h1_style = ParagraphStyle(
        "Header1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=C_PRIMARY,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True,
    )

    h2_style = ParagraphStyle(
        "Header2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=C_SECONDARY,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=C_DARK,
        spaceAfter=5,
    )

    body_bold = ParagraphStyle(
        "BodyBold",
        parent=body_style,
        fontName="Helvetica-Bold",
    )

    bullet_style = ParagraphStyle(
        "BulletItem",
        parent=body_style,
        leftIndent=15,
        bulletIndent=5,
        spaceAfter=3,
    )

    code_style = ParagraphStyle(
        "CodeBlock",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#047857"),
        backColor=colors.HexColor("#f0fdf4"),
        borderColor=colors.HexColor("#bbf7d0"),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=6,
    )

    badge_red = ParagraphStyle(
        "BadgeRed",
        parent=body_style,
        fontName="Helvetica-Bold",
        fontSize=8.5,
        textColor=colors.HexColor("#b91c1c"),
    )

    story = []

    # =========================================================================
    # PORTADA
    # =========================================================================
    story.append(Spacer(1, 40))
    
    # Emblema / Cruz médica estilizada
    emblem_data = [
        [Paragraph("<font color='#008080' size='36'><b>SA+RADA FAMILIA</b></font>", ParagraphStyle("Emblem", alignment=1))],
        [Paragraph("<font color='#0e7490' size='13'><b>CENTRO MÉDICO INTEGRAL</b></font>", ParagraphStyle("Emblem2", alignment=1))],
        [Paragraph("<font color='#64748b' size='9'>COATEPEC, VERACRUZ</font>", ParagraphStyle("Emblem3", alignment=1))]
    ]
    t_emblem = Table(emblem_data, colWidths=[500])
    t_emblem.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(t_emblem)

    story.append(Spacer(1, 30))
    story.append(HRFlowable(width="80%", thickness=2, color=C_PRIMARY, spaceBefore=0, spaceAfter=20))

    story.append(Paragraph("SISTEMA CLÍNICO INTELIGENTE Y EXPEDIENTE ELECTRÓNICO", title_cover))
    story.append(Spacer(1, 8))
    story.append(Paragraph("DOCUMENTACIÓN TÉCNICA, MANUAL DE OPERACIÓN E INSTALACIÓN LOCAL", subtitle_cover))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Arquitectura Full-Stack, Cumplimiento Normativo NOM-004-SSA3 / NOM-024-SSA3<br/>Soporte para Windows, Tablets (PWA/Android) y Celulares en Red Local", meta_cover))

    story.append(Spacer(1, 40))

    # Tarjeta de Datos de la Institución
    info_table_data = [
        [
            Paragraph("<b>Institución Médica:</b>", body_style),
            Paragraph("Sagrada Familia • Centro Médico Integral", body_style)
        ],
        [
            Paragraph("<b>Dirección Oficial:</b>", body_style),
            Paragraph("Calle Juan de Dios Peza #531, Col: Manantiales, Coatepec, Veracruz (C.P. 91570)", body_style)
        ],
        [
            Paragraph("<b>Teléfonos / WhatsApp:</b>", body_style),
            Paragraph("2281294511 y 2281503007", body_style)
        ],
        [
            Paragraph("<b>Médicos Responsables:</b>", body_style),
            Paragraph("• <b>Dr. Ricardo Ramírez García:</b> Médico General y Naturista (Céd. Prof. 8492011 / SF-RP-2022)<br/>• <b>Dra. Norma Angelina Cortina García:</b> Psicóloga Clínica (Céd. Prof. 9572023 / SF-057-2023)", body_style)
        ],
        [
            Paragraph("<b>Normativas Certificadas:</b>", body_style),
            Paragraph("• <b>NOM-004-SSA3-2012:</b> Del Expediente Clínico (Retención de 5 años, confidencialidad, SOAP)<br/>• <b>NOM-024-SSA3-2012:</b> Sistemas de Información de Registro Electrónico para la Salud", body_style)
        ],
        [
            Paragraph("<b>Versión del Software:</b>", body_style),
            Paragraph("Versión 2.1.0 LTS (Release Estable Local)", body_style)
        ],
        [
            Paragraph("<b>Fecha del Documento:</b>", body_style),
            Paragraph("Noviembre 2026", body_style)
        ],
    ]
    t_info = Table(info_table_data, colWidths=[140, 360])
    t_info.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), C_CARD_BG),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_info)

    story.append(Spacer(1, 30))
    story.append(HRFlowable(width="80%", thickness=1, color=C_BORDER, spaceBefore=0, spaceAfter=15))
    story.append(Paragraph("<i>Documento Técnico Confidencial - Centro Médico Sagrada Familia</i>", meta_cover))

    story.append(PageBreak())

    # =========================================================================
    # ÍNDICE GENERAL / TABLA DE CONTENIDOS
    # =========================================================================
    story.append(Paragraph("ÍNDICE GENERAL", h1_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=C_PRIMARY, spaceBefore=2, spaceAfter=12))

    index_data = [
        [Paragraph("<b>Capítulo 1:</b> Resumen Ejecutivo e Identidad de la Clínica", body_style), Paragraph("Página 3", body_style)],
        [Paragraph("<b>Capítulo 2:</b> Cumplimiento Normativo Sanitario (NOM-004 y NOM-024)", body_style), Paragraph("Página 3", body_style)],
        [Paragraph("<b>Capítulo 3:</b> Arquitectura Técnica y Pila Tecnológica", body_style), Paragraph("Página 4", body_style)],
        [Paragraph("<b>Capítulo 4:</b> Instalación y Puesta en Marcha en Windows (1 Clic)", body_style), Paragraph("Página 5", body_style)],
        [Paragraph("<b>Capítulo 5:</b> Conexión e Instalación en Tablets y Celulares (PWA y APK)", body_style), Paragraph("Página 6", body_style)],
        [Paragraph("<b>Capítulo 6:</b> Módulos del Sistema y Manual de Operación por Perfiles", body_style), Paragraph("Página 7", body_style)],
        [Paragraph("<b>Capítulo 7:</b> Seguridad, Roles (RBAC), Auditoría y Respaldo de Datos", body_style), Paragraph("Página 8", body_style)],
        [Paragraph("<b>Capítulo 8:</b> Receta Médica Oficial Sagrada Familia (300 DPI)", body_style), Paragraph("Página 9", body_style)],
    ]
    t_index = Table(index_data, colWidths=[420, 80])
    t_index.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, C_BORDER),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_index)

    story.append(Spacer(1, 15))

    # =========================================================================
    # CAPÍTULO 1: RESUMEN EJECUTIVO
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 1: RESUMEN EJECUTIVO E IDENTIDAD DE LA CLÍNICA", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))
    
    story.append(Paragraph(
        "El <b>Sistema Clínico Inteligente y Expediente Electrónico</b> de <b>Sagrada Familia • Centro Médico Integral</b> "
        "es una plataforma integral diseñada específicamente para digitalizar y optimizar la atención médica ambulatoria, "
        "psicoterapéutica, recepción y farmacia del centro de salud ubicado en Coatepec, Veracruz.",
        body_style
    ))
    story.append(Paragraph(
        "El sistema resuelve de forma directa los tres grandes desafíos de la operación diaria del consultorio: "
        "1) <b>Control riguroso del expediente clínico</b> con antecedentes, signos vitales evolutivos y notas clínicas confidenciales; "
        "2) <b>Emisión instantánea de recetas médicas oficiales</b> con formato idéntico al talonario físico (300 DPI) con advertencias dietéticas, "
        "diagnóstico CIE-10 y envío directo por WhatsApp; "
        "3) <b>Operatividad 100% local y autónoma</b>, funcionando en la red interna de la clínica sin depender de conexión a internet para dar consultas.",
        body_style
    ))

    # =========================================================================
    # CAPÍTULO 2: CUMPLIMIENTO NORMATIVO
    # =========================================================================
    story.append(Spacer(1, 8))
    story.append(Paragraph("CAPÍTULO 2: CUMPLIMIENTO NORMATIVO SANITARIO (NOM-004 Y NOM-024)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph("<b>1. Cumplimiento con la NOM-004-SSA3-2012 (Del Expediente Clínico):</b>", h2_style))
    story.append(Paragraph("• <b>Estructura SOAP Obligatoria:</b> Notas de evolución estructuradas en Subjetivo, Objetivo, Análisis/Diagnóstico y Plan de Tratamiento.", bullet_style))
    story.append(Paragraph("• <b>Folio Único Consecutivo:</b> Asignación de expediente institucional con nomenclatura oficial (ej. <code>SF-10491</code>).", bullet_style))
    story.append(Paragraph("• <b>Alerta Visual Crítica de Alergias:</b> Cintillo en rojo de alto impacto visual visible permanentemente en el encabezado del paciente (ej. <i>'ALERTA: ALÉRGICO A PENICILINA'</i>) para evitar shock anafiláctico.", bullet_style))
    story.append(Paragraph("• <b>Retención Mínima de 5 Años:</b> Base de datos SQLite local con copias de seguridad automáticas comprimidas (<code>.db.gz</code>) para auditoría sanitaria.", bullet_style))

    story.append(Paragraph("<b>2. Cumplimiento con la NOM-024-SSA3-2012 (Sistemas de Información para la Salud):</b>", h2_style))
    story.append(Paragraph("• <b>Autenticación Robusta y Roles (RBAC):</b> Cada miembro del equipo ingresa con usuario y contraseña únicos.", bullet_style))
    story.append(Paragraph("• <b>Bitácora Inmutable de Accesos (Audit Logs):</b> Registro detallado de fecha, hora, usuario, rol y acción realizada en cada expediente.", bullet_style))
    story.append(Paragraph("• <b>Bloqueo Automático por Inactividad:</b> Cierre de pantalla tras 15 minutos sin uso para prevenir acceso no autorizado si el médico se ausenta.", bullet_style))
    story.append(Paragraph("• <b>Privacidad y Secreto Médico:</b> Recepción solo visualiza datos demográficos y turnos; las notas clínicas y diagnósticos son accesibles exclusivamente por los médicos tratantes.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 3: ARQUITECTURA TÉCNICA
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 3: ARQUITECTURA TÉCNICA Y PILA TECNOLÓGICA", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El sistema está construido con una arquitectura moderna de desacoplamiento desacoplado: una API REST de alto desempeño en el backend "
        "y una Interfaz de Usuario Reactiva / Móvil en el frontend.",
        body_style
    ))

    arch_data = [
        [
            Paragraph("<b>Capa</b>", body_bold),
            Paragraph("<b>Tecnología</b>", body_bold),
            Paragraph("<b>Propósito y Justificación Técnica</b>", body_bold)
        ],
        [
            Paragraph("<b>Backend API</b>", body_style),
            Paragraph("Python 3.11+ / FastAPI", body_style),
            Paragraph("Servidor asíncrono ultrarrápido. Procesa reglas clínicas, autenticación JWT, catálogos y emite PDFs con ReportLab.", body_style)
        ],
        [
            Paragraph("<b>Base de Datos</b>", body_style),
            Paragraph("SQLite 3 (consultorio.db)", body_style),
            Paragraph("Base de datos local embebida sin necesidad de instalar servicios pesados como MySQL o Postgres. Extremadamente veloz y fácil de respaldar con solo copiar un archivo.", body_style)
        ],
        [
            Paragraph("<b>Frontend UI</b>", body_style),
            Paragraph("Ionic 9 / Angular 22", body_style),
            Paragraph("Framework corporativo para aplicaciones clínicas con diseño responsive que se adapta automáticamente a monitores grandes, laptops y tablets.", body_style)
        ],
        [
            Paragraph("<b>Distribución Móvil</b>", body_style),
            Paragraph("PWA + Capacitor Android", body_style),
            Paragraph("Permite instalar la aplicación en Tablets (Android / iPad) y celulares tanto de forma directa vía Wi-Fi (PWA) como mediante archivo APK nativo.", body_style)
        ],
        [
            Paragraph("<b>Servidor Integrado</b>", body_style),
            Paragraph("FastAPI Static Mount", body_style),
            Paragraph("FastAPI sirve tanto la API (<code>/api/*</code>) como la interfaz web compilada (<code>/</code>), eliminando la necesidad de tener Node.js en la máquina de la clínica.", body_style)
        ],
    ]
    t_arch = Table(arch_data, colWidths=[90, 130, 280])
    t_arch.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_PRIMARY),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_arch)

    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Topología de Red Local en el Consultorio:</b>", h2_style))
    story.append(Paragraph(
        "En la clínica no se requiere internet para el funcionamiento interno. Todos los dispositivos se conectan "
        "al módem o router Wi-Fi de la clínica. La computadora principal tiene asignada una IP local (ej. <code>192.168.1.50</code>) "
        "y todos los demás dispositivos acceden directamente a través del puerto <code>8000</code>.",
        body_style
    ))

    # Diagrama de Topología en Tabla
    topo_data = [
        [Paragraph("<b>DISPOSITIVO</b>", body_bold), Paragraph("<b>DIRECCIÓN DE ACCESO</b>", body_bold), Paragraph("<b>FUNCIÓN PRINCIPAL</b>", body_bold)],
        [Paragraph("PC Servidor (Recepción / Dr. Ricardo)", body_style), Paragraph("<code>http://localhost:8000</code>", code_style), Paragraph("Servidor principal, base de datos y estación médica.", body_style)],
        [Paragraph("Tablet 1 (Consultorio Médico)", body_style), Paragraph("<code>http://192.168.1.X:8000</code>", code_style), Paragraph("Pase de visita, captura de signos y receta digital.", body_style)],
        [Paragraph("Tablet 2 (Consultorio Psicología)", body_style), Paragraph("<code>http://192.168.1.X:8000</code>", code_style), Paragraph("Expediente psicológico y notas psicoterapéuticas.", body_style)],
        [Paragraph("Dispositivo Farmacia", body_style), Paragraph("<code>http://192.168.1.X:8000</code>", code_style), Paragraph("Surtido de recetas y control de existencias.", body_style)],
    ]
    t_topo = Table(topo_data, colWidths=[150, 150, 200])
    t_topo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_SECONDARY),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_topo)

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 4: MANUAL DE INSTALACIÓN EN WINDOWS
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 4: INSTALACIÓN Y PUESTA EN MARCHA EN WINDOWS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "Se diseñó un mecanismo de instalación en <b>1 Solo Clic</b> pensado para el personal del consultorio sin conocimientos técnicos.",
        body_style
    ))

    story.append(Paragraph("<b>Paso 1: Ejecutar el Instalador Automático</b>", h2_style))
    story.append(Paragraph("1. Copie la carpeta del sistema clínico en el disco local de la computadora (ej. <code>C:\\SagradaFamilia</code>).", bullet_style))
    story.append(Paragraph("2. Haga doble clic en el archivo:", bullet_style))
    story.append(Paragraph("instalar_windows.bat", code_style))
    story.append(Paragraph("3. El instalador ejecutará automáticamente las siguientes acciones:", bullet_style))
    story.append(Paragraph("   • Verifica si Python 3 está presente; si no, lo descarga e instala de manera desatendida.", bullet_style))
    story.append(Paragraph("   • Crea el entorno virtual <code>backend\\venv</code> y descarga las librerías oficiales.", bullet_style))
    story.append(Paragraph("   • Inicializa la base de datos <code>consultorio.db</code> con el catálogo CIE-10 y médicos.", bullet_style))
    story.append(Paragraph("   • Genera un <b>Acceso Directo</b> en el Escritorio titulado <b>'Sagrada Familia - Clinica'</b>.", bullet_style))

    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Paso 2: Operación Diaria (Cómo Iniciar el Sistema)</b>", h2_style))
    story.append(Paragraph("Cada mañana, para iniciar el consultorio:", bullet_style))
    story.append(Paragraph("1. Haga doble clic en el icono del Escritorio <b>'Sagrada Familia - Clinica'</b> (o en <code>iniciar_sistema.bat</code>).", bullet_style))
    story.append(Paragraph("2. Se abrirá automáticamente su navegador en <code>http://localhost:8000</code>.", bullet_style))
    story.append(Paragraph("3. La ventana de consola mostrará en letras verdes la IP del equipo para que las tablets se conecten.", bullet_style))
    story.append(Paragraph("4. <b>Importante:</b> Deje minimizada esa ventana durante toda la jornada de trabajo.", bullet_style))

    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Paso 3: Detener el Sistema al Finalizar la Jornada</b>", h2_style))
    story.append(Paragraph("Al terminar el turno de atención:", bullet_style))
    story.append(Paragraph("• Presione cualquier tecla en la ventana del servidor o ejecute <code>detener_sistema.bat</code>.", bullet_style))

    # Tarjeta de Scripts Windows
    scripts_data = [
        [Paragraph("<b>Archivo Script</b>", body_bold), Paragraph("<b>Ubicación</b>", body_bold), Paragraph("<b>Propósito</b>", body_bold)],
        [Paragraph("<code>instalar_windows.bat</code>", body_style), Paragraph("Directorio raíz", body_style), Paragraph("Instalador inicial de 1 solo clic. Configura todo el entorno.", body_style)],
        [Paragraph("<code>iniciar_sistema.bat</code>", body_style), Paragraph("Directorio raíz", body_style), Paragraph("Arranca el servidor en red local y abre el navegador.", body_style)],
        [Paragraph("<code>detener_sistema.bat</code>", body_style), Paragraph("Directorio raíz", body_style), Paragraph("Cierra los procesos de forma limpia y segura.", body_style)],
        [Paragraph("<code>crear_acceso_directo.vbs</code>", body_style), Paragraph("<code>windows/</code>", body_style), Paragraph("Genera el icono del sistema en el Escritorio del usuario.", body_style)],
    ]
    t_scripts = Table(scripts_data, colWidths=[150, 110, 240])
    t_scripts.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_CARD_BG),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_scripts)

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 5: CONEXIÓN EN TABLETS Y CELULARES
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 5: CONEXIÓN E INSTALACIÓN EN TABLETS Y CELULARES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "Para que los médicos puedan realizar consultas en tablets dentro del consultorio o en movimiento, "
        "se disponen de dos métodos según la preferencia de la clínica:",
        body_style
    ))

    story.append(Paragraph("<b>MÉTODO A: Instalación PWA (Recomendado - Sin Cables ni Tiendas)</b>", h2_style))
    story.append(Paragraph(
        "La aplicación incluye tecnología <i>Progressive Web App</i>. No requiere conectar la tablet a la computadora ni usar Google Play Store o App Store.",
        body_style
    ))
    story.append(Paragraph("<b>Pasos para instalar en Tablets Android (Samsung, Lenovo, etc.):</b>", body_bold))
    story.append(Paragraph("1. Conecte la tablet a la misma red Wi-Fi del consultorio.", bullet_style))
    story.append(Paragraph("2. Abra el navegador <b>Google Chrome</b> e ingrese la IP de la computadora principal (ej. <code>http://192.168.1.50:8000</code>).", bullet_style))
    story.append(Paragraph("3. Aparecerá en la parte inferior un mensaje: <i>'Agregar Sagrada Familia a la pantalla principal'</i>. Presione <b>Instalar</b>.", bullet_style))
    story.append(Paragraph("4. Si no aparece, toque el menú de 3 puntos (<code>⋮</code>) arriba a la derecha y seleccione <b>'Instalar aplicación'</b>.", bullet_style))
    story.append(Paragraph("5. En la pantalla de su tablet aparecerá el icono oficial. Al tocarlo se abrirá a <b>pantalla completa</b> como una App nativa.", bullet_style))

    story.append(Spacer(1, 4))
    story.append(Paragraph("<b>Pasos para instalar en iPads (iOS / iPadOS):</b>", body_bold))
    story.append(Paragraph("1. Conecte el iPad a la red Wi-Fi de la clínica y abra el navegador <b>Safari</b>.", bullet_style))
    story.append(Paragraph("2. Ingrese la dirección IP del servidor central (ej. <code>http://192.168.1.50:8000</code>).", bullet_style))
    story.append(Paragraph("3. Presione el botón <b>Compartir</b> (cuadrado con flecha hacia arriba).", bullet_style))
    story.append(Paragraph("4. Toque la opción <b>'Agregar a pantalla de inicio'</b>.", bullet_style))

    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>MÉTODO B: Archivo APK Nativo de Android (Capacitor)</b>", h2_style))
    story.append(Paragraph(
        "Para instalar un archivo <code>.apk</code> tradicional en tablets Android:",
        body_style
    ))
    story.append(Paragraph("1. En la carpeta del proyecto se encuentra el script automatizado de compilación:", bullet_style))
    story.append(Paragraph("./mobile/construir_apk.sh", code_style))
    story.append(Paragraph("2. Este script compila el frontend de Angular, sincroniza con Capacitor y genera el APK:", bullet_style))
    story.append(Paragraph("frontend/android/app/build/outputs/apk/debug/app-debug.apk", code_style))
    story.append(Paragraph("3. Envíe el archivo <code>app-debug.apk</code> a la tablet por USB, WhatsApp o Bluetooth e instálelo.", bullet_style))
    story.append(Paragraph("4. La aplicación ya cuenta con la bandera <code>usesCleartextTraffic='true'</code> para comunicarse fluidamente por HTTP en la red local.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 6: MÓDULOS DEL SISTEMA Y OPERACIÓN POR ROLES
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 6: MÓDULOS DEL SISTEMA Y OPERACIÓN POR ROLES", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    modules_data = [
        [
            Paragraph("<b>Módulo</b>", body_bold),
            Paragraph("<b>Ruta</b>", body_bold),
            Paragraph("<b>Funcionalidad y Cumplimiento NOM</b>", body_bold)
        ],
        [
            Paragraph("<b>Acceso y Login</b>", body_style),
            Paragraph("<code>/login</code>", body_style),
            Paragraph("Selector rápido de perfiles, autenticación JWT cifrada con HS256 y sello oficial NOM-004-SSA3 / NOM-024-SSA3.", body_style)
        ],
        [
            Paragraph("<b>Dashboard y Sala de Espera</b>", body_style),
            Paragraph("<code>/dashboard</code>", body_style),
            Paragraph("KPIs en tiempo real (consultas, recetas, pacientes), monitor de turnos con badges dinámicos ('En Espera', 'En Consulta', 'Atendido') y llamado con voz.", body_style)
        ],
        [
            Paragraph("<b>Expediente Clínico Digital</b>", body_style),
            Paragraph("<code>/expediente</code>", body_style),
            Paragraph("Tarjeta de paciente con <b>Alerta Crítica de Alergias</b> en rojo brillante, 5 tarjetas de signos vitales (T/A, Glucosa, Peso, SpO2, IMC automático) y timeline histórico de consultas.", body_style)
        ],
        [
            Paragraph("<b>Nueva Consulta y Receta</b>", body_style),
            Paragraph("<code>/consulta</code>", body_style),
            Paragraph("Buscador CIE-10 (J06.9, E11, etc.), prescripción de fármacos de farmacia, <b>Live Preview</b> de receta oficial idéntica al diseño vectorial de 300 DPI, descarga PDF nativa y WhatsApp.", body_style)
        ],
        [
            Paragraph("<b>Recepción y Agenda</b>", body_style),
            Paragraph("<code>/recepcion</code>", body_style),
            Paragraph("Alta rápida de pacientes en &lt;1 minuto con generador de folios SF-XXXXX, selector multimédico (Dr. Ricardo / Dra. Norma) y confirmación de citas por WhatsApp.", body_style)
        ],
        [
            Paragraph("<b>Farmacia y Dispensario</b>", body_style),
            Paragraph("<code>/farmacia</code>", body_style),
            Paragraph("Control de inventario, stock en tiempo real, búsqueda de medicamentos por principio activo y surtido de recetas emitidas en consulta.", body_style)
        ],
        [
            Paragraph("<b>Portal de Pacientes</b>", body_style),
            Paragraph("<code>/portal</code>", body_style),
            Paragraph("Autoservicio web en 3 pasos para agendar citas, tarifas configurables por la clínica y confirmación con geolocalización en Google Maps.", body_style)
        ],
    ]
    t_mod = Table(modules_data, colWidths=[110, 80, 310])
    t_mod.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_PRIMARY),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_mod)

    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Credenciales de Acceso Preconfiguradas:</b>", h2_style))

    cred_data = [
        [Paragraph("<b>Rol</b>", body_bold), Paragraph("<b>Usuario</b>", body_bold), Paragraph("<b>Contraseña</b>", body_bold), Paragraph("<b>Nivel de Privilegios</b>", body_bold)],
        [Paragraph("Médico General", body_style), Paragraph("<code>dr.ricardo</code>", body_style), Paragraph("<code>clinica2024</code>", body_style), Paragraph("Acceso médico total, diagnósticos, recetas.", body_style)],
        [Paragraph("Psicología Clínica", body_style), Paragraph("<code>dra.norma</code>", body_style), Paragraph("<code>clinica2024</code>", body_style), Paragraph("Notas psicoterapéuticas privadas de salud mental.", body_style)],
        [Paragraph("Recepción", body_style), Paragraph("<code>recepcion</code>", body_style), Paragraph("<code>recepcion2024</code>", body_style), Paragraph("Agenda, turnos y altas (sin acceso a notas clínicas).", body_style)],
        [Paragraph("Farmacia", body_style), Paragraph("<code>farmacia</code>", body_style), Paragraph("<code>farmacia2024</code>", body_style), Paragraph("Surtido de recetas e inventario de existencias.", body_style)],
    ]
    t_cred = Table(cred_data, colWidths=[110, 90, 100, 200])
    t_cred.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_CARD_BG),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cred)

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 7: SEGURIDAD, AUDITORÍA Y RESPALDO
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 7: SEGURIDAD, AUDITORÍA Y RESPALDO DE DATOS", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph("<b>1. Bitácora de Auditoría de Accesos (Audit Trail):</b>", h2_style))
    story.append(Paragraph(
        "Conforme a la <b>NOM-024-SSA3-2012</b>, el sistema cuenta con la tabla inmutable <code>access_logs</code>. "
        "Cada vez que un usuario abre un expediente, consulta información clínica o emite una receta, se registra:",
        body_style
    ))
    story.append(Paragraph("• Identificador del usuario, nombre completo y rol activo.", bullet_style))
    story.append(Paragraph("• Fecha y hora exacta (marca de tiempo ISO 8601).", bullet_style))
    story.append(Paragraph("• Acción ejecutada (ej. <code>LECTURA_EXPEDIENTE</code>, <code>EMISION_RECETA</code>, <code>SURTIDO_FARMACIA</code>).", bullet_style))
    story.append(Paragraph("• Identificador del paciente y dirección IP de origen.", bullet_style))

    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>2. Política de Respaldo de Datos (NOM-004-SSA3-2012):</b>", h2_style))
    story.append(Paragraph(
        "La norma sanitaria exige conservar los expedientes clínicos por un período mínimo de <b>5 años</b>. "
        "Toda la información se centraliza en el archivo único:",
        body_style
    ))
    story.append(Paragraph("backend/consultorio.db", code_style))

    story.append(Paragraph("<b>Procedimiento de Respaldo Manual:</b>", body_bold))
    story.append(Paragraph("Basta con copiar el archivo <code>consultorio.db</code> a una memoria USB o disco duro externo al finalizar la semana.", bullet_style))

    story.append(Paragraph("<b>Procedimiento de Respaldo Automatizado:</b>", body_bold))
    story.append(Paragraph("Se incluye el script <code>backup_database.sh</code> que comprime la base de datos con fecha y hora:", bullet_style))
    story.append(Paragraph("./backup_database.sh", code_style))
    story.append(Paragraph("Genera un archivo comprimido como <code>backups/backup_consultorio_20261129_120000.db.gz</code> y mantiene rotación automática de los últimos 30 días.", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # CAPÍTULO 8: RECETA MÉDICA OFICIAL
    # =========================================================================
    story.append(Paragraph("CAPÍTULO 8: RECETA MÉDICA OFICIAL SAGRADA FAMILIA (PÁGINA 9)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=8))

    story.append(Paragraph(
        "El módulo de recetas reproduce exactamente el diseño oficial de alta resolución (300 DPI) del Centro Médico Integral:",
        body_style
    ))
    story.append(Paragraph("• <b>Encabezado Institucional:</b> Logotipo 'SA+RADA FAMILIA', cruz en verde teal, datos de contacto de Coatepec.", bullet_style))
    story.append(Paragraph("• <b>Ficha Médica Dual:</b> Nombres, especialidades y cédulas profesionales del Dr. Ricardo Ramírez y Dra. Norma Cortina.", bullet_style))
    story.append(Paragraph("• <b>Cuerpo de Prescripción:</b> Símbolo tradicional ℞, tabla clara con Fármaco, Dosis, Frecuencia y Duración.", bullet_style))
    story.append(Paragraph("• <b>Advertencia Dietética en Azul Oficial:</b> Cuadro distintivo de alimentos no recomendados durante el tratamiento.", bullet_style))
    story.append(Paragraph("• <b>Pie de Receta Oficial:</b> Dirección completa: <i>Calle Juan de Dios Peza #531, Col: Manantiales, Coatepec, Ver.</i>", bullet_style))
    story.append(Paragraph("• <b>Talonario en Blanco Disponible:</b> Endpoint para imprimir talonarios físicos en blanco con el membrete institucional en PDF vectorial (<code>/api/prescriptions/template/blank-pdf</code>).", bullet_style))

    story.append(Spacer(1, 25))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=0, spaceAfter=10))
    story.append(Paragraph("<b>Sagrada Familia • Centro Médico Integral</b> — Documento Oficial Generado con ReportLab v5.1", meta_cover))

    # Construir documento PDF con NumberedCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
    return filename

if __name__ == "__main__":
    out_pdf = build_documentation_pdf("Documentacion_Sistema_Clinico_Sagrada_Familia.pdf")
    print(f"PDF generado exitosamente: {out_pdf}")
