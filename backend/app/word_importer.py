"""
Módulo Importador de Recetas en Microsoft Word (.docx y texto)
Sagrada Familia • Centro Médico Integral
Permite migrar y alimentar recetas existentes en Word hacia la base de datos clínica SQLite.
"""

import io
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, Any, List, Optional
from .database import get_db
from .schedule_service import CLINIC_TZ

NAMESPACES = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'w14': 'http://schemas.microsoft.com/office/word/2010/wordml'
}


def extract_text_from_docx_bytes(docx_bytes: bytes) -> str:
    """Extrae el texto completo de un archivo .docx usando la librería estándar zipfile (sin dependencias)."""
    text_pieces = []
    try:
        with zipfile.ZipFile(io.BytesIO(docx_bytes)) as docx:
            xml_content = docx.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            
            # Extraer párrafos y celdas de tablas
            for p in tree.iterfind('.//w:p', NAMESPACES):
                p_text = ''.join(node.text for node in p.iterfind('.//w:t', NAMESPACES) if node.text)
                if p_text.strip():
                    text_pieces.append(p_text.strip())
    except Exception as e:
        # Fallback decodificación plana si no es un zip válido
        try:
            return docx_bytes.decode('utf-8', errors='ignore')
        except:
            return ""
            
    return "\n".join(text_pieces)


