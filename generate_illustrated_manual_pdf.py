#!/usr/bin/env python3
"""
Generador del Manual de Usuario Ilustrado con Pantallas - Sagrada Familia
Centro Médico Integral • Coatepec, Veracruz
"""

import os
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
    Image,
)
from reportlab.pdfgen import canvas

class IllustratedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(IllustratedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(IllustratedCanvas, self).showPage()
        super(IllustratedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            return  # Sin encabezado en la portada

        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#008080"))
        self.drawString(45, letter[1] - 32, "SAGRADA FAMILIA • CENTRO MÉDICO INTEGRAL")

        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawRightString(letter[0] - 45, letter[1] - 32, "Manual de Usuario Ilustrado con Pantallas")

        self.setStrokeColor(colors.HexColor("#008080"))
        self.setLineWidth(1)
        self.line(45, letter[1] - 36, letter[0] - 45, letter[1] - 36)

        # Pie de página
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.8)
        self.line(45, 40, letter[0] - 45, 40)

        self.drawString(45, 28, "Guía Operativa Paso a Paso | Coatepec, Veracruz | Tel: 2281294511 / 2281503007")
        page_text = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(letter[0] - 45, 28, page_text)

        self.restoreState()


def build_illustrated_manual_pdf(filename="Manual_Usuario_Ilustrado_Sagrada_Familia.pdf"):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=45,
        rightMargin=45,
        topMargin=45,
        bottomMargin=45,
    )

    styles = getSampleStyleSheet()

    C_PRIMARY = colors.HexColor("#008080")       # Teal institucional
    C_SECONDARY = colors.HexColor("#0e7490")     # Cyan oscuro
    C_DARK = colors.HexColor("#0f172a")          # Slate oscuro
    C_MUTED = colors.HexColor("#475569")         # Slate neutro
    C_CARD_BG = colors.HexColor("#f8fafc")       # Gris claro tarjetas
    C_BORDER = colors.HexColor("#cbd5e1")        # Bordes
    C_ACCENT_BLUE = colors.HexColor("#1d4ed8")   # Azul énfasis
    C_ALERT_RED = colors.HexColor("#dc2626")     # Rojo alerta

    title_cover = ParagraphStyle(
        "CoverTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=27,
        textColor=C_PRIMARY,
        alignment=1,
    )

    subtitle_cover = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=C_DARK,
        alignment=1,
    )

    meta_cover = ParagraphStyle(
        "CoverMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=C_MUTED,
        alignment=1,
    )

    h1_style = ParagraphStyle(
        "Header1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=C_PRIMARY,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True,
    )

    h2_style = ParagraphStyle(
        "Header2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=C_SECONDARY,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=C_DARK,
        spaceAfter=4,
    )

    body_bold = ParagraphStyle(
        "BodyBold",
        parent=body_style,
        fontName="Helvetica-Bold",
    )

    bullet_style = ParagraphStyle(
        "BulletItem",
        parent=body_style,
        leftIndent=12,
        bulletIndent=4,
        spaceAfter=2.5,
    )

    callout_box = ParagraphStyle(
        "CalloutBox",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor("#1e3a8a"),
        backColor=colors.HexColor("#eff6ff"),
        borderColor=colors.HexColor("#bfdbfe"),
        borderWidth=0.8,
        borderPadding=6,
        spaceBefore=3,
        spaceAfter=4,
    )

    caption_style = ParagraphStyle(
        "Caption",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#64748b"),
        alignment=1,
        spaceAfter=6,
    )

    story = []

    # =========================================================================
    # PORTADA
    # =========================================================================
    story.append(Spacer(1, 30))

    emblem_data = [
        [Paragraph("<font color='#008080' size='34'><b>SA+RADA FAMILIA</b></font>", ParagraphStyle("E1", alignment=1))],
        [Paragraph("<font color='#0e7490' size='13'><b>CENTRO MÉDICO INTEGRAL</b></font>", ParagraphStyle("E2", alignment=1))],
        [Paragraph("<font color='#64748b' size='9'>COATEPEC, VERACRUZ</font>", ParagraphStyle("E3", alignment=1))]
    ]
    t_emblem = Table(emblem_data, colWidths=[520])
    t_emblem.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
        ('TOPPADDING', (0,0), (-1,-1), 1),
    ]))
    story.append(t_emblem)

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="80%", thickness=2, color=C_PRIMARY, spaceBefore=0, spaceAfter=18))

    story.append(Paragraph("MANUAL DE USUARIO ILUSTRADO", title_cover))
    story.append(Spacer(1, 6))
    story.append(Paragraph("GUÍA VISUAL PASO A PASO CON CAPTURAS DE PANTALLA", subtitle_cover))
    story.append(Spacer(1, 4))
    story.append(Paragraph("Aprende a navegar, consultar expedientes, emitir recetas oficiales,<br/>agendar citas, surtir farmacia y operar el sistema localmente en tablets y computadoras.", meta_cover))

    story.append(Spacer(1, 25))

    # Tarjeta de Datos de la Portada
    info_table_data = [
        [Paragraph("<b>Destinatarios:</b>", body_style), Paragraph("Médicos Generales, Psicólogos, Personal de Recepción, Farmacia y Dirección.", body_style)],
        [Paragraph("<b>Clínica:</b>", body_style), Paragraph("Sagrada Familia • Centro Médico Integral (Juan de Dios Peza #531, Coatepec, Ver.)", body_style)],
        [Paragraph("<b>Responsables Médicos:</b>", body_style), Paragraph("• Dr. Ricardo Ramírez García (Médico General / Céd. 8492011)<br/>• Dra. Norma Angelina Cortina García (Psicóloga Clínica / Céd. 9572023)", body_style)],
        [Paragraph("<b>Normativas Sanitarias:</b>", body_style), Paragraph("Cumplimiento con NOM-004-SSA3-2012 (Expediente) y NOM-024-SSA3-2012 (Sistemas de Salud)", body_style)],
        [Paragraph("<b>Versión de la Guía:</b>", body_style), Paragraph("Versión 2.1 Ilustrada — Noviembre 2026", body_style)],
    ]
    t_info = Table(info_table_data, colWidths=[130, 370])
    t_info.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), C_CARD_BG),
        ('BOX', (0,0), (-1,-1), 1, C_BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.5, C_BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_info)

    story.append(Spacer(1, 25))

    # Miniatura en Portada (Receta o Login)
    if os.path.exists("docs/screenshots/01_login.png"):
        img_cover = Image("docs/screenshots/01_login.png", width=380, height=210)
        story.append(KeepTogether([
            img_cover,
            Paragraph("<i>Pantalla de Acceso Institucional al Sistema Clínico</i>", caption_style)
        ]))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 1: ACCESO Y CONTROL DE SESIÓN
    # =========================================================================
    story.append(Paragraph("1. ACCESO AL SISTEMA Y SELECTOR DE ROLES (/login)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "El acceso al sistema está protegido bajo la norma <b>NOM-024-SSA3</b>. Cada integrante del personal "
        "médico y administrativo cuenta con credenciales personalizadas con permisos restringidos según su función.",
        body_style
    ))

    if os.path.exists("docs/screenshots/01_login.png"):
        img1 = Image("docs/screenshots/01_login.png", width=460, height=220)
        story.append(img1)
        story.append(Paragraph("<b>Figura 1:</b> Pantalla de Inicio de Sesión con Selector Rápido de Perfiles y Sello de Certificación NOM.", caption_style))

    story.append(Paragraph("<b>Paso a Paso para Iniciar Sesión:</b>", h2_style))
    story.append(Paragraph("1. <b>Selección Rápida de Perfil:</b> En la parte inferior se encuentran 4 botones de acceso directo: <i>Dr. Ricardo (Médico General)</i>, <i>Dra. Norma (Psicología)</i>, <i>Recepción</i> y <i>Farmacia</i>. Al presionar uno, el sistema llena automáticamente el usuario correspondiente.", bullet_style))
    story.append(Paragraph("2. <b>Ingreso Manual:</b> Puede teclear directamente su usuario y contraseña en los campos de texto.", bullet_style))
    story.append(Paragraph("3. <b>Botón 'Iniciar Sesión':</b> Presione el botón verde teal para acceder al sistema.", bullet_style))
    story.append(Paragraph("4. <b>Primer Acceso Obligatorio:</b> Al iniciar sesión por primera vez con su contraseña provisional, el sistema abrirá automáticamente una ventana modal obligatoria requiriendo definir una nueva contraseña personalizada de al menos 6 caracteres para proteger el secreto médico y la confidencialidad.", bullet_style))
    story.append(Paragraph("5. <b>Seguridad por Inactividad (NOM-024):</b> Si deja el equipo sin usar durante 15 minutos, la sesión se bloqueará automáticamente solicitando su clave para proteger los datos médicos de los pacientes.", bullet_style))

    story.append(Paragraph(
        "<b>Tip Operativo:</b> Para acceder desde tablets o celulares en el consultorio, abra Google Chrome o Safari e ingrese la dirección IP que aparece en la computadora del consultorio (ej. <code>http://192.168.1.50:8000</code>).",
        callout_box
    ))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 2: DASHBOARD Y SALA DE ESPERA
    # =========================================================================
    story.append(Paragraph("2. DASHBOARD Y MONITOR DE SALA DE ESPERA (/dashboard)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "El Dashboard es el centro de control del consultorio. Ofrece métricas en tiempo real y el monitor interactivo "
        "para llamar a los pacientes que están aguardando su turno en la sala de espera.",
        body_style
    ))

    if os.path.exists("docs/screenshots/02_dashboard.png"):
        img2 = Image("docs/screenshots/02_dashboard.png", width=460, height=225)
        story.append(img2)
        story.append(Paragraph("<b>Figura 2:</b> Panel Principal con KPIs Clínicos, Monitor de Sala de Espera y Llamador por Voz.", caption_style))

    story.append(Paragraph("<b>Funcionalidades Principales del Panel:</b>", h2_style))
    story.append(Paragraph("• <b>Tarjetas de KPIs:</b> Muestra consultas del día, total de pacientes registrados, recetas emitidas y recetas surtidas.", bullet_style))
    story.append(Paragraph("• <b>Monitor de Sala de Espera:</b> Lista de pacientes esperando atención con su médico asignado y tiempo de espera.", bullet_style))
    story.append(Paragraph("• <b>Badges de Estado de Turno:</b>", bullet_style))
    story.append(Paragraph("   - <font color='#b45309'><b>[En Espera]</b></font>: Paciente registrado en recepción esperando su turno.", bullet_style))
    story.append(Paragraph("   - <font color='#0284c7'><b>[En Consulta]</b></font>: Paciente dentro del consultorio siendo atendido.", bullet_style))
    story.append(Paragraph("   - <font color='#16a34a'><b>[Atendido]</b></font>: Consulta finalizada y receta emitida.", bullet_style))
    story.append(Paragraph("• <b>Botón 'Llamar a Consulta' (con Voz):</b> Al presionar este botón, el sistema anuncia por los altavoces de la computadora: <i>'Paciente Juan Pérez, favor de pasar al consultorio con el Dr. Ricardo Ramírez'</i> y cambia el estado automáticamente a 'En Consulta'.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 3: EXPEDIENTE CLÍNICO DIGITAL
    # =========================================================================
    story.append(Paragraph("3. EXPEDIENTE CLÍNICO DIGITAL E HISTORIAL (/expediente)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "El módulo de expediente clínico cumple estrictamente con la <b>NOM-004-SSA3-2012</b>. Centraliza "
        "la ficha de identificación del paciente, antecedentes, alertas de alergias críticas y signos vitales históricos.",
        body_style
    ))

    if os.path.exists("docs/screenshots/03_expediente.png"):
        img3 = Image("docs/screenshots/03_expediente.png", width=460, height=225)
        story.append(img3)
        story.append(Paragraph("<b>Figura 3:</b> Expediente Digital con Cintillo Rojo de Alergia Crítica a Penicilina y Tarjetas de Signos Vitales.", caption_style))

    story.append(Paragraph("<b>Elementos Clave del Expediente:</b>", h2_style))
    story.append(Paragraph("1. <b>Búsqueda Rápida:</b> Permite buscar pacientes en tiempo real tecleando su nombre, apellidos o número de folio oficial (ej. <code>SF-10491</code>).", bullet_style))
    story.append(Paragraph("2. <b>Cintillo Crítico de Alergias (Alerta Roja):</b> Destacado en color rojo de alta visibilidad para prevenir shock anafiláctico (ej. <i>'ALERTA MÉDICA: ALÉRGICO A PENICILINA'</i>).", bullet_style))
    story.append(Paragraph("3. <b>Monitor de Signos Vitales Evolutivos:</b> Cinco tarjetas métricas que registran y grafican:", bullet_style))
    story.append(Paragraph("   • Tensión Arterial (mmHg), Glucosa Capilar (mg/dL), Peso Corporal (kg), Saturación SpO2 (%).", bullet_style))
    story.append(Paragraph("   • <b>Cálculo automático de IMC:</b> Determina el Índice de Masa Corporal y clasifica de inmediato el estado nutricional (Normal, Sobrepeso, Obesidad).", bullet_style))
    story.append(Paragraph("4. <b>Línea de Tiempo (Timeline):</b> Historial cronológico de consultas previas con fecha, diagnóstico CIE-10 y médico que lo atendió.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 4: NUEVA CONSULTA Y RECETA OFICIAL
    # =========================================================================
    story.append(Paragraph("4. NUEVA CONSULTA Y EMISIÓN DE RECETA MÉDICA (/consulta)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "Diseñado en formato de pantalla dual: a la izquierda el formulario clínico del médico y a la derecha "
        "la <b>Previsualización en Vivo (Live Preview)</b> de la receta oficial idéntica al diseño impreso.",
        body_style
    ))

    if os.path.exists("docs/screenshots/04_consulta.png"):
        img4 = Image("docs/screenshots/04_consulta.png", width=460, height=225)
        story.append(img4)
        story.append(Paragraph("<b>Figura 4:</b> Módulo de Consulta Médica con Autocompletado CIE-10 y Previsualización de Receta Sagrada Familia.", caption_style))

    story.append(Paragraph("<b>Paso a Paso para Emitir una Consulta:</b>", h2_style))
    story.append(Paragraph("1. <b>Seleccionar Paciente:</b> Elija el paciente de la lista o ingrese desde el expediente.", bullet_style))
    story.append(Paragraph("2. <b>Motivo de Consulta y Nota SOAP:</b> Redacte el padecimiento actual y la exploración física.", bullet_style))
    story.append(Paragraph("3. <b>Diagnóstico CIE-10 con Búsqueda Inteligente:</b> Al teclear (ej. <i>'infección'</i> o <i>'J06.9'</i>), el sistema sugiere diagnósticos estándar oficiales.", bullet_style))
    story.append(Paragraph("4. <b>Prescripción de Medicamentos:</b> Seleccione fármacos del catálogo de la farmacia del consultorio, especifique dosis, frecuencia y duración (ej. <i>'1 tableta cada 8 horas por 5 días'</i>).", bullet_style))
    story.append(Paragraph("5. <b>Live Preview en Tiempo Real:</b> Conforme escribe, la receta del lado derecho se actualiza instantáneamente con el logotipo, cédulas de Coatepec y advertencias de alimentos.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 5: FORMATO DE RECETA OFICIAL (300 DPI)
    # =========================================================================
    story.append(Paragraph("5. RECETA MÉDICA OFICIAL SAGRADA FAMILIA (ALTA DEFINICIÓN)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "La receta emitida cumple con todas las disposiciones de COFEPRIS y de la Secretaría de Salud. "
        "Se genera tanto en PDF vectorial descargable como en HTML optimizado para imprimir con 1 solo clic.",
        body_style
    ))

    if os.path.exists("docs/screenshots/05_receta_oficial.png"):
        img5 = Image("docs/screenshots/05_receta_oficial.png", width=460, height=230)
        story.append(img5)
        story.append(Paragraph("<b>Figura 5:</b> Receta Médica Oficial Formato 300 DPI con Advertencia Dietética Azul y Dirección de Coatepec.", caption_style))

    story.append(Paragraph("<b>Canales de Entrega al Paciente:</b>", h2_style))
    story.append(Paragraph("• 🖨️ <b>Impresión Física en 1 Clic:</b> Presione el botón <i>'Imprimir Receta'</i> para enviar directo a la impresora de media carta o carta.", bullet_style))
    story.append(Paragraph("• 📄 <b>Descargar en PDF Nativo:</b> Descarga directa del archivo PDF generado con ReportLab para archivar digitalmente.", bullet_style))
    story.append(Paragraph("• 💬 <b>Enviar por WhatsApp Oficial:</b> Al presionar el botón verde de WhatsApp, se abre una conversación con el paciente enviándole el resumen de su receta y el enlace a la clínica en Google Maps.", bullet_style))
    story.append(Paragraph("• 📝 <b>Talonario en Blanco:</b> La clínica puede generar talonarios en blanco membretados para cuando los doctores requieran receta manual física.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 6: RECEPCIÓN Y AGENDA MULTIMÉDICO
    # =========================================================================
    story.append(Paragraph("6. RECEPCIÓN, AGENDA Y ALTA DE PACIENTES (/recepcion)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "Módulo diseñado para la recepcionista. Permite dar de alta nuevos pacientes en menos de 1 minuto, "
        "gestionar las citas de ambos consultorios y enviar confirmaciones automáticas.",
        body_style
    ))

    if os.path.exists("docs/screenshots/06_recepcion.png"):
        img6 = Image("docs/screenshots/06_recepcion.png", width=460, height=225)
        story.append(img6)
        story.append(Paragraph("<b>Figura 6:</b> Módulo de Recepción: Alta Rápida de Pacientes y Agenda Multimédico (Dr. Ricardo / Dra. Norma).", caption_style))

    story.append(Paragraph("<b>Operaciones Clave de Recepción:</b>", h2_style))
    story.append(Paragraph("1. <b>Alta Exprés de Paciente:</b> Capture Nombre, Fecha de Nacimiento, Teléfono y Alergias (mediante selector de chips interactivo). El sistema genera automáticamente el folio consecutivo (ej. <code>SF-10492</code>).", bullet_style))
    story.append(Paragraph("2. <b>Agendar Cita Médica:</b> Seleccione si la cita es para <i>Dr. Ricardo Ramírez (Medicina General)</i> o <i>Dra. Norma Cortina (Psicología)</i>, asigne fecha y horario disponible.", bullet_style))
    story.append(Paragraph("3. <b>Configuración de Tarifas:</b> Mediante el botón <i>'⚙️ Configurar Tarifas'</i>, el administrador o recepcionista puede actualizar libremente el precio de consulta de cada especialista y decidir si se muestra o se oculta en el portal web.", bullet_style))
    story.append(Paragraph("4. <b>Confirmación por WhatsApp:</b> Genera un mensaje automático con formato institucional, fecha, hora, dirección completa de Coatepec y ubicación en Google Maps.", bullet_style))
    story.append(Paragraph("5. <b>Privacidad del Personal (RBAC):</b> El usuario de recepción NO tiene acceso a las notas clínicas privadas ni a los diagnósticos detallados, salvaguardando la confidencialidad médica.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 7: FARMACIA Y DISPENSARIO
    # =========================================================================
    story.append(Paragraph("7. FARMACIA Y SURTIDO DE RECETAS (/farmacia)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "Control de inventario en tiempo real del dispensario de la clínica y vinculación directa "
        "con las recetas emitidas en consulta.",
        body_style
    ))

    if os.path.exists("docs/screenshots/07_farmacia.png"):
        img7 = Image("docs/screenshots/07_farmacia.png", width=460, height=225)
        story.append(img7)
        story.append(Paragraph("<b>Figura 7:</b> Catálogo de Existencias en Farmacia, Búsqueda de Fármacos y Surtido de Recetas.", caption_style))

    story.append(Paragraph("<b>Flujo de Surtido en Farmacia:</b>", h2_style))
    story.append(Paragraph("• <b>Búsqueda de Receta:</b> El encargado de farmacia busca el folio de la receta o nombre del paciente.", bullet_style))
    story.append(Paragraph("• <b>Visualización de Fármacos Prescritos:</b> Aparece la lista exacta con dosis y cantidad prescrita por el médico.", bullet_style))
    story.append(Paragraph("• <b>Surtido en 1 Clic:</b> Al presionar <i>'Surtir Medicamentos'</i>, el sistema descuenta automáticamente las unidades del inventario local.", bullet_style))
    story.append(Paragraph("• <b>Alerta de Desabasto:</b> Si el stock de un medicamento llega a menos de 5 unidades, el sistema marca el producto con alerta preventiva.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # CAPÍTULO 8: PORTAL DE PACIENTES Y RESERVAS
    # =========================================================================
    story.append(Paragraph("8. PORTAL DE AUTOSERVICIO DE PACIENTES (/portal-pacientes)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph(
        "Módulo público para que los pacientes puedan consultar información de los médicos "
        "y agendar sus citas de manera intuitiva en 3 sencillos pasos.",
        body_style
    ))

    if os.path.exists("docs/screenshots/08_portal.png"):
        img8 = Image("docs/screenshots/08_portal.png", width=460, height=225)
        story.append(img8)
        story.append(Paragraph("<b>Figura 8:</b> Portal Web de Pacientes en 3 Pasos con Selección de Médico, Tarifas y Confirmación WhatsApp.", caption_style))

    story.append(Paragraph("<b>Experiencia del Paciente en 3 Pasos:</b>", h2_style))
    story.append(Paragraph("1. <b>Paso 1: Selección de Médico y Especialidad:</b> El paciente elige entre Medicina General con el Dr. Ricardo o Psicología Clínica con la Dra. Norma (con tarifa configurable por la clínica).", bullet_style))
    story.append(Paragraph("2. <b>Paso 2: Selección de Fecha y Turno:</b> El sistema calcula automáticamente los horarios que no se empalman con otras citas.", bullet_style))
    story.append(Paragraph("3. <b>Paso 3: Confirmación de Cita:</b> El paciente ingresa su nombre y WhatsApp. Al confirmar, recibe al instante su mensaje con los detalles de la consulta y el mapa de la clínica en Coatepec.", bullet_style))

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1, color=C_PRIMARY, spaceBefore=0, spaceAfter=8))
    story.append(Paragraph("<b>Centro Médico Integral Sagrada Familia</b> — Sistema Clínico y Expediente Electrónico v2.1", meta_cover))

    doc.build(story, canvasmaker=IllustratedCanvas)
    return filename


if __name__ == "__main__":
    out_pdf = build_illustrated_manual_pdf("Manual_Usuario_Ilustrado_Sagrada_Familia.pdf")
    print(f"Manual Ilustrado generado exitosamente: {out_pdf}")
