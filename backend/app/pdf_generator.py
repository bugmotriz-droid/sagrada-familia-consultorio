import io
import os
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas


# Paleta institucional Sagrada Familia
COLOR_NAVY = colors.HexColor("#0f172a")
COLOR_OCEAN = colors.HexColor("#0369a1")
COLOR_SKY = colors.HexColor("#0284c7")
COLOR_TEAL = colors.HexColor("#0e7490")
COLOR_SLATE = colors.HexColor("#475569")
COLOR_MUTED = colors.HexColor("#64748b")
COLOR_BORDER = colors.HexColor("#cbd5e1")
COLOR_BG_SOFT = colors.HexColor("#f8fafc")
COLOR_BG_TINT = colors.HexColor("#f0f9ff")
COLOR_DANGER = colors.HexColor("#dc2626")
COLOR_DANGER_BG = colors.HexColor("#fef2f2")


class PrescriptionCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        for idx, state in enumerate(self._saved_page_states, 1):
            self.__dict__.update(state)
            self._draw_chrome(idx, len(self._saved_page_states))
            super().showPage()
        super().save()

    def _draw_chrome(self, page_num: int, total_pages: int):
        w, h = letter
        self.saveState()

        # Franja superior institucional
        self.setFillColor(COLOR_OCEAN)
        self.rect(0, h - 10, w, 10, stroke=0, fill=1)
        self.setFillColor(colors.HexColor("#38bdf8"))
        self.rect(0, h - 13, w, 3, stroke=0, fill=1)

        # Franja inferior institucional
        self.setFillColor(COLOR_OCEAN)
        self.rect(0, 0, w, 8, stroke=0, fill=1)

        # Marca de agua del logo al centro (suave para no perder lectura de medicamentos)
        assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "frontend",
            "src",
            "assets",
        )
        wm_logo = os.path.join(assets_dir, "logo_receta_real.png")
        if os.path.exists(wm_logo):
            try:
                self.setFillAlpha(0.10)
                wm_w, wm_h = 260, 115
                self.drawImage(
                    wm_logo,
                    (w - wm_w) / 2,
                    (h - wm_h) / 2 - 20,
                    width=wm_w,
                    height=wm_h,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            except Exception:
                pass
        else:
            self.setFont("Helvetica-Bold", 36)
            self.setFillColor(colors.Color(0.01, 0.41, 0.63, alpha=0.05))
            self.translate(w / 2, h / 2 - 20)
            self.rotate(28)
            self.drawCentredString(0, 14, "SAGRADA FAMILIA")
            self.setFont("Helvetica-Bold", 18)
            self.drawCentredString(0, -14, "CENTRO MÉDICO INTEGRAL")
        self.restoreState()

        # Numeración discreta si hay más de 1 página
        if total_pages > 1:
            self.saveState()
            self.setFont("Helvetica", 7.5)
            self.setFillColor(COLOR_MUTED)
            self.drawRightString(w - 36, 14, f"Página {page_num} de {total_pages}")
            self.restoreState()


def _esc(val) -> str:
    if val is None:
        return ""
    return escape(str(val))


def generate_prescription_pdf(prescription_data: dict, is_blank: bool = False) -> io.BytesIO:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=56,
        rightMargin=56,
        topMargin=56,
        bottomMargin=30,
    )

    styles = getSampleStyleSheet()

    brand_title_style = ParagraphStyle(
        "BrandTitle",
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=21,
        textColor=COLOR_OCEAN,
    )
    brand_sub_style = ParagraphStyle(
        "BrandSub",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        textColor=COLOR_TEAL,
    )
    folio_badge_style = ParagraphStyle(
        "FolioBadge",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        alignment=2,
        textColor=COLOR_OCEAN,
    )
    doc_name_style = ParagraphStyle(
        "DocName",
        fontName="Times-BoldItalic",
        fontSize=10.5,
        leading=12.5,
        alignment=1,
        textColor=COLOR_NAVY,
    )
    doc_spec_style = ParagraphStyle(
        "DocSpec",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        alignment=1,
        textColor=COLOR_TEAL,
    )
    label_style = ParagraphStyle(
        "LabelStyle",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=COLOR_NAVY,
    )
    rx_header_style = ParagraphStyle(
        "RxHeader",
        fontName="Times-BoldItalic",
        fontSize=24,
        leading=26,
        textColor=COLOR_OCEAN,
    )
    rx_item_style = ParagraphStyle(
        "RxItem",
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=COLOR_NAVY,
    )

    story = []
    folio_receta = _esc(prescription_data.get("folio_receta") or "SF-REC-BLANCO")

    # 1. Encabezado Institucional con Logo HD
    assets_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "frontend",
        "src",
        "assets",
    )
    logo_file = os.path.join(assets_dir, "logo_receta_real.png")
    if os.path.exists(logo_file):
        logo_cell = RLImage(logo_file, width=130, height=48, kind="proportional")
        header_mid = [
            Paragraph("<b>SA+RADA FAMILIA</b>", brand_title_style),
            Paragraph("CENTRO MÉDICO INTEGRAL • COATEPEC, VER.", brand_sub_style),
            Paragraph(
                "<font size=7.5 color='#64748b'>Medicina General &bull; Psicología Clínica &bull; Análisis Clínicos &bull; Farmacia</font>",
                styles["Normal"],
            ),
        ]
        header_right = [
            Paragraph(f"<b>RECETA MÉDICA</b>", folio_badge_style),
            Paragraph(
                f"<font size=8.5 color='#475569'>Folio:</font> <font size=9.5 color='#0369a1'><b>{folio_receta}</b></font>",
                ParagraphStyle("FolioVal", alignment=2, leading=12),
            ),
            Paragraph(
                f"<font size=8 color='#64748b'>Fecha: {_esc(prescription_data.get('fecha') or '___/___/2026')}</font>",
                ParagraphStyle("FechaVal", alignment=2, leading=11),
            ),
        ]
        header_table = Table([[logo_cell, header_mid, header_right]], colWidths=[135, 240, 125])
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 2),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(header_table)
    else:
        header_left = [
            Paragraph("<b>SA+RADA FAMILIA</b>", brand_title_style),
            Paragraph("CENTRO MÉDICO INTEGRAL • COATEPEC, VER.", brand_sub_style),
        ]
        header_right = [
            Paragraph(f"<b>RECETA MÉDICA</b><br/>Folio: {folio_receta}", folio_badge_style),
        ]
        header_table = Table([[header_left, header_right]], colWidths=[330, 170])
        header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(header_table)

    story.append(HRFlowable(width="100%", thickness=1.5, color=COLOR_SKY, spaceBefore=2, spaceAfter=8))

    # 2. Bloque de Médicos Responsables (2 columnas balanceadas)
    doc_left = [
        Paragraph("Dr. Ricardo Ramírez García", doc_name_style),
        Paragraph("MÉDICO GENERAL Y NATURISTA &bull; Céd. Prof. 2005330", doc_spec_style),
    ]
    doc_right = [
        Paragraph("Dra. Norma Angelina Cortina García", doc_name_style),
        Paragraph("PSICÓLOGA CLÍNICA &bull; Céd. Prof. 8492011", doc_spec_style),
    ]
    docs_table = Table([[doc_left, doc_right]], colWidths=[250, 250])
    docs_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG_TINT),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#bae6fd")),
                ("LINEBEFORE", (1, 0), (1, 0), 0.75, colors.HexColor("#bae6fd")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(docs_table)
    story.append(Spacer(1, 10))

    # 3. Ficha de Datos del Paciente
    if not is_blank:
        p_name = _esc(prescription_data.get("nombre_completo", ""))
        p_folio = _esc(prescription_data.get("folio", ""))
        p_fecha = _esc(prescription_data.get("fecha", ""))
        p_edad = f"{_esc(prescription_data.get('edad', ''))} años" if prescription_data.get("edad") else "—"
        p_sexo = _esc(prescription_data.get("sexo", "—"))
        raw_alergia = (prescription_data.get("alergias") or "").strip()
        has_allergy = bool(raw_alergia) and raw_alergia.lower() not in ("ninguna", "ninguna conocida", "negadas")
        p_alergia = _esc(raw_alergia) if raw_alergia else "Ninguna conocida"
        dx_code = (prescription_data.get("diagnostico_cie10_codigo") or "").strip()
        dx_desc = (prescription_data.get("diagnostico_cie10_desc") or "").strip()
        p_dx = _esc(f"{dx_code} - {dx_desc}" if dx_code and dx_desc else (dx_desc or dx_code or "Consulta médica general"))
    else:
        p_name = "____________________________________________"
        p_folio = "_________"
        p_fecha = "___ / ___ / 2026"
        p_edad = "____"
        p_sexo = "M / F"
        has_allergy = False
        p_alergia = "____________________"
        p_dx = "________________________________________________________"

    allergy_color = "#dc2626" if has_allergy else "#475569"
    patient_info_data = [
        [
            Paragraph(f"<font color='#64748b'><b>PACIENTE:</b></font> <b>{p_name}</b>", label_style),
            Paragraph(f"<font color='#64748b'><b>EXPEDIENTE:</b></font> <font color='#0369a1'><b>{p_folio}</b></font>", label_style),
            Paragraph(f"<font color='#64748b'><b>FECHA:</b></font> {p_fecha}", label_style),
        ],
        [
            Paragraph(f"<font color='#64748b'><b>EDAD:</b></font> {p_edad} &nbsp;&nbsp;|&nbsp;&nbsp; <font color='#64748b'><b>SEXO:</b></font> {p_sexo}", label_style),
            Paragraph(f"<font color='{allergy_color}'><b>ALERGIAS:</b> {p_alergia}</font>", label_style),
            "",
        ],
        [
            Paragraph(f"<font color='#64748b'><b>DIAGNÓSTICO (CIE-10):</b></font> {p_dx}", label_style),
            "",
            "",
        ],
    ]
    p_table = Table(patient_info_data, colWidths=[230, 145, 125])
    p_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, COLOR_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#e2e8f0")),
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG_SOFT),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("SPAN", (1, 1), (2, 1)),
                ("SPAN", (0, 2), (2, 2)),
            ]
        )
    )
    story.append(p_table)
    story.append(Spacer(1, 12))

    # 4. Encabezado Rx y Lista de Medicamentos
    rx_title_table = Table(
        [
            [
                Paragraph("Rx", rx_header_style),
                Paragraph(
                    "<font size=9 color='#64748b'><b>PRESCRIPCIÓN MÉDICA E INDICACIONES DE TRATAMIENTO</b></font>",
                    ParagraphStyle("RxSub", leading=12),
                ),
            ]
        ],
        colWidths=[42, 458],
    )
    rx_title_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(rx_title_table)

    meds = prescription_data.get("medicamentos") or []
    if not is_blank and meds:
        med_rows = []
        for idx, m in enumerate(meds, 1):
            farmaco = _esc(m.get("farmaco", ""))
            presentacion = _esc(m.get("presentacion", ""))
            dosis = _esc(m.get("dosis", ""))
            frecuencia = _esc(m.get("frecuencia", ""))
            duracion = _esc(m.get("duracion", ""))
            indicaciones = _esc(m.get("indicaciones", ""))

            pres_txt = f" <font color='#475569' size=8.5>({presentacion})</font>" if presentacion else ""
            details = []
            if dosis:
                details.append(f"<b>Dosis:</b> {dosis}")
            if frecuencia:
                details.append(f"<b>Frecuencia:</b> {frecuencia}")
            if duracion:
                details.append(f"<b>Duración:</b> {duracion}")
            detail_line = " &nbsp;&bull;&nbsp; ".join(details)

            body_html = f"<font size=10 color='#0f172a'><b>{farmaco}</b></font>{pres_txt}"
            if detail_line:
                body_html += f"<br/><font size=8.8 color='#334155'>{detail_line}</font>"
            if indicaciones:
                body_html += f"<br/><font size=8.5 color='#0369a1'><i>Indicaciones: {indicaciones}</i></font>"

            num_p = Paragraph(
                f"<font size=9.5 color='#0369a1'><b>{idx}.</b></font>",
                ParagraphStyle("MedNum", alignment=1, leading=13),
            )
            med_rows.append([num_p, Paragraph(body_html, rx_item_style)])

        med_table = Table(med_rows, colWidths=[28, 472])
        med_style = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("LINEBELOW", (0, 0), (-1, -2), 0.5, colors.HexColor("#e2e8f0")),
            ("BOX", (0, 0), (-1, -1), 0.75, COLOR_BORDER),
        ]
        for r_idx in range(len(med_rows)):
            if r_idx % 2 == 1:
                med_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), COLOR_BG_SOFT))
        med_table.setStyle(TableStyle(med_style))
        story.append(med_table)
    else:
        # Espacio limpio para prescripción manuscrita
        blank_rows = [[""] for _ in range(9)]
        blank_table = Table(blank_rows, colWidths=[500], rowHeights=[24] * 9)
        blank_table.setStyle(
            TableStyle(
                [
                    ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        story.append(blank_table)

    story.append(Spacer(1, 16))

    # 5. Franja Azul de Recomendaciones Dietéticas
    diet_warning = _esc(
        prescription_data.get("recomendaciones_dieteticas")
        or "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO. Dieta líquida y blanda, hidratación abundante."
    )
    diet_table = Table(
        [
            [
                Paragraph(
                    f"<font color='white' size=8.3><b>{diet_warning}</b></font>",
                    ParagraphStyle("DietStyle", alignment=1, leading=11.5),
                )
            ]
        ],
        colWidths=[500],
    )
    diet_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_OCEAN),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ]
        )
    )
    story.append(diet_table)
    story.append(Spacer(1, 22))

    # 6. Pie de Página Institucional (Dirección y Firma)
    footer_left = [
        Paragraph(
            "<b>Calle Juan de Dios Peza #231</b> &bull; Col. Los Manantiales &bull; Coatepec, Ver. (C.P. 9579)",
            ParagraphStyle("Foot1", fontSize=8, leading=11, textColor=COLOR_NAVY),
        ),
        Paragraph(
            "Email: <b>cmisagfam@gmail.com</b> &bull; Tel / WhatsApp: <b>2288594511</b> / <b>2281302077</b>",
            ParagraphStyle("Foot2", fontSize=8, leading=11, textColor=COLOR_SLATE),
        ),
        Paragraph(
            "<font color='#0369a1'><b>FARMACIA, CONSULTAS Y CITAS: 2282038059</b></font>",
            ParagraphStyle("Foot3", fontSize=8.5, leading=12, fontName="Helvetica-Bold"),
        ),
    ]

    doctor_signer = _esc(prescription_data.get("doctor_name") or "Dr. Ricardo Ramírez García")
    footer_right = [
        Spacer(1, 14),
        Paragraph("___________________________________", ParagraphStyle("SigL", alignment=1, fontSize=8, textColor=COLOR_SLATE)),
        Paragraph(
            f"<i><b>{doctor_signer}</b></i><br/><font size=7.5 color='#0369a1'>FIRMA Y SELLO DEL MÉDICO</font>",
            ParagraphStyle("Sig2", alignment=1, fontSize=8, leading=10, textColor=COLOR_NAVY),
        ),
    ]

    footer_table = Table([[footer_left, footer_right]], colWidths=[320, 180])
    footer_table.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, -1), 0.75, COLOR_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ]
        )
    )
    story.append(footer_table)

    doc.build(story, canvasmaker=PrescriptionCanvas)
    buffer.seek(0)
    return buffer
