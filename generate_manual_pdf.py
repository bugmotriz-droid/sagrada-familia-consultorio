#!/usr/bin/env python3
"""
Generador de Manual de Instalación Rápida en PDF - Centro Médico Sagrada Familia
Para personal del consultorio: Windows, Tablets y Celulares
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    HRFlowable,
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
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
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#008080"))
        self.drawString(54, letter[1] - 36, "SAGRADA FAMILIA • CENTRO MÉDICO INTEGRAL")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawRightString(letter[0] - 54, letter[1] - 36, "Manual de Instalación y Conexión Local")
        self.setStrokeColor(colors.HexColor("#008080"))
        self.setLineWidth(1)
        self.line(54, letter[1] - 40, letter[0] - 54, letter[1] - 40)

        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.8)
        self.line(54, 45, letter[0] - 54, 45)
        self.drawString(54, 32, "Clínica Sagrada Familia | Coatepec, Veracruz | Tel: 2281294511 / 2281503007")
        page_text = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(letter[0] - 54, 32, page_text)
        self.restoreState()


def build_manual_pdf(filename="Manual_Instalacion_Local_Sagrada_Familia.pdf"):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )

    styles = getSampleStyleSheet()

    C_PRIMARY = colors.HexColor("#008080")
    C_SECONDARY = colors.HexColor("#0e7490")
    C_DARK = colors.HexColor("#0f172a")
    C_MUTED = colors.HexColor("#475569")
    C_CARD_BG = colors.HexColor("#f8fafc")
    C_BORDER = colors.HexColor("#cbd5e1")

    h1_style = ParagraphStyle(
        "Header1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=C_PRIMARY,
        spaceBefore=10,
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
        spaceBefore=8,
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
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#047857"),
        backColor=colors.HexColor("#f0fdf4"),
        borderColor=colors.HexColor("#bbf7d0"),
        borderWidth=0.5,
        borderPadding=5,
        spaceBefore=3,
        spaceAfter=5,
    )

    story = []

    story.append(Paragraph("GUÍA RÁPIDA DE INSTALACIÓN Y PUESTA EN MARCHA LOCAL", h1_style))
    story.append(Paragraph("<b>Centro Médico Integral Sagrada Familia — Coatepec, Veracruz</b>", ParagraphStyle("Sub", parent=body_style, textColor=C_SECONDARY, fontSize=10)))
    story.append(HRFlowable(width="100%", thickness=1.5, color=C_PRIMARY, spaceBefore=4, spaceAfter=10))

    story.append(Paragraph(
        "Esta guía permite al personal de la clínica instalar y operar el <b>Sistema Clínico y Expediente Electrónico</b> "
        "en la computadora principal del consultorio (Windows) y conectar <b>Tablets y Celulares</b> a través del Wi-Fi "
        "de manera <b>100% autónoma y offline</b> (sin internet).",
        body_style
    ))

    # ==========================
    # SECCIÓN 1: COMPUTADORA WINDOWS
    # ==========================
    story.append(Paragraph("1. COMPUTADORA PRINCIPAL DE LA CLÍNICA (WINDOWS)", h2_style))
    
    steps_win = [
        [
            Paragraph("<b>Paso</b>", body_bold),
            Paragraph("<b>Acción a Realizar</b>", body_bold),
            Paragraph("<b>Resultado Esperado</b>", body_bold),
        ],
        [
            Paragraph("<b>Paso 1: Instalación inicial (.EXE o 1 Clic)</b>", body_style),
            Paragraph("Ejecute el asistente <code>Setup_Sagrada_Familia.exe</code> (o <code>instalar_windows.bat</code>)", body_style),
            Paragraph("Asistente guiado de instalación. Configura dependencias, inicializa la BD clínica y crea el acceso directo oficial.", body_style),
        ],
        [
            Paragraph("<b>Paso 2: Iniciar la clínica cada mañana</b>", body_style),
            Paragraph("Haga doble clic en el icono del Escritorio:<br/><b>'Sagrada Familia - Clinica'</b><br/>(o en <code>iniciar_sistema.bat</code>)", body_style),
            Paragraph("Abre el sistema en <code>http://localhost:8000</code> y muestra la IP del consultorio para las tablets.", body_style),
        ],
        [
            Paragraph("<b>Paso 3: Detener al terminar el día</b>", body_style),
            Paragraph("Presione cualquier tecla en la ventana o ejecute:<br/><code>detener_sistema.bat</code>", body_style),
            Paragraph("Detiene el servidor y protege la base de datos de forma limpia.", body_style),
        ],
    ]
    t_win = Table(steps_win, colWidths=[120, 160, 220])
    t_win.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_PRIMARY),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_win)

    story.append(Spacer(1, 10))

    # ==========================
    # SECCIÓN 2: TABLETS Y CELULARES
    # ==========================
    story.append(Paragraph("2. TABLETS Y CELULARES EN EL CONSULTORIO (WI-FI LOCAL)", h2_style))
    story.append(Paragraph(
        "Cualquier tablet (Samsung Galaxy Tab, Lenovo, iPad) o smartphone conectado a la misma red Wi-Fi "
        "puede usarse como terminal médica para consulta, sala de espera o farmacia.",
        body_style
    ))

    story.append(Paragraph("<b>MÉTODO PWA (Instantáneo — Sin cables ni descargas complejas):</b>", body_bold))
    story.append(Paragraph("1. Conecte la tablet a la red Wi-Fi de la clínica.", bullet_style))
    story.append(Paragraph("2. Abra <b>Google Chrome</b> (en Android) o <b>Safari</b> (en iPad).", bullet_style))
    story.append(Paragraph("3. Ingrese la dirección IP que muestra la pantalla de la computadora principal (ej. <code>http://192.168.1.50:8000</code>).", bullet_style))
    story.append(Paragraph("4. <b>En Android:</b> Presione el botón <i>'Instalar aplicación'</i> o toque el menú de 3 puntos (<code>⋮</code>) y elija <i>'Agregar a pantalla principal'</i>.", bullet_style))
    story.append(Paragraph("5. <b>En iPad / iPhone:</b> Toque el botón <i>Compartir</i> y seleccione <i>'Agregar a pantalla de inicio'</i>.", bullet_style))
    story.append(Paragraph("6. <b>Listo:</b> La aplicación se ejecuta en pantalla completa como una App nativa con el logo de Sagrada Familia.", bullet_style))

    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>MÉTODO APK NATIVO (Para instalación de archivo .apk en Android):</b>", body_bold))
    story.append(Paragraph("• Se incluye el script <code>./mobile/construir_apk.sh</code> que compila el APK nativo en <code>frontend/android/app/build/outputs/apk/debug/app-debug.apk</code>.", bullet_style))

    story.append(Spacer(1, 10))

    # ==========================
    # SECCIÓN 3: PERFILES Y ACCESOS
    # ==========================
    story.append(Paragraph("3. PERFILES DE ACCESO RÁPIDO", h2_style))

    cred_data = [
        [Paragraph("<b>Rol</b>", body_bold), Paragraph("<b>Usuario</b>", body_bold), Paragraph("<b>Contraseña</b>", body_bold), Paragraph("<b>Funciones Principales</b>", body_bold)],
        [Paragraph("Médico General", body_style), Paragraph("<code>dr.ricardo</code>", body_style), Paragraph("<code>clinica2024</code>", body_style), Paragraph("Consulta, CIE-10, emisión de recetas, signos vitales.", body_style)],
        [Paragraph("Psicología", body_style), Paragraph("<code>dra.norma</code>", body_style), Paragraph("<code>clinica2024</code>", body_style), Paragraph("Expediente psicoterapéutico confidencial.", body_style)],
        [Paragraph("Recepción", body_style), Paragraph("<code>recepcion</code>", body_style), Paragraph("<code>recepcion2024</code>", body_style), Paragraph("Monitor de turnos, agenda de citas, alta de pacientes.", body_style)],
        [Paragraph("Farmacia", body_style), Paragraph("<code>farmacia</code>", body_style), Paragraph("<code>farmacia2024</code>", body_style), Paragraph("Surtido de recetas y control de stock de medicamentos.", body_style)],
    ]
    t_cred = Table(cred_data, colWidths=[100, 90, 100, 210])
    t_cred.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), C_CARD_BG),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cred)

    story.append(Spacer(1, 10))

    # ==========================
    # SECCIÓN 4: RESPALDO DE DATOS
    # ==========================
    story.append(Paragraph("4. RESPALDO Y PROTECCIÓN DE DATOS (NOM-004-SSA3)", h2_style))
    story.append(Paragraph(
        "Toda la información médica se guarda en el archivo <code>backend/consultorio.db</code>. "
        "Para respaldar, simplemente copie ese archivo a una memoria USB cada semana, o ejecute <code>./backup_database.sh</code> "
        "para generar copias automáticas comprimidas en la carpeta <code>backups/</code>.",
        body_style
    ))

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=0, spaceAfter=8))
    story.append(Paragraph("<i>Sagrada Familia • Centro Médico Integral — Coatepec, Veracruz</i>", ParagraphStyle("F", parent=body_style, alignment=1, fontSize=8, textColor=C_MUTED)))

    doc.build(story, canvasmaker=NumberedCanvas)
    return filename

if __name__ == "__main__":
    out_pdf = build_manual_pdf("Manual_Instalacion_Local_Sagrada_Familia.pdf")
    print(f"Manual PDF generado exitosamente: {out_pdf}")