def parse_prescription_text(raw_text: str) -> Dict[str, Any]:
    """Analiza texto libre de Word y extrae información estructurada de la receta."""
    lines = [l.strip() for l in raw_text.split('\n') if l.strip()]
    
    data = {
        "paciente_nombre": "Paciente sin Nombre",
        "edad": None,
        "fecha": datetime.now(CLINIC_TZ).strftime("%Y-%m-%d"),
        "diagnostico": "Consulta General",
        "motivo": "Revisión médica",
        "medicamentos": [],
        "indicaciones_generales": "Seguir el tratamiento al pie de la letra.",
        "dieta_alimentos_prohibidos": "Evitar alimentos grasos, irritantes, refrescos y alcohol.",
        "doctor_nombre": "Dr. Ricardo Ramírez García",
        "doctor_id": 1,
        "sexo": None,
        "telefono": None,
        "alergias": None,
        "fecha_nacimiento": None,
        "hora": None,
        "vital_signs": {
            "ta_sistolica": None,
            "ta_diastolica": None,
            "glucosa": None,
            "peso": None,
            "talla": None,
            "spo2": None,
            "temperatura": None,
            "frecuencia_cardiaca": None,
        },
    }
    
    in_rx_section = False
    in_diet_section = False
    diet_lines = []
    
    for line in lines:
        lower = line.lower()

        # Fin de sección Rx al llegar a nota o pie de página
        if any(w in lower for w in ['calle:', 'coatepec', 'correo:', 'whatsapp', 'farmacia,', 'firma:', 'ced. prof']):
            in_rx_section = False
            in_diet_section = False
            continue

        m_nota = re.match(r'^nota\s*:\s*(.+)', line, re.IGNORECASE)
        if m_nota:
            in_rx_section = False
            in_diet_section = False
            data["dieta_alimentos_prohibidos"] = line.strip()
            continue

        # 1. Nombre del Paciente
        m_pac = re.search(r'(?:paciente|nombre(?:\s+completo)?|a\s+favor\s+de|sr(?:\(a\))?):\s*(.+)', line, re.IGNORECASE)
        if m_pac:
            nombre = m_pac.group(1).split('|')[0].split(',')[0].strip()
            nombre = re.sub(r'(?:edad|fecha):?.*', '', nombre, flags=re.IGNORECASE).strip()
            if nombre and len(nombre) > 2:
                data["paciente_nombre"] = nombre
            # No hacemos continue si la línea también trae FECHA:
            if "fecha:" not in lower:
                continue
            
        # 2. Edad
        m_edad = re.search(r'edad:\s*(\d+)', line, re.IGNORECASE)
        if m_edad:
            try:
                data["edad"] = int(m_edad.group(1))
            except Exception:
                pass

        # 2b. Sexo, Teléfono, Alergias, Fecha de Nacimiento, Hora y Signos Vitales
        m_sexo = re.search(r'(?:sexo|sex)\s*:\s*(masculino|femenino|mas|fem|m|f|hombre|mujer)\b', line, re.IGNORECASE)
        if m_sexo:
            s = m_sexo.group(1).lower()
            data["sexo"] = "Masculino" if s.startswith(("m", "h")) else "Femenino"
        m_tel = re.search(r'(?:tel(?:[eé]fono)?|cel(?:ular)?|whatsapp):\s*([0-9\s\-]{7,})', line, re.IGNORECASE)
        if m_tel:
            data["telefono"] = re.sub(r'\D', '', m_tel.group(1))
        m_alerg = re.search(r'alergi(?:a|as):\s*([^\n|]+)', line, re.IGNORECASE)
        if m_alerg:
            al_val = re.split(r'\b(?:spo2?|sex|sexo|talla|temp)\s*:', m_alerg.group(1), flags=re.IGNORECASE)[0].strip()
            if al_val:
                data["alergias"] = al_val
        m_fn = re.search(r'(?:f\.?\s*n\.?|fecha\s+de\s+nacimiento|nacimiento):\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4})', line, re.IGNORECASE)
        if m_fn:
            try:
                d, mth, y = m_fn.group(1).replace('.', '/').replace('-', '/').split('/')
                if len(y) == 2:
                    y = "19" + y if int(y) > 30 else "20" + y
                data["fecha_nacimiento"] = f"{int(y):04d}-{int(mth):02d}-{int(d):02d}"
            except Exception:
                pass
        m_hora = re.search(r'hora:\s*([0-9]{1,2}:[0-9]{2}(?:\s*(?:am|pm))?)', line, re.IGNORECASE)
        if m_hora:
            data["hora"] = m_hora.group(1).strip().upper()

        # Signos vitales en línea
        m_ta = re.search(r't/a:\s*(\d{2,3})\s*/\s*(\d{2,3})', line, re.IGNORECASE)
        if m_ta:
            data["vital_signs"]["ta_sistolica"] = int(m_ta.group(1))
            data["vital_signs"]["ta_diastolica"] = int(m_ta.group(2))
        m_fc = re.search(r'(?:lx|fc(?:\s*\([^\)]*\))?):\s*(\d{2,3})', line, re.IGNORECASE)
        if m_fc:
            data["vital_signs"]["frecuencia_cardiaca"] = int(m_fc.group(1))
        m_temp = re.search(r'temp\.?:\s*(\d{2}(?:\.\d+)?)', line, re.IGNORECASE)
        if m_temp:
            data["vital_signs"]["temperatura"] = float(m_temp.group(1))
        m_spo = re.search(r'spo2?:\s*(\d{2,3})', line, re.IGNORECASE)
        if m_spo:
            data["vital_signs"]["spo2"] = int(m_spo.group(1))
        m_peso = re.search(r'peso:\s*(\d+(?:\.\d+)?)', line, re.IGNORECASE)
        if m_peso:
            data["vital_signs"]["peso"] = float(m_peso.group(1))
        m_gluc = re.search(r'gluc\.?:\s*(\d+)', line, re.IGNORECASE)
        if m_gluc:
            data["vital_signs"]["glucosa"] = int(m_gluc.group(1))
        m_talla = re.search(r'talla:\s*(\d+(?:\.\d+)?)', line, re.IGNORECASE)
        if m_talla:
            t_val = float(m_talla.group(1))
            data["vital_signs"]["talla"] = round(t_val / 100.0, 2) if t_val > 3 else t_val

        # 3. Fecha
        m_fecha = re.search(r'(?<!de\s)fecha:\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4})', line, re.IGNORECASE)
        if m_fecha:
            f_str = m_fecha.group(1).replace('.', '/').replace('-', '/')
            try:
                parts = f_str.split('/')
                if len(parts) == 3:
                    dia, mes, anio = parts
                    if len(anio) == 2:
                        anio = "20" + anio
                    data["fecha"] = f"{int(anio):04d}-{int(mes):02d}-{int(dia):02d}"
            except Exception:
                pass
                
        # 4. Diagnóstico
        m_diag = re.search(r'(?:diagn[oó]stico|dx|cie-?10|impresi[oó]n\s+diagn[oó]stica):\s*(.+)', line, re.IGNORECASE)
        if m_diag:
            data["diagnostico"] = m_diag.group(1).strip()
            continue

        # 5. Detección de Médico
        if "norma" in lower or "psicol" in lower:
            data["doctor_nombre"] = "Dra. Norma Angelina Cortina García"
            data["doctor_id"] = 2
        elif "ricardo" in lower or "naturista" in lower:
            data["doctor_nombre"] = "Dr. Ricardo Ramírez García"
            data["doctor_id"] = 1

        # 6. Detección de secciones de Prescripción (Rx)
        if (
            re.match(r'^rx\s*/\s*tratamiento', lower)
            or any(w in lower for w in ['rp:', 'rx:', 'receta:', 'medicamentos:', 'tratamiento:', 'prescripci'])
        ):
            in_rx_section = True
            in_diet_section = False
            continue
            
        if any(w in lower for w in ['alimentos prohibidos', 'dieta:', 'indicaciones', 'recomendaciones']):
            in_rx_section = False
            in_diet_section = True
            continue
            
        # 7. Captura de Medicamentos
        # Líneas que empiezan con número, viñeta, cruz (✚) o guión
        m_num = re.match(r'^(?:[0-9]+[\.\-\)]|[✚•\-\*\+])\s*(.+)', line)
        if m_num:
            item_text = m_num.group(1).strip()
            data["medicamentos"].append(_parse_single_medication(item_text))
            continue
        elif in_rx_section and len(line) > 3:
            # Si la línea anterior era un medicamento sin indicaciones, esta línea es su indicación
            if data["medicamentos"] and not data["medicamentos"][-1].get("indicaciones") and not data["medicamentos"][-1].get("dosis"):
                data["medicamentos"][-1]["indicaciones"] = line.strip()
            else:
                data["medicamentos"].append(_parse_single_medication(line))
            continue
            
        # 8. Captura de dieta / indicaciones
        if in_diet_section:
            diet_lines.append(line)

    if diet_lines:
        data["dieta_alimentos_prohibidos"] = " ".join(diet_lines[:4])
        
    # Si no detectó medicamentos estructurados, buscar líneas candidatas
    if not data["medicamentos"]:
        for line in lines:
            if any(term in line.lower() for term in ['mg', 'ml', 'tableta', 'cápsula', 'capsula', 'gotas', 'cada', 'hrs', 'días', 'dias']):
                data["medicamentos"].append(_parse_single_medication(line))

    # Al menos un elemento con el texto original si la receta no tenía lista estructurada
    if not data["medicamentos"] and raw_text.strip():
        data["medicamentos"].append({
            "medicamento": raw_text.strip()[:300],
            "dosis": "",
            "frecuencia": "",
            "duracion": "",
            "indicaciones": ""
        })

    return data


