import io
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_watermark()
            super().showPage()
        super().save()

    def draw_watermark(self):
        self.saveState()
        self.setFont("Helvetica-Bold", 40)
        self.setFillColor(colors.Color(0, 0.5, 0.5, alpha=0.04))
        self.translate(300, 420)
        self.rotate(30)
        self.drawCentredString(0, 0, "SAGRADA FAMILIA")
        self.drawCentredString(0, -40, "CENTRO MÉDICO INTEGRAL")
        self.restoreState()

def generate_prescription_pdf(prescription_data: dict, is_blank: bool = False) -> io.BytesIO:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=28,
        bottomMargin=28
    )

    styles = getSampleStyleSheet()
    
    brand_title_style = ParagraphStyle(
        'BrandTitle',
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=22,
        textColor=colors.HexColor('#0e7490')
    )

    brand_sub_style = ParagraphStyle(
        'BrandSub',
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=12,
        textColor=colors.HexColor('#d97706')
    )

    doc_name_style = ParagraphStyle(
        'DocName',
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=13,
        alignment=1, # Center
        textColor=colors.HexColor('#0f172a')
    )

    doc_spec_style = ParagraphStyle(
        'DocSpec',
        fontName='Helvetica',
        fontSize=8.5,
        leading=10,
        alignment=1,
        textColor=colors.HexColor('#008080')
    )

    story = []

    # 1. Banner Oficial Extraído de la Receta Real
    banner_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frontend", "src", "assets", "banner_receta_real.png")
    if os.path.exists(banner_file):
        story.append(RLImage(banner_file, width=540, height=110))
        story.append(Spacer(1, 4))
    else:
        # Fallback tipográfico institucional
        header_left = [
            Paragraph("<b>SA+RADA FAMILIA</b>", brand_title_style),
            Paragraph("CENTRO MÉDICO INTEGRAL", brand_sub_style),
            Paragraph(f"<font size=8 color='#64748b'>Folio: <b>{prescription_data.get('folio_receta', 'SF-REC-BLANCO')}</b> | Coatepec, Ver.</font>", styles['Normal'])
        ]
        header_right = [
            Paragraph("<font size=7.5 color='#0284c7'><b>[ MEDICINA GENERAL ]</b></font> &nbsp; <font size=7.5 color='#be185d'><b>[ PSICOLOGÍA CLÍNICA ]</b></font>", ParagraphStyle('HRPill', alignment=2)),
            Paragraph("<font size=7.5 color='#047857'><b>[ ANÁLISIS CLÍNICOS ]</b></font> &nbsp; <font size=7.5 color='#c2410c'><b>[ FARMACIA INTEGRAL ]</b></font>", ParagraphStyle('HRPill2', alignment=2))
        ]
        header_table = Table([[header_left, header_right]], colWidths=[300, 240])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 10))

    # 2. Bloque de Médicos Responsables
    docs_block = [
        Paragraph("Dr. Ricardo Ramírez García", doc_name_style),
        Paragraph("MÉDICO GENERAL Y NATURISTA &bull; Céd. Prof. 8492011", doc_spec_style),
        Spacer(1, 3),
        Paragraph("Dra. Norma Angelina Cortina García", doc_name_style),
        Paragraph("PSICÓLOGA CLÍNICA &bull; Céd. Prof. 9572023", doc_spec_style),
    ]
    docs_table = Table([[docs_block]], colWidths=[540])
    docs_table.setStyle(TableStyle([
        ('LINEBEFORE', (0,0), (-1,-1), 1, colors.HexColor('#008080')),
        ('LINEAFTER', (0,0), (-1,-1), 1, colors.HexColor('#008080')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
    ]))
    story.append(docs_table)
    story.append(Spacer(1, 10))

    # 3. Ficha de Datos del Paciente
    if not is_blank:
        p_name = prescription_data.get('nombre_completo', '')
        p_folio = prescription_data.get('folio', '')
        p_fecha = prescription_data.get('fecha', '')
        p_edad = f"{prescription_data.get('edad', '')} años"
        p_sexo = prescription_data.get('sexo', '')
        p_alergia = prescription_data.get('alergias', 'Negadas')
        p_dx = f"{prescription_data.get('diagnostico_cie10_codigo', '')} - {prescription_data.get('diagnostico_cie10_desc', '')}" if prescription_data.get('diagnostico_cie10_codigo') else '-'
    else:
        p_name = "________________________________________________"
        p_folio = "________"
        p_fecha = "___ / ___ / 2026"
        p_edad = "____"
        p_sexo = "M / F"
        p_alergia = "____________________"
        p_dx = "________________________________________________"

    patient_info_data = [
        [
            Paragraph(f"<font size=8.5 color='#475569'><b>PACIENTE:</b></font> <font size=9.5 color='#0f172a'><b>{p_name}</b></font>", styles['Normal']),
            Paragraph(f"<font size=8.5 color='#475569'><b>FOLIO:</b></font> <font size=9 color='#008080'><b>{p_folio}</b></font>", styles['Normal']),
            Paragraph(f"<font size=8.5 color='#475569'><b>FECHA:</b></font> <font size=9>{p_fecha}</font>", styles['Normal']),
        ],
        [
            Paragraph(f"<font size=8.5 color='#475569'><b>EDAD:</b></font> {p_edad} &nbsp;|&nbsp; <font size=8.5 color='#475569'><b>SEXO:</b></font> {p_sexo}", styles['Normal']),
            Paragraph(f"<font size=8.5 color='#dc2626'><b>ALERGIA:</b></font> <font size=9 color='#dc2626'><b>{p_alergia}</b></font>", styles['Normal']),
            Paragraph("<font size=8.5 color='#475569'><b>T/A:</b></font> 120/80 &nbsp; <font size=8.5 color='#475569'><b>GLUC:</b></font> 95", styles['Normal']),
        ],
        [
            Paragraph(f"<font size=8.5 color='#475569'><b>DIAGNÓSTICO (CIE-10):</b></font> {p_dx}", styles['Normal']),
            "", ""
        ]
    ]
    p_table = Table(patient_info_data, colWidths=[240, 160, 140])
    p_table.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('SPAN', (0,2), (2,2)),
    ]))
    story.append(p_table)
    story.append(Spacer(1, 12))

    # 4. Símbolo Rx y Cuerpo de Medicamentos
    story.append(Paragraph("<font name='Times-BoldItalic' size=24 color='#0284c7'><b>℞</b></font>", styles['Normal']))
    story.append(Spacer(1, 6))

    if not is_blank and prescription_data.get('medicamentos'):
        for i, m in enumerate(prescription_data['medicamentos'], 1):
            item_text = f"<b>{i}. {m.get('farmaco', '')}</b> ({m.get('presentacion', '')})<br/>" \
                        f"&nbsp;&nbsp;&bull; <b>Dosis:</b> {m.get('dosis', '')} &nbsp;|&nbsp; <b>Frecuencia:</b> {m.get('frecuencia', '')} &nbsp;|&nbsp; <b>Duración:</b> {m.get('duracion', '')}"
            if m.get('indicaciones'):
                item_text += f"<br/>&nbsp;&nbsp;<i>Indicación: {m.get('indicaciones')}</i>"
            story.append(Paragraph(item_text, ParagraphStyle('RxItem', fontName='Helvetica', fontSize=9.5, leading=13, textColor=colors.HexColor('#1e293b'))))
            story.append(Spacer(1, 8))
    else:
        # Espacio en blanco con renglones para prescripción manuscrita
        for _ in range(8):
            story.append(Paragraph("<font color='#e2e8f0'>_________________________________________________________________________________</font>", styles['Normal']))
            story.append(Spacer(1, 14))

    story.append(Spacer(1, 15))

    # 5. Franja Azul de Advertencia de Dieta Oficial Sagrada Familia
    diet_warning = prescription_data.get('recomendaciones_dieteticas') or "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO. Dieta líquida y blanda, hidratación abundante."
    diet_table = Table([[Paragraph(f"<font color='white' size=8><b>{diet_warning}</b></font>", ParagraphStyle('DietStyle', alignment=1))]], colWidths=[540])
    diet_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#0284c7')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(diet_table)
    story.append(Spacer(1, 15))

    # 6. Pie de Página Oficial (Dirección y Firma extraídos de la receta real)
    footer_left = [
        Paragraph("<b>Calle Juan de Dios Peza #231</b> &bull; Col. Mahuixtlán &bull; Coatepec, Ver. (C.P. 91514)", ParagraphStyle('Foot1', fontSize=8, leading=10, textColor=colors.HexColor('#0f172a'))),
        Paragraph("Email: <b>cmsagfam@gmail.com</b> &bull; Tel / WhatsApp: <b>2288594511</b> / <b>2281302077</b>", ParagraphStyle('Foot2', fontSize=8, leading=10, textColor=colors.HexColor('#334155'))),
        Paragraph("<font color='#0284c7'><b>FARMACIA, CONSULTAS Y CITAS: 2282038059</b></font>", ParagraphStyle('Foot3', fontSize=8.5, leading=11, fontName='Helvetica-Bold')),
    ]

    doctor_signer = prescription_data.get('doctor_name', 'Dr. Ricardo Ramírez García')
    footer_right = [
        Spacer(1, 16),
        Paragraph("___________________________________", ParagraphStyle('SigL', alignment=1, fontSize=8)),
        Paragraph(f"<b>FIRMA Y SELLO DEL MÉDICO</b><br/><font size=7 color='#0284c7'>Céd. Prof. 2005330 / 8492011</font>", ParagraphStyle('Sig2', alignment=1, fontSize=8, leading=9)),
    ]

    footer_table = Table([[footer_left, footer_right]], colWidths=[360, 180])
    footer_table.setStyle(TableStyle([
        ('LINEABOVE', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'BOTTOM'),
    ]))
    story.append(footer_table)

    doc.build(story, canvasmaker=NumberedCanvas)
    buffer.seek(0)
    return buffer
