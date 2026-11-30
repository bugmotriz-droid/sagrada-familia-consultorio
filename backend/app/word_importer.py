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
        "fecha": datetime.now().strftime("%Y-%m-%d"),
        "diagnostico": "Consulta General",
        "motivo": "Revisión médica",
        "medicamentos": [],
        "indicaciones_generales": "Seguir el tratamiento al pie de la letra.",
        "dieta_alimentos_prohibidos": "Evitar alimentos grasos, irritantes, refrescos y alcohol.",
        "doctor_nombre": "Dr. Ricardo Ramírez García",
        "doctor_id": 1
    }
    
    in_rx_section = False
    in_diet_section = False
    rx_lines = []
    diet_lines = []
    
    for line in lines:
        lower = line.lower()
        
        # 1. Nombre del Paciente
        m_pac = re.search(r'(?:paciente|nombre(?:\s+completo)?|a\s+favor\s+de|sr(?:\(a\))?):\s*(.+)', line, re.IGNORECASE)
        if m_pac:
            nombre = m_pac.group(1).split('|')[0].split(',')[0].strip()
            # Limpiar si trae edad pegada
            nombre = re.sub(r'edad:?\s*\d+.*', '', nombre, flags=re.IGNORECASE).strip()
            if nombre and len(nombre) > 2:
                data["paciente_nombre"] = nombre
            continue
            
        # 2. Edad
        m_edad = re.search(r'edad:\s*(\d+)', line, re.IGNORECASE)
        if m_edad:
            try:
                data["edad"] = int(m_edad.group(1))
            except:
                pass
                
        # 3. Fecha
        m_fecha = re.search(r'fecha:\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4})', line, re.IGNORECASE)
        if m_fecha:
            f_str = m_fecha.group(1).replace('.', '/').replace('-', '/')
            try:
                parts = f_str.split('/')
                if len(parts) == 3:
                    dia, mes, anio = parts
                    if len(anio) == 2:
                        anio = "20" + anio
                    data["fecha"] = f"{int(anio):04d}-{int(mes):02d}-{int(dia):02d}"
            except:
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
        if any(w in lower for w in ['rp:', 'rx:', 'receta:', 'medicamentos:', 'tratamiento:', 'prescripci']):
            in_rx_section = True
            in_diet_section = False
            continue
            
        if any(w in lower for w in ['alimentos prohibidos', 'dieta:', 'indicaciones', 'recomendaciones']):
            in_rx_section = False
            in_diet_section = True
            continue
            
        # 7. Captura de Medicamentos
        # Líneas que empiezan con número, viñeta o guión
        m_num = re.match(r'^(?:[0-9]+[\.\-\)]|[•\-\*])\s*(.+)', line)
        if m_num:
            item_text = m_num.group(1).strip()
            data["medicamentos"].append(_parse_single_medication(item_text))
            continue
        elif in_rx_section and len(line) > 5 and not any(w in lower for w in ['dr.', 'dra.', 'cédula', 'coatepec']):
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

    # Al menos un medicamento de muestra si la receta no tenía lista
    if not data["medicamentos"]:
        data["medicamentos"].append({
            "medicamento": "Tratamiento médico prescrito en Word",
            "dosis": "1 unidad",
            "frecuencia": "Según indicaciones",
            "duracion": "5 días",
            "indicaciones": raw_text[:200]
        })

    return data


def _parse_single_medication(text: str) -> Dict[str, str]:
    """Desglosa una línea de medicamento en Fármaco, Dosis, Frecuencia y Duración."""
    # Ej: "Amoxicilina 500mg - Tomar 1 cápsula cada 8 horas por 7 días"
    partes = re.split(r'[\-\–\—\:]', text, maxsplit=1)
    
    med_nombre = partes[0].strip()
    instrucciones = partes[1].strip() if len(partes) > 1 else ""
    
    # Extraer frecuencia (ej. "cada 8 horas", "cada 12 hrs")
    m_freq = re.search(r'(cada\s+[0-9]+\s*(?:horas|hrs|d[ií]as))', instrucciones or text, re.IGNORECASE)
    frecuencia = m_freq.group(1) if m_freq else "Cada 8 horas"
    
    # Extraer duración (ej. "por 5 días", "durante 1 semana")
    m_dur = re.search(r'(por\s+[0-9]+\s*(?:d[ií]as|semanas|meses)|durante\s+[0-9]+\s*d[ií]as)', instrucciones or text, re.IGNORECASE)
    duracion = m_dur.group(1) if m_dur else "Por 5 días"
    
    # Extraer dosis
    m_dos = re.search(r'([0-9]+\s*(?:tableta|c[aá]psula|cucharada|ml|gotas|ampolleta)[s]?)', instrucciones or text, re.IGNORECASE)
    dosis = m_dos.group(1) if m_dos else "1 dosis"

    return {
        "medicamento": med_nombre,
        "dosis": dosis,
        "frecuencia": frecuencia,
        "duracion": duracion,
        "indicaciones": instrucciones or text
    }