def _parse_single_medication(text: str) -> Dict[str, str]:
    """Desglosa una línea de medicamento conservando el texto original de Word sin inventar valores."""
    text = text.strip()
    partes = re.split(r'\s+[\-\–\—]\s+|\s*:\s+', text, maxsplit=1)

    if len(partes) == 1:
        # Sin separador explícito: conservar el texto exacto tal como viene en Word
        return {
            "medicamento": text,
            "dosis": "",
            "frecuencia": "",
            "duracion": "",
            "indicaciones": ""
        }

    med_nombre = partes[0].strip()
    instrucciones = partes[1].strip()

    # Extraer frecuencia solo si aparece en el texto (no inventar default)
    m_freq = re.search(
        r'(cada\s+[0-9]+\s*(?:horas|hrs|hr|h|d[ií]as)|[0-9]+\s*veces\s+al\s+d[ií]a|al\s+d[ií]a)',
        instrucciones,
        re.IGNORECASE,
    )
    frecuencia = m_freq.group(1).strip() if m_freq else ""

    # Extraer duración solo si aparece en el texto (no inventar default)
    m_dur = re.search(
        r'((?:por|durante)\s+[0-9]+\s*(?:d[ií]as|semanas|meses))',
        instrucciones,
        re.IGNORECASE,
    )
    duracion = m_dur.group(1).strip() if m_dur else ""

    # Extraer dosis solo si aparece en el texto (no inventar default)
    m_dos = re.search(
        r'([0-9]+(?:\.[0-9]+)?\s*(?:tableta|c[aá]psula|comprimido|pastilla|cucharada|cucharadita|ml|gotas|ampolleta|sobre|aplicaci[oó]n|unidad)[es|s]?)',
        instrucciones,
        re.IGNORECASE,
    )
    dosis = m_dos.group(1).strip() if m_dos else ""

    # Si no se pudo estructurar dosis/frecuencia/duracion, conservar las instrucciones exactas en indicaciones
    indicaciones = "" if (dosis and frecuencia) else instrucciones

    return {
        "medicamento": med_nombre,
        "dosis": dosis,
        "frecuencia": frecuencia,
        "duracion": duracion,
        "indicaciones": indicaciones
    }


def _calc_age_from_birth(fecha_nac: str):
    try:
        y, m, d = [int(x) for x in fecha_nac.split("-")]
        today = datetime.now(CLINIC_TZ)
        return today.year - y - ((today.month, today.day) < (m, d))
    except Exception:
        return None


def save_imported_prescription_to_db(
    parsed_data: Dict[str, Any],
    origen: str = "importacion_word",
    patient_id: int = None,
) -> Dict[str, Any]:
    """Guarda la receta de Word como consulta + receta en el HISTORIAL del paciente.
    - Si se envía patient_id, se vincula a ese paciente.
    - Si no, busca al paciente por nombre o lo da de alta con los datos del Word.
    """
    import json

    paciente_creado = False
    with get_db() as conn:
        cursor = conn.cursor()

        # 1. Paciente: vincular, buscar o crear
        if patient_id:
            cursor.execute("SELECT id, folio, nombre_completo FROM patients WHERE id = ?", (patient_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("El paciente seleccionado no existe.")
            patient_id = row["id"]
            folio_paciente = row["folio"]
            paciente_nombre = row["nombre_completo"]
        else:
            paciente_nombre = (parsed_data.get("paciente_nombre") or "").strip()
            if not paciente_nombre or paciente_nombre.lower() == "paciente sin nombre":
                raise ValueError(
                    "No se encontró el nombre del paciente en el Word. Agrega una línea como 'Paciente: Nombre Apellido'."
                )
            cursor.execute(
                "SELECT id, folio FROM patients WHERE LOWER(nombre_completo) = LOWER(?)",
                (paciente_nombre,),
            )
            existing_patient = cursor.fetchone()

            if existing_patient:
                patient_id = existing_patient["id"]
                folio_paciente = existing_patient["folio"]
                cursor.execute("SELECT fecha_nacimiento, edad, sexo, alergias FROM patients WHERE id = ?", (patient_id,))
                cur_p = cursor.fetchone()
                new_fn = parsed_data.get("fecha_nacimiento") or (cur_p["fecha_nacimiento"] if cur_p else "")
                new_edad = parsed_data.get("edad") if parsed_data.get("edad") is not None else (cur_p["edad"] if cur_p else 0)
                new_sexo = parsed_data.get("sexo") or (cur_p["sexo"] if cur_p else "No especificado")
                new_alerg = parsed_data.get("alergias") or (cur_p["alergias"] if cur_p else "Ninguna conocida")
                cursor.execute(
                    "UPDATE patients SET fecha_nacimiento = ?, edad = ?, sexo = ?, alergias = ? WHERE id = ?",
                    (new_fn, new_edad, new_sexo, new_alerg, patient_id),
                )
            else:
                cursor.execute("SELECT folio FROM patients WHERE folio LIKE 'SF-%'")
                existing_folios = set(r["folio"] for r in cursor.fetchall())
                num = 10482 + len(existing_folios)
                folio_paciente = f"SF-{num}"
                while folio_paciente in existing_folios:
                    num += 1
                    folio_paciente = f"SF-{num}"

                fecha_nac = parsed_data.get("fecha_nacimiento") or ""
                edad = parsed_data.get("edad")
                if edad is None and fecha_nac:
                    edad = _calc_age_from_birth(fecha_nac)
                alergias = parsed_data.get("alergias") or "Ninguna conocida"
                alerta = (
                    f"ALERGIA: {alergias.upper()}"
                    if alergias and alergias.lower() not in ("ninguna", "ninguna conocida", "negadas", "no")
                    else None
                )

                cursor.execute(
                    """
                    INSERT INTO patients (folio, nombre_completo, telefono, fecha_nacimiento, edad, sexo, tipo_sangre, alergias, alerta_alergia, antecedentes, estado_atencion, doctor_asignado)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'atendido', ?)
                    """,
                    (
                        folio_paciente,
                        paciente_nombre,
                        parsed_data.get("telefono") or "",
                        fecha_nac,
                        edad or 0,
                        parsed_data.get("sexo") or "No especificado",
                        "",
                        alergias,
                        alerta,
                        "Paciente dado de alta desde receta anterior en Word.",
                        parsed_data.get("doctor_nombre", "Dr. Ricardo Ramírez García"),
                    ),
                )
                cursor.execute("SELECT id FROM patients WHERE folio = ?", (folio_paciente,))
                patient_id = cursor.fetchone()["id"]
                paciente_creado = True

        # 2. Registrar la consulta anterior en el historial (con la fecha original del Word)
        doctor_id = parsed_data.get("doctor_id", 1)
        doctor_name = parsed_data.get("doctor_nombre", "Dr. Ricardo Ramírez García")
        fecha_consulta = parsed_data.get("fecha") or datetime.now(CLINIC_TZ).strftime("%Y-%m-%d")
        diagnostico = parsed_data.get("diagnostico", "Consulta General")
        dieta = parsed_data.get("dieta_alimentos_prohibidos") or ""

        nota_soap = (
            "Receta anterior importada desde Word para el historial clínico.\n"
            f"Diagnóstico registrado: {diagnostico}."
        )

        cursor.execute(
            """
            INSERT INTO consultations (
                patient_id, doctor_id, doctor_name, specialty, fecha,
                motivo, diagnostico_cie10_codigo, diagnostico_cie10_desc,
                notas_clinicas, plan_tratamiento, recomendaciones_dieteticas
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                doctor_id,
                doctor_name,
                "Psicología Clínica" if doctor_id == 2 else "Medicina General y Naturista",
                fecha_consulta,
                parsed_data.get("motivo") or "Receta anterior (importada de Word)",
                "",
                diagnostico,
                nota_soap,
                "Tratamiento según receta anterior.",
                dieta,
            ),
        )
        cursor.execute(
            "SELECT id FROM consultations WHERE patient_id = ? ORDER BY id DESC LIMIT 1",
            (patient_id,),
        )
        consultation_id = cursor.fetchone()["id"]

        # 2b. Guardar signos vitales si venían en el Word
        vs = parsed_data.get("vital_signs") or {}
        if any(v is not None for v in vs.values()):
            ta_sis = vs.get("ta_sistolica")
            ta_dia = vs.get("ta_diastolica")
            ta_txt = f"{ta_sis}/{ta_dia}" if (ta_sis is not None and ta_dia is not None) else None
            peso_v = vs.get("peso")
            talla_v = vs.get("talla")
            imc_v = round(peso_v / (talla_v ** 2), 1) if (peso_v and talla_v and talla_v > 0) else None
            cursor.execute(
                """
                INSERT INTO vital_signs (
                    patient_id, consultation_id, ta_sistolica, ta_diastolica, ta_texto,
                    glucosa, peso, talla, imc, spo2, temperatura, frecuencia_cardiaca, fecha
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    patient_id,
                    consultation_id,
                    ta_sis,
                    ta_dia,
                    ta_txt,
                    vs.get("glucosa"),
                    peso_v,
                    talla_v,
                    imc_v,
                    vs.get("spo2"),
                    vs.get("temperatura"),
                    vs.get("frecuencia_cardiaca"),
                    fecha_consulta,
                ),
            )

        # 3. Receta oficial con folio único
        cursor.execute("SELECT folio_receta FROM prescriptions WHERE folio_receta LIKE 'SF-REC-%'")
        existing_rx = set(r["folio_receta"] for r in cursor.fetchall())
        year_now = datetime.now(CLINIC_TZ).year
        n = len(existing_rx) + 1
        folio_receta = f"SF-REC-{year_now}-{n:03d}"
        while folio_receta in existing_rx:
            n += 1
            folio_receta = f"SF-REC-{year_now}-{n:03d}"

        meds_list = []
        for m in parsed_data.get("medicamentos", []):
            meds_list.append({
                "farmaco": m.get("medicamento", "Fármaco prescrito"),
                "presentacion": "",
                "dosis": m.get("dosis", ""),
                "frecuencia": m.get("frecuencia", ""),
                "duracion": m.get("duracion", ""),
                "indicaciones": m.get("indicaciones", ""),
            })

        cursor.execute(
            """
            INSERT INTO prescriptions (
                folio_receta, consultation_id, patient_id, doctor_id, doctor_name,
                fecha, medicamentos_json, recomendaciones_dieteticas, estado_dispensario
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'surtida_total')
            """,
            (
                folio_receta, consultation_id, patient_id, doctor_id, doctor_name,
                fecha_consulta, json.dumps(meds_list), dieta,
            ),
        )
        cursor.execute("SELECT id FROM prescriptions WHERE folio_receta = ?", (folio_receta,))
        prescription_id = cursor.fetchone()["id"]

        # 4. Bitácora de auditoría (NOM-024)
        cursor.execute(
            """
            INSERT INTO access_logs (username, role, action, resource_type, resource_id, details)
            VALUES ('sistema', 'medico_general', 'IMPORTACION_WORD', 'prescription', ?, ?)
            """,
            (
                str(prescription_id),
                f"Receta anterior importada desde Word ({origen}) para {paciente_nombre}. Folio {folio_receta}",
            ),
        )

    return {
        "status": "success",
        "prescription_id": prescription_id,
        "folio_receta": folio_receta,
        "patient_id": patient_id,
        "patient_folio": folio_paciente,
        "paciente_nombre": paciente_nombre,
        "paciente_creado": paciente_creado,
        "diagnostico": diagnostico,
        "fecha": fecha_consulta,
        "total_medicamentos": len(meds_list),
        "pdf_url": f"/api/prescriptions/{prescription_id}/pdf",
        "html_url": f"/api/prescriptions/{prescription_id}/print-html",
    }