def save_imported_prescription_to_db(parsed_data: Dict[str, Any], origen: str = "importacion_word") -> Dict[str, Any]:
    """Guarda la receta analizada en la base de datos oficial SQLite."""
    import json
    
    with get_db() as conn:
        cursor = conn.cursor()
        
        # 1. Buscar o Crear Paciente
        paciente_nombre = parsed_data.get("paciente_nombre", "Paciente Importado").strip()
        cursor.execute("SELECT id, folio FROM patients WHERE LOWER(nombre_completo) = LOWER(?)", (paciente_nombre,))
        existing_patient = cursor.fetchone()
        
        if existing_patient:
            patient_id = existing_patient["id"]
            folio_paciente = existing_patient["folio"]
        else:
            # Generar nuevo folio
            cursor.execute("SELECT MAX(id) as max_id FROM patients")
            row = cursor.fetchone()
            next_id = (row["max_id"] or 0) + 1
            folio_paciente = f"SF-{10490 + next_id}"
            edad_paciente = parsed_data.get("edad") or 40
            
            cursor.execute("""
                INSERT INTO patients (folio, nombre_completo, telefono, fecha_nacimiento, edad, sexo, tipo_sangre, alergias, estado_atencion)
                VALUES (?, ?, '2280000000', '1985-01-01', ?, 'F', 'O+', 'Ninguna registrada en Word', 'atendido')
            """, (folio_paciente, paciente_nombre, edad_paciente))
            patient_id = cursor.lastrowid
            
        # 2. Registrar Consulta Médica
        doctor_id = parsed_data.get("doctor_id", 1)
        doctor_name = parsed_data.get("doctor_nombre", "Dr. Ricardo Ramírez García")
        fecha_consulta = parsed_data.get("fecha", datetime.now().strftime("%Y-%m-%d"))
        diagnostico = parsed_data.get("diagnostico", "Consulta General")
        
        # Formato SOAP obligatorio
        nota_soap = f"S: Paciente acude con receta previa de archivo Word.\nO: Revisión de indicaciones y antecedentes.\nA: Diagnóstico: {diagnostico}.\nP: Tratamiento médico continuado según receta."
        
        cursor.execute("""
            INSERT INTO consultations (
                patient_id, doctor_id, doctor_name, specialty, fecha,
                motivo, diagnostico_cie10_codigo, diagnostico_cie10_desc,
                notas_clinicas, plan_tratamiento, recomendaciones_dieteticas
            )
            VALUES (?, ?, ?, 'Medicina General y Naturista', ?, 'Consulta Importada Word', 'Z00.0', ?, ?, ?, ?)
        """, (
            patient_id, doctor_id, doctor_name, fecha_consulta,
            diagnostico, nota_soap, "Seguir prescripción médica",
            parsed_data.get("dieta_alimentos_prohibidos", "Evitar grasas e irritantes.")
        ))
        consultation_id = cursor.lastrowid
        
        # 3. Registrar Receta Oficial
        cursor.execute("SELECT MAX(id) as max_rx FROM prescriptions")
        row_rx = cursor.fetchone()
        next_rx = (row_rx["max_rx"] or 0) + 1
        folio_receta = f"REC-SF-{datetime.now().year}-{next_rx:04d}"
        
        # Normalizar formato de medicamentos
        meds_list = []
        for m in parsed_data.get("medicamentos", []):
            meds_list.append({
                "farmaco": m.get("medicamento", "Fármaco prescrito"),
                "presentacion": m.get("dosis", "1 unidad"),
                "dosis": m.get("dosis", "1 unidad"),
                "frecuencia": m.get("frecuencia", "Cada 8 horas"),
                "duracion": m.get("duracion", "5 días"),
                "indicaciones": m.get("indicaciones", "")
            })
            
        meds_json = json.dumps(meds_list)
        dieta = parsed_data.get("dieta_alimentos_prohibidos", "Evitar alimentos grasos, irritantes y refrescos.")
        
        cursor.execute("""
            INSERT INTO prescriptions (
                folio_receta, consultation_id, patient_id, doctor_id, doctor_name,
                fecha, medicamentos_json, recomendaciones_dieteticas, estado_dispensario
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'emitida')
        """, (
            folio_receta, consultation_id, patient_id, doctor_id, doctor_name,
            fecha_consulta, meds_json, dieta
        ))
        prescription_id = cursor.lastrowid
        
        # 4. Registrar en Bitácora de Auditoría (NOM-024)
        cursor.execute("""
            INSERT INTO access_logs (username, role, action, resource_type, resource_id, details)
            VALUES ('dr.ricardo', 'medico_general', 'IMPORTACION_WORD', 'prescription', ?, ?)
        """, (str(prescription_id), f"Receta importada desde archivo Word para paciente {paciente_nombre}. Folio {folio_receta}"))
        
        conn.commit()
        
    return {
        "status": "success",
        "prescription_id": prescription_id,
        "folio_receta": folio_receta,
        "patient_id": patient_id,
        "paciente_nombre": paciente_nombre,
        "diagnostico": diagnostico,
        "total_medicamentos": len(parsed_data.get("medicamentos", [])),
        "pdf_url": f"/api/prescriptions/{prescription_id}/pdf",
        "html_url": f"/api/prescriptions/{prescription_id}/print-html"
    }
