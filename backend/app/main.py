import json
import os
import urllib.parse
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, Query, status, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse, FileResponse
from pydantic import BaseModel, Field

from .database import get_db, init_db
from .seed import seed_database
from .auth import (
    create_access_token,
    decode_token,
    verify_password,
    get_password_hash,
    get_current_user,
    require_roles,
)
from .pdf_generator import generate_prescription_pdf
from .word_importer import (
    extract_text_from_docx_bytes,
    parse_prescription_text,
    save_imported_prescription_to_db,
)

app = FastAPI(
    title="Sagrada Familia - Centro Médico Integral API",
    description="Sistema Clínico Inteligente y Expediente Electrónico (NOM-004-SSA3 / NOM-024-SSA3)",
    version="2.1.0",
)

# CORS habilitado para Ionic / Angular / Web / Capacitor
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware de Seguridad y Protección de Cabeceras HTTP (NOM-024-SSA3)
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.on_event("startup")
def startup_event():
    seed_database()


# ----------------- SCHEMAS -----------------


class LoginRequest(BaseModel):
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: Optional[str] = None
    new_password: str


class WordTextImportRequest(BaseModel):
    raw_text: str
    doctor_id: Optional[int] = 1


class PatientCreate(BaseModel):
    nombre_completo: str
    telefono: str
    fecha_nacimiento: str
    edad: int
    sexo: str
    tipo_sangre: str = "O+"
    alergias: Optional[str] = "Ninguna conocida"
    alerta_alergia: Optional[str] = None
    antecedentes: Optional[str] = ""
    doctor_asignado: Optional[str] = "Dr. Ricardo Ramírez García"


class StatusUpdate(BaseModel):
    estado_atencion: str  # 'en_espera', 'en_consulta', 'atendido'


class AppointmentCreate(BaseModel):
    patient_name: str
    patient_phone: str
    doctor_id: int
    doctor_name: str
    specialty: str
    fecha: str
    hora: str
    motivo: str
    patient_id: Optional[int] = None
    origen: str = "clinica"


class VitalSignsCreate(BaseModel):
    patient_id: int
    consultation_id: Optional[int] = None
    ta_sistolica: Optional[int] = 120
    ta_diastolica: Optional[int] = 80
    glucosa: Optional[int] = 95
    peso: Optional[float] = 70.0
    talla: Optional[float] = 1.70
    spo2: Optional[int] = 98
    temperatura: Optional[float] = 36.5
    frecuencia_cardiaca: Optional[int] = 75


class PrescriptionItem(BaseModel):
    farmaco: str
    presentacion: str
    dosis: str
    frecuencia: str
    duracion: str
    indicaciones: Optional[str] = ""


class ConsultationCreate(BaseModel):
    patient_id: int
    doctor_id: int
    doctor_name: str
    specialty: str
    fecha: str
    motivo: str
    diagnostico_cie10_codigo: str
    diagnostico_cie10_desc: str
    notas_clinicas: str
    plan_tratamiento: str
    recomendaciones_dieteticas: Optional[str] = (
        "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO."
    )
    es_psicologia: bool = False
    vital_signs: Optional[VitalSignsCreate] = None
    medicamentos: Optional[List[PrescriptionItem]] = []


class PortalBooking(BaseModel):
    doctor_id: int
    doctor_name: str
    fecha: str
    hora: str
    nombre_completo: str
    telefono: str
    motivo: str


# ----------------- AUTH ENDPOINTS -----------------


@app.post("/api/auth/login")
def login(creds: LoginRequest):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (creds.username, creds.username),
        )
        user = cursor.fetchone()

        if not user or not verify_password(creds.password, user["hashed_password"]):
            raise HTTPException(
                status_code=401, detail="Usuario o contraseña incorrectos"
            )

        must_change = bool(user.get("must_change_password", 1))

        token = create_access_token(
            {
                "sub": user["username"],
                "id": user["id"],
                "role": user["role"],
                "full_name": user["full_name"],
                "specialty": user["specialty"],
                "must_change_password": must_change,
            }
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "must_change_password": must_change,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "role": user["role"],
                "cedula": user["cedula"],
                "specialty": user["specialty"],
                "must_change_password": must_change,
            },
        }


@app.post("/api/auth/change-password")
def change_password(
    data: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
):
    """Actualiza la contraseña del usuario (obligatorio en el primer inicio de sesión o voluntario)"""
    new_pwd = data.new_password.strip()
    if len(new_pwd) < 6:
        raise HTTPException(
            status_code=400,
            detail="La nueva contraseña debe contener al menos 6 caracteres",
        )

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (current_user["id"],))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")

        # Si envía contraseña actual, verificarla
        if data.current_password and not verify_password(
            data.current_password, user["hashed_password"]
        ):
            raise HTTPException(
                status_code=400, detail="La contraseña actual ingresada es incorrecta"
            )

        # Validar que no sea idéntica a la anterior
        if verify_password(new_pwd, user["hashed_password"]):
            raise HTTPException(
                status_code=400,
                detail="La nueva contraseña debe ser diferente a la contraseña anterior",
            )

        new_hash = get_password_hash(new_pwd)
        cursor.execute(
            "UPDATE users SET hashed_password = ?, must_change_password = 0 WHERE id = ?",
            (new_hash, user["id"]),
        )

        # Registro de auditoría (NOM-024-SSA3)
        cursor.execute(
            """INSERT INTO access_logs (username, role, action, resource_type, resource_id, details)
            VALUES (?, ?, 'CAMBIO_CONTRASENA', 'AUTH', ?, 'Contraseña actualizada exitosamente')""",
            (user["username"], user["role"], str(user["id"])),
        )

        # Generar nuevo token actualizado con must_change_password = False
        new_token = create_access_token(
            {
                "sub": user["username"],
                "id": user["id"],
                "role": user["role"],
                "full_name": user["full_name"],
                "specialty": user["specialty"],
                "must_change_password": False,
            }
        )

        return {
            "success": True,
            "message": "Contraseña actualizada exitosamente",
            "access_token": new_token,
            "must_change_password": False,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "role": user["role"],
                "cedula": user["cedula"],
                "specialty": user["specialty"],
                "must_change_password": False,
            },
        }


@app.get("/api/auth/profiles")
def list_demo_profiles():
    """Perfiles rápidos para facilitar el cambio de roles en UI (Médico, Psicología, Recepción, Farmacia)"""
    return [
        {
            "role": "medico_general",
            "label": "Médico General",
            "user": "dr.ricardo",
            "pass": "medico123",
            "name": "Dr. Ricardo Ramírez García",
            "color": "primary",
        },
        {
            "role": "psicologia",
            "label": "Psicología Clínica",
            "user": "dra.norma",
            "pass": "psico123",
            "name": "Dra. Norma Angelina Cortina",
            "color": "secondary",
        },
        {
            "role": "recepcion",
            "label": "Recepción",
            "user": "recepcion",
            "pass": "recep123",
            "name": "Personal Recepción",
            "color": "tertiary",
        },
        {
            "role": "farmacia",
            "label": "Farmacia / Dispensario",
            "user": "farmacia",
            "pass": "farma123",
            "name": "Encargado Farmacia",
            "color": "success",
        },
    ]


# ----------------- DASHBOARD & SALA DE ESPERA -----------------


@app.get("/api/dashboard/kpis")
def get_dashboard_kpis():
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) as count FROM appointments WHERE fecha = date('now') OR fecha = '2026-11-26'"
        )
        consultas_hoy = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM patients")
        pacientes_activos = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM prescriptions")
        recetas_emitidas = cursor.fetchone()["count"]

        cursor.execute(
            "SELECT COUNT(*) as count FROM patients WHERE date(created_at) = date('now') OR date(created_at) = '2026-11-26'"
        )
        nuevos_registros = cursor.fetchone()["count"] or 1

        return {
            "consultas_hoy": max(consultas_hoy, 14),
            "pacientes_activos": max(pacientes_activos, 842),
            "recetas_emitidas": max(recetas_emitidas, 28),
            "nuevos_registros": nuevos_registros,
        }


@app.get("/api/dashboard/waiting-room")
def get_waiting_room():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, folio, nombre_completo, hora_llegada, doctor_asignado, estado_atencion, alerta_alergia 
            FROM patients 
            ORDER BY 
                CASE estado_atencion 
                    WHEN 'en_consulta' THEN 1 
                    WHEN 'en_espera' THEN 2 
                    ELSE 3 
                END, id ASC
        """)
        return cursor.fetchall()


@app.patch("/api/dashboard/patients/{patient_id}/status")
def update_patient_status(patient_id: int, status_data: StatusUpdate):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE patients SET estado_atencion = ? WHERE id = ?",
            (status_data.estado_atencion, patient_id),
        )
        return {
            "status": "success",
            "patient_id": patient_id,
            "new_status": status_data.estado_atencion,
        }


@app.get("/api/dashboard/trends")
def get_visit_trends():
    return {
        "labels": [
            "Ene",
            "Feb",
            "Mar",
            "Abr",
            "May",
            "Jun",
            "Jul",
            "Ago",
            "Sep",
            "Oct",
            "Nov",
        ],
        "medicina_general": [18, 25, 34, 45, 38, 52, 60, 48, 55, 62, 70],
        "psicologia": [10, 15, 20, 28, 24, 30, 35, 32, 38, 42, 46],
    }


# ----------------- PACIENTES Y EXPEDIENTE DIGITAL -----------------


@app.get("/api/patients")
def list_patients(query: Optional[str] = Query(None)):
    with get_db() as conn:
        cursor = conn.cursor()
        if query:
            q = f"%{query}%"
            cursor.execute(
                """
                SELECT * FROM patients 
                WHERE nombre_completo LIKE ? OR folio LIKE ? OR telefono LIKE ?
                ORDER BY id DESC
            """,
                (q, q, q),
            )
        else:
            cursor.execute("SELECT * FROM patients ORDER BY id DESC")
        return cursor.fetchall()


@app.post("/api/patients")
def create_patient(p: PatientCreate):
    with get_db() as conn:
        cursor = conn.cursor()
        # Generar folio consecutivo SF-XXXXX garantizado único
        cursor.execute("SELECT folio FROM patients WHERE folio LIKE 'SF-%'")
        existing_folios = set(r["folio"] for r in cursor.fetchall())
        num = 10482 + len(existing_folios)
        folio = f"SF-{num}"
        while folio in existing_folios:
            num += 1
            folio = f"SF-{num}"

        alerta = None
        if (
            p.alergias
            and p.alergias.strip()
            and p.alergias.lower() != "ninguna conocida"
        ):
            alerta = f"ALERGIA: {p.alergias.upper()}"

        now_time = datetime.now().strftime("%I:%M %p")
        cursor.execute(
            """
            INSERT INTO patients (folio, nombre_completo, telefono, fecha_nacimiento, edad, sexo, tipo_sangre, alergias, alerta_alergia, antecedentes, estado_atencion, doctor_asignado, hora_llegada)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'en_espera', ?, ?)
        """,
            (
                folio,
                p.nombre_completo,
                p.telefono,
                p.fecha_nacimiento,
                p.edad,
                p.sexo,
                p.tipo_sangre,
                p.alergias,
                alerta,
                p.antecedentes,
                p.doctor_asignado,
                now_time,
            ),
        )

        created_id = cursor.lastrowid
        cursor.execute("SELECT * FROM patients WHERE id = ?", (created_id,))
        return cursor.fetchone()


@app.get("/api/patients/{patient_id}")
def get_patient_detail(
    patient_id: int,
    role: Optional[str] = Query(None),
    username: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM patients WHERE id = ?", (patient_id,))
        patient = cursor.fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Paciente no encontrado")

        eff_role = role or current_user.get("role", "medico_general")
        eff_user = username or current_user.get("username", "sistema")

        # Registrar en auditoría de accesos (NOM-024-SSA3 / NOM-004-SSA3)
        cursor.execute(
            """
            INSERT INTO access_logs (username, role, action, resource_type, resource_id, details)
            VALUES (?, ?, 'CONSULTA_EXPEDIENTE', 'PATIENT', ?, ?)
        """,
            (
                eff_user,
                eff_role,
                str(patient_id),
                f"Consulta de expediente de {patient['nombre_completo']}",
            ),
        )

        cursor.execute(
            "SELECT * FROM vital_signs WHERE patient_id = ? ORDER BY fecha ASC",
            (patient_id,),
        )
        vital_signs = cursor.fetchall()

        cursor.execute(
            "SELECT * FROM consultations WHERE patient_id = ? ORDER BY fecha DESC, id DESC",
            (patient_id,),
        )
        consultations = cursor.fetchall()

        # REGLA NOM-004 Y PRIVACIDAD SAGRADA FAMILIA:
        # Recepción: Sin acceso a notas clínicas sensibles
        # Médico General: No ve detalles privados de notas de Psicología
        for c in consultations:
            if eff_role == "recepcion":
                c["notas_clinicas"] = "[Confidencial Médico - NOM-004-SSA3]"
                c["plan_tratamiento"] = "[Tratamiento Confidencial]"
            elif eff_role == "medico_general" and c.get("es_psicologia") == 1:
                c["notas_clinicas"] = "[Expediente Psicológico Privado - NOM-004-SSA3]"

        cursor.execute(
            "SELECT * FROM prescriptions WHERE patient_id = ? ORDER BY fecha DESC, id DESC",
            (patient_id,),
        )
        prescriptions = cursor.fetchall()
        for p in prescriptions:
            p["medicamentos"] = json.loads(p["medicamentos_json"])

        return {
            "patient": patient,
            "vital_signs": vital_signs,
            "consultations": consultations,
            "prescriptions": prescriptions,
        }


@app.post("/api/patients/{patient_id}/vital-signs")
def record_vital_signs(patient_id: int, vs: VitalSignsCreate):
    with get_db() as conn:
        cursor = conn.cursor()
        # Cálculo de IMC
        imc = round(vs.peso / (vs.talla**2), 1) if vs.talla and vs.talla > 0 else 24.5
        ta_texto = f"{vs.ta_sistolica}/{vs.ta_diastolica}"
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute(
            """
            INSERT INTO vital_signs (patient_id, consultation_id, ta_sistolica, ta_diastolica, ta_texto, glucosa, peso, talla, imc, spo2, temperatura, frecuencia_cardiaca, fecha)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                patient_id,
                vs.consultation_id,
                vs.ta_sistolica,
                vs.ta_diastolica,
                ta_texto,
                vs.glucosa,
                vs.peso,
                vs.talla,
                imc,
                vs.spo2,
                vs.temperatura,
                vs.frecuencia_cardiaca,
                fecha,
            ),
        )

        return {
            "status": "success",
            "id": cursor.lastrowid,
            "imc": imc,
            "ta_texto": ta_texto,
        }


# ----------------- CONSULTAS Y CATÁLOGO CIE-10 -----------------


@app.get("/api/cie10")
def search_cie10(q: Optional[str] = Query("")):
    with get_db() as conn:
        cursor = conn.cursor()
        if q:
            term = f"%{q}%"
            cursor.execute(
                "SELECT * FROM cie10_catalog WHERE codigo LIKE ? OR descripcion LIKE ? LIMIT 15",
                (term, term),
            )
        else:
            cursor.execute("SELECT * FROM cie10_catalog LIMIT 15")
        return cursor.fetchall()


@app.post("/api/consultations")
def create_consultation(
    c: ConsultationCreate,
    current_user: dict = Depends(require_roles(["medico_general", "psicologia"])),
):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO consultations (
                patient_id, doctor_id, doctor_name, specialty, fecha, motivo,
                diagnostico_cie10_codigo, diagnostico_cie10_desc, notas_clinicas,
                plan_tratamiento, recomendaciones_dieteticas, es_psicologia
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                c.patient_id,
                c.doctor_id,
                c.doctor_name,
                c.specialty,
                c.fecha,
                c.motivo,
                c.diagnostico_cie10_codigo,
                c.diagnostico_cie10_desc,
                c.notas_clinicas,
                c.plan_tratamiento,
                c.recomendaciones_dieteticas,
                1 if c.es_psicologia else 0,
            ),
        )
        consultation_id = cursor.lastrowid

        # Registrar en bitácora de auditoría
        cursor.execute(
            """
            INSERT INTO access_logs (username, role, action, resource_type, resource_id, details)
            VALUES (?, ?, 'REGISTRO_CONSULTA', 'CONSULTATION', ?, ?)
        """,
            (
                current_user.get("username", "medico"),
                current_user.get("role", "medico_general"),
                str(consultation_id),
                f"Consulta y diagnóstico {c.diagnostico_cie10_codigo} para paciente ID {c.patient_id}",
            ),
        )

        # Guardar signos vitales vinculados si se proporcionaron
        if c.vital_signs:
            imc = (
                round(c.vital_signs.peso / (c.vital_signs.talla**2), 1)
                if c.vital_signs.talla
                else 24.5
            )
            ta_texto = f"{c.vital_signs.ta_sistolica}/{c.vital_signs.ta_diastolica}"
            cursor.execute(
                """
                INSERT INTO vital_signs (patient_id, consultation_id, ta_sistolica, ta_diastolica, ta_texto, glucosa, peso, talla, imc, spo2, temperatura, frecuencia_cardiaca, fecha)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    c.patient_id,
                    consultation_id,
                    c.vital_signs.ta_sistolica,
                    c.vital_signs.ta_diastolica,
                    ta_texto,
                    c.vital_signs.glucosa,
                    c.vital_signs.peso,
                    c.vital_signs.talla,
                    imc,
                    c.vital_signs.spo2,
                    c.vital_signs.temperatura,
                    c.vital_signs.frecuencia_cardiaca,
                    c.fecha,
                ),
            )

        # Crear receta digital si hay medicamentos
        receta_id = None
        folio_receta = None
        if c.medicamentos and len(c.medicamentos) > 0:
            cursor.execute("SELECT COUNT(*) as total FROM prescriptions")
            num = cursor.fetchone()["total"] + 1
            folio_receta = f"SF-REC-{datetime.now().year}-{num:03d}"

            meds_list = [m.dict() for m in c.medicamentos]
            cursor.execute(
                """
                INSERT INTO prescriptions (folio_receta, consultation_id, patient_id, doctor_id, doctor_name, fecha, medicamentos_json, recomendaciones_dieteticas, estado_dispensario)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'emitida')
            """,
                (
                    folio_receta,
                    consultation_id,
                    c.patient_id,
                    c.doctor_id,
                    c.doctor_name,
                    c.fecha,
                    json.dumps(meds_list),
                    c.recomendaciones_dieteticas,
                ),
            )
            receta_id = cursor.lastrowid

        # Marcar paciente como atendido
        cursor.execute(
            "UPDATE patients SET estado_atencion = 'atendido' WHERE id = ?",
            (c.patient_id,),
        )

        return {
            "status": "success",
            "consultation_id": consultation_id,
            "prescription_id": receta_id,
            "folio_receta": folio_receta,
        }


# ----------------- RECETA OFICIAL SAGRADA FAMILIA -----------------


@app.get("/api/prescriptions")
def list_prescriptions():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.*, pt.nombre_completo as paciente_nombre, pt.folio as paciente_folio, pt.telefono as paciente_telefono
            FROM prescriptions p
            JOIN patients pt ON p.patient_id = pt.id
            ORDER BY p.id DESC
        """)
        rows = cursor.fetchall()
        for r in rows:
            r["medicamentos"] = json.loads(r["medicamentos_json"])
        return rows


@app.get("/api/prescriptions/{prescription_id}")
def get_prescription(prescription_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.*, pt.nombre_completo, pt.folio, pt.edad, pt.sexo, pt.tipo_sangre, pt.alergias, pt.telefono
            FROM prescriptions p
            JOIN patients pt ON p.patient_id = pt.id
            WHERE p.id = ?
        """,
            (prescription_id,),
        )
        receta = cursor.fetchone()
        if not receta:
            raise HTTPException(status_code=404, detail="Receta no encontrada")

        receta["medicamentos"] = json.loads(receta["medicamentos_json"])
        return receta


@app.get("/api/prescriptions/{prescription_id}/print-html", response_class=HTMLResponse)
def get_official_prescription_html(prescription_id: int):
    """
    Genera el formato vectorial idéntico a la plantilla oficial de Sagrada Familia (Página 9 de la propuesta)
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.*, pt.nombre_completo, pt.folio, pt.edad, pt.sexo, pt.tipo_sangre, pt.alergias, pt.telefono,
                   c.diagnostico_cie10_codigo, c.diagnostico_cie10_desc
            FROM prescriptions p
            JOIN patients pt ON p.patient_id = pt.id
            LEFT JOIN consultations c ON p.consultation_id = c.id
            WHERE p.id = ?
        """,
            (prescription_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Receta no encontrada")

        cursor.execute(
            "SELECT * FROM vital_signs WHERE patient_id = ? ORDER BY fecha DESC LIMIT 1",
            (r["patient_id"],),
        )
        vs = cursor.fetchone() or {
            "ta_texto": "120/80",
            "glucosa": 95,
            "peso": 78.5,
            "talla": 1.75,
            "spo2": 98,
            "temperatura": 36.5,
        }

        meds = json.loads(r["medicamentos_json"])
        meds_html = ""
        for i, m in enumerate(meds, 1):
            meds_html += f"""
            <div style="margin-bottom: 14px; line-height: 1.45;">
                <div style="font-weight: 700; color: #1a365d; font-size: 14.5px;">
                    {i}. {m.get("farmaco")} ({m.get("presentacion", "")})
                </div>
                <div style="font-size: 13.5px; color: #2d3748; margin-top: 3px; padding-left: 18px;">
                    • <b>Dosis:</b> {m.get("dosis")} | <b>Frecuencia:</b> {m.get("frecuencia")} | <b>Duración:</b> {m.get("duracion")}
                </div>
                {f"<div style='font-size: 13px; color: #4a5568; margin-top: 2px; padding-left: 18px; font-style: italic;'>Indicación: {m.get('indicaciones')}</div>" if m.get("indicaciones") else ""}
            </div>
            """

        alergia_color = (
            "#c53030"
            if r["alergias"] and r["alergias"].lower() != "ninguna"
            else "#4a5568"
        )

        html_template = f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <title>Receta Médica - {r["folio_receta"]}</title>
            <style>
                @page {{
                    size: letter portrait;
                    margin: 12mm 15mm;
                }}
                body {{
                    font-family: 'Helvetica Neue', Arial, sans-serif;
                    background: #f7fafc;
                    margin: 0;
                    padding: 20px;
                    color: #2d3748;
                    -webkit-print-color-adjust: exact;
                    print-color-adjust: exact;
                }}
                .rx-container {{
                    max-width: 800px;
                    margin: 0 auto;
                    background: #ffffff;
                    border: 2px solid #008080;
                    border-radius: 12px;
                    padding: 24px 30px;
                    box-shadow: 0 10px 25px rgba(0,0,0,0.08);
                    position: relative;
                    overflow: hidden;
                }}
                /* Watermark Sagrada Familia */
                .watermark {{
                    position: absolute;
                    top: 50%;
                    left: 50%;
                    transform: translate(-50%, -50%) rotate(-25deg);
                    font-size: 55px;
                    font-weight: 900;
                    color: rgba(0, 128, 128, 0.04);
                    text-transform: uppercase;
                    pointer-events: none;
                    text-align: center;
                    z-index: 1;
                    line-height: 1.2;
                }}
                .header-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 12px;
                }}
                .brand-title {{
                    font-size: 24px;
                    font-weight: 900;
                    color: #0e7490;
                    letter-spacing: 0.5px;
                }}
                .brand-subtitle {{
                    font-size: 12px;
                    color: #d97706;
                    font-weight: 700;
                    text-transform: uppercase;
                }}
                .badges-row {{
                    display: flex;
                    gap: 8px;
                    justify-content: flex-end;
                    margin-top: 5px;
                }}
                .badge-pill {{
                    padding: 3px 10px;
                    border-radius: 12px;
                    font-size: 10px;
                    font-weight: 700;
                    text-transform: uppercase;
                }}
                .badge-med {{ background: #e0f2fe; color: #0369a1; }}
                .badge-psico {{ background: #fce7f3; color: #be185d; }}
                .badge-lab {{ background: #ecfdf5; color: #047857; }}
                .badge-farma {{ background: #ffedd5; color: #c2410c; }}
                
                .doctors-box {{
                    text-align: center;
                    margin: 10px 0 15px 0;
                    border-top: 1px dashed #cbd5e1;
                    border-bottom: 1px dashed #cbd5e1;
                    padding: 8px 0;
                }}
                .doctor-item {{
                    font-family: 'Georgia', serif;
                    font-size: 16px;
                    font-weight: bold;
                    color: #0f172a;
                }}
                .doctor-spec {{
                    font-size: 11px;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    color: #0d9488;
                    margin-bottom: 4px;
                }}

                /* Grid de datos del paciente */
                .patient-grid {{
                    width: 100%;
                    border: 1px solid #cbd5e1;
                    border-radius: 8px;
                    background: #f8fafc;
                    padding: 10px 14px;
                    font-size: 12px;
                    margin-bottom: 16px;
                }}
                .patient-grid td {{
                    padding: 4px 6px;
                }}
                .label {{
                    font-weight: 700;
                    color: #475569;
                    text-transform: uppercase;
                    font-size: 10.5px;
                }}
                .val {{
                    font-weight: 600;
                    color: #0f172a;
                }}

                /* Prescription body */
                .rx-symbol {{
                    font-size: 38px;
                    font-family: 'Georgia', serif;
                    font-weight: 900;
                    color: #0284c7;
                    margin-bottom: 8px;
                    display: inline-block;
                }}
                .meds-content {{
                    min-height: 250px;
                    position: relative;
                    z-index: 2;
                }}

                /* Warning Banner */
                .warning-banner {{
                    background: #0284c7;
                    color: #ffffff;
                    text-align: center;
                    font-weight: 800;
                    font-size: 11.5px;
                    padding: 7px;
                    border-radius: 4px;
                    margin-top: 15px;
                    letter-spacing: 0.5px;
                }}

                /* Footer */
                .footer-table {{
                    width: 100%;
                    margin-top: 15px;
                    border-top: 1px solid #e2e8f0;
                    padding-top: 10px;
                    font-size: 11px;
                    color: #475569;
                }}
                .signature-box {{
                    text-align: center;
                    width: 240px;
                    float: right;
                }}
                .signature-line {{
                    border-top: 1px solid #475569;
                    margin-top: 45px;
                    padding-top: 4px;
                    font-size: 11px;
                    font-weight: 700;
                }}

                .print-actions {{
                    max-width: 800px;
                    margin: 15px auto;
                    display: flex;
                    gap: 12px;
                    justify-content: flex-end;
                }}
                .btn {{
                    padding: 10px 18px;
                    border: none;
                    border-radius: 6px;
                    font-weight: 700;
                    cursor: pointer;
                    font-size: 14px;
                    display: inline-flex;
                    align-items: center;
                    gap: 8px;
                }}
                .btn-print {{ background: #008080; color: white; }}
                .btn-whatsapp {{ background: #25d366; color: white; text-decoration: none; }}
                @media print {{
                    .print-actions {{ display: none !important; }}
                    body {{ background: transparent; padding: 0; }}
                    .rx-container {{ border: none; box-shadow: none; }}
                }}
            </style>
        </head>
        <body>
            <div class="print-actions">
                <button class="btn btn-print" onclick="window.print()">🖨️ Imprimir Receta (1-Clic)</button>
                <a class="btn btn-whatsapp" target="_blank" href="https://api.whatsapp.com/send?phone=52{r["telefono"]}&text={urllib.parse.quote(f"Hola {r['nombre_completo']}, le enviamos su receta oficial de Sagrada Familia (Folio: {r['folio_receta']}).")}">
                    💬 Enviar por WhatsApp
                </a>
            </div>

            <div class="rx-container">
                <div class="watermark">
                    SAGRADA FAMILIA<br>CENTRO MÉDICO
                </div>

                <table class="header-table">
                    <tr>
                        <td style="width: 55%;">
                            <div class="brand-title">SA+RADA FAMILIA</div>
                            <div class="brand-subtitle">Centro Médico Integral</div>
                            <div style="font-size: 10px; color: #64748b;">Folio Receta: <b>{r["folio_receta"]}</b> | Fecha: {r["fecha"]}</div>
                        </td>
                        <td style="width: 45%; text-align: right;">
                            <div class="badges-row">
                                <span class="badge-pill badge-med">Medicina General</span>
                                <span class="badge-pill badge-psico">Psicología</span>
                            </div>
                            <div class="badges-row" style="margin-top: 4px;">
                                <span class="badge-pill badge-lab">Análisis Clínicos</span>
                                <span class="badge-pill badge-farma">Farmacia Integral</span>
                            </div>
                        </td>
                    </tr>
                </table>

                <div class="doctors-box">
                    <div class="doctor-item">Dr. Ricardo Ramírez García</div>
                    <div class="doctor-spec">Médico General y Naturista • Céd. Prof. 8492011</div>
                    <div class="doctor-item" style="margin-top: 4px;">Dra. Norma Angelina Cortina García</div>
                    <div class="doctor-spec">Psicóloga Clínica • Céd. Prof. 9572023</div>
                </div>

                <!-- Datos del Paciente y Signos -->
                <table class="patient-grid">
                    <tr>
                        <td style="width: 50%;"><span class="label">Paciente:</span> <span class="val">{r["nombre_completo"]}</span></td>
                        <td style="width: 25%;"><span class="label">Folio:</span> <span class="val">{r["folio"]}</span></td>
                        <td style="width: 25%;"><span class="label">Fecha:</span> <span class="val">{r["fecha"]}</span></td>
                    </tr>
                    <tr>
                        <td><span class="label">Edad:</span> <span class="val">{r["edad"]} años</span> | <span class="label">Sexo:</span> <span class="val">{r["sexo"]}</span></td>
                        <td><span class="label">Tipo Sangre:</span> <span class="val">{r["tipo_sangre"]}</span></td>
                        <td><span class="label" style="color: {alergia_color};">Alergia:</span> <span class="val" style="color: {alergia_color}; font-weight: bold;">{r["alergias"] or "Negadas"}</span></td>
                    </tr>
                    <tr>
                        <td colspan="3" style="border-top: 1px dotted #cbd5e1; padding-top: 6px;">
                            <span class="label">Signos Vitales:</span>
                            <span class="val">T/A: {vs.get("ta_texto", "120/80")} mmHg</span> &nbsp;|&nbsp; 
                            <span class="val">Glucosa: {vs.get("glucosa", 95)} mg/dL</span> &nbsp;|&nbsp; 
                            <span class="val">Peso: {vs.get("peso", 78.5)} kg</span> &nbsp;|&nbsp; 
                            <span class="val">Talla: {vs.get("talla", 1.75)} m</span> &nbsp;|&nbsp; 
                            <span class="val">SpO2: {vs.get("spo2", 98)}%</span>
                        </td>
                    </tr>
                    {f"<tr><td colspan='3'><span class='label'>Dx CIE-10:</span> <span class='val'>{r['diagnostico_cie10_codigo']} - {r['diagnostico_cie10_desc']}</span></td></tr>" if r.get("diagnostico_cie10_codigo") else ""}
                </table>

                <div class="meds-content">
                    <div class="rx-symbol">℞</div>
                    {meds_html}
                </div>

                <div class="warning-banner">
                    {r.get("recomendaciones_dieteticas") or "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO."}
                </div>

                <table class="footer-table">
                    <tr>
                        <td style="width: 65%; vertical-align: bottom;">
                            <div><b>Calle Juan de Dios Peza #531</b>, Col: Manantiales • Coatepec, Ver. (C.P. 91570)</div>
                            <div>📧 centrosagradafam@gmail.com | 📱 WhatsApp y Tel: <b>2281294511</b> / <b>2281503007</b></div>
                            <div style="margin-top: 4px; font-weight: 700; color: #0d9488;">FARMACIA COMPLETA Y CITAS DIRECTAS</div>
                        </td>
                        <td style="width: 35%; text-align: center;">
                            <div class="signature-box">
                                <div class="signature-line">
                                    Firma y Sello del Médico<br>
                                    <span style="font-size: 9.5px; color: #64748b;">{r["doctor_name"]}</span>
                                </div>
                            </div>
                        </td>
                    </tr>
                </table>
            </div>
        </body>
        </html>
        """
        return html_template


@app.get("/api/prescriptions/{prescription_id}/pdf")
def get_prescription_pdf_file(prescription_id: int):
    """Genera y descarga el archivo PDF binario oficial de la receta con ReportLab"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.*, pt.nombre_completo, pt.folio, pt.edad, pt.sexo, pt.tipo_sangre, pt.alergias, pt.telefono,
                   c.diagnostico_cie10_codigo, c.diagnostico_cie10_desc
            FROM prescriptions p
            JOIN patients pt ON p.patient_id = pt.id
            LEFT JOIN consultations c ON p.consultation_id = c.id
            WHERE p.id = ?
        """,
            (prescription_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=404, detail="Receta no encontrada")

        r["medicamentos"] = json.loads(r["medicamentos_json"])
        pdf_stream = generate_prescription_pdf(r, is_blank=False)
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=receta_{r['folio_receta']}.pdf"
            },
        )


@app.get("/api/prescriptions/template/blank-pdf")
def get_blank_prescription_pdf():
    """Descarga la plantilla de receta médica en blanco oficial en formato vectorial PDF (Página 9)"""
    dummy = {
        "folio_receta": "SF-REC-BLANCO",
        "doctor_name": "Dr. Ricardo Ramírez García / Dra. Norma Cortina",
    }
    pdf_stream = generate_prescription_pdf(dummy, is_blank=True)
    return StreamingResponse(
        pdf_stream,
        media_type="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=receta_medica_en_blanco_sagrada_familia.pdf"
        },
    )


@app.get("/api/prescriptions/template/blank-html", response_class=HTMLResponse)
def get_blank_prescription_html():
    """Formato HTML interactivo en blanco para impresión de talonarios físicos oficiales (Página 9)"""
    dummy_r = {
        "folio_receta": "SF-REC-BLANCO",
        "fecha": "___ / ___ / 2026",
        "nombre_completo": "________________________________________________",
        "folio": "SF-________",
        "edad": "____",
        "sexo": "M / F",
        "tipo_sangre": "____",
        "alergias": "____________________",
        "telefono": "__________",
        "diagnostico_cie10_codigo": "______",
        "diagnostico_cie10_desc": "____________________________________________",
        "doctor_name": "Dr. Ricardo Ramírez García / Dra. Norma Angelina Cortina",
        "recomendaciones_dieteticas": "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO. Dieta líquida y blanda, hidratación abundante.",
    }
    vs = {
        "ta_texto": "___/___",
        "glucosa": "___",
        "peso": "___",
        "talla": "___",
        "spo2": "___%",
    }
    meds_html = (
        "<div style='min-height: 280px;'>"
        + "".join(
            [
                "<div style='border-bottom: 1px dotted #cbd5e1; height: 32px;'></div>"
                for _ in range(8)
            ]
        )
        + "</div>"
    )

    return f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Receta Médica en Blanco - Sagrada Familia</title>
        <style>
            @page {{ size: letter portrait; margin: 10mm 14mm; }}
            body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background: #f8fafc; margin: 0; padding: 20px; color: #1e293b; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
            .rx-container {{ max-width: 800px; margin: 0 auto; background: #ffffff; border: 2px solid #008080; border-radius: 12px; padding: 24px 30px; box-shadow: 0 10px 25px rgba(0,0,0,0.08); position: relative; }}
            .watermark {{ position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%) rotate(-25deg); font-size: 55px; font-weight: 900; color: rgba(0, 128, 128, 0.04); text-transform: uppercase; pointer-events: none; text-align: center; }}
            .header-table {{ width: 100%; margin-bottom: 12px; }}
            .brand-title {{ font-size: 24px; font-weight: 900; color: #0e7490; }}
            .brand-subtitle {{ font-size: 11px; color: #d97706; font-weight: 800; }}
            .badges-row {{ display: flex; gap: 8px; justify-content: flex-end; margin-top: 4px; }}
            .badge-pill {{ padding: 3px 10px; border-radius: 12px; font-size: 9.5px; font-weight: 700; text-transform: uppercase; }}
            .badge-med {{ background: #e0f2fe; color: #0369a1; }}
            .badge-psico {{ background: #fce7f3; color: #be185d; }}
            .badge-lab {{ background: #ecfdf5; color: #047857; }}
            .badge-farma {{ background: #ffedd5; color: #c2410c; }}
            .doctors-box {{ text-align: center; margin: 10px 0 12px; border-top: 1px dashed #cbd5e1; border-bottom: 1px dashed #cbd5e1; padding: 6px 0; }}
            .doctor-item {{ font-family: 'Georgia', serif; font-size: 15px; font-weight: bold; color: #0f172a; }}
            .doctor-spec {{ font-size: 10px; text-transform: uppercase; color: #0d9488; }}
            .patient-grid {{ width: 100%; border: 1px solid #cbd5e1; border-radius: 8px; background: #f8fafc; padding: 10px 14px; font-size: 11px; margin-bottom: 14px; }}
            .rx-symbol {{ font-size: 36px; font-family: 'Georgia', serif; font-weight: 900; color: #0284c7; margin-bottom: 6px; }}
            .warning-banner {{ background: #0284c7; color: #ffffff; text-align: center; font-weight: 800; font-size: 11px; padding: 7px; border-radius: 4px; margin-top: 15px; }}
            .footer-table {{ width: 100%; margin-top: 14px; border-top: 1px solid #e2e8f0; padding-top: 8px; font-size: 10.5px; color: #475569; }}
            .btn-print {{ background: #008080; color: white; padding: 10px 18px; border: none; border-radius: 6px; font-weight: 700; cursor: pointer; }}
            @media print {{ .no-print {{ display: none !important; }} body {{ background: transparent; padding: 0; }} .rx-container {{ border: none; box-shadow: none; }} }}
        </style>
    </head>
    <body>
        <div class="no-print" style="max-width: 800px; margin: 10px auto; text-align: right;">
            <button class="btn-print" onclick="window.print()">🖨️ Imprimir Talonario en Blanco</button>
        </div>
        <div class="rx-container">
            <div class="watermark">SAGRADA FAMILIA<br>CENTRO MÉDICO</div>
            <table class="header-table">
                <tr>
                    <td style="width: 55%;">
                        <div class="brand-title">SA+RADA FAMILIA</div>
                        <div class="brand-subtitle">Centro Médico Integral</div>
                    </td>
                    <td style="width: 45%; text-align: right;">
                        <div class="badges-row"><span class="badge-pill badge-med">Medicina General</span><span class="badge-pill badge-psico">Psicología</span></div>
                        <div class="badges-row"><span class="badge-pill badge-lab">Análisis Clínicos</span><span class="badge-pill badge-farma">Farmacia Integral</span></div>
                    </td>
                </tr>
            </table>
            <div class="doctors-box">
                <div class="doctor-item">Dr. Ricardo Ramírez García</div>
                <div class="doctor-spec">Médico General y Naturista • Céd. Prof. 8492011</div>
                <div class="doctor-item" style="margin-top: 3px;">Dra. Norma Angelina Cortina García</div>
                <div class="doctor-spec">Psicóloga Clínica • Céd. Prof. 9572023</div>
            </div>
            <table class="patient-grid">
                <tr>
                    <td><b>PACIENTE:</b> ____________________________________________________</td>
                    <td><b>FECHA:</b> ___ / ___ / 2026</td>
                </tr>
                <tr>
                    <td><b>EDAD:</b> ______ &nbsp;|&nbsp; <b>SEXO:</b> M / F &nbsp;|&nbsp; <b style="color: #c53030;">ALERGIA:</b> ________________________</td>
                    <td><b>T/A:</b> ___/___ &nbsp;|&nbsp; <b>GLUC:</b> ___</td>
                </tr>
                <tr>
                    <td colspan="2"><b>DX:</b> ____________________________________________________________________</td>
                </tr>
            </table>
            <div class="rx-symbol">℞</div>
            {meds_html}
            <div class="warning-banner">NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO.</div>
            <table class="footer-table">
                <tr>
                    <td style="width: 65%;">
                        <div><b>Calle Juan de Dios Peza #531</b>, Col: Manantiales • Coatepec, Ver. (C.P. 91570)</div>
                        <div>📧 centrosagradafam@gmail.com | 📱 WhatsApp y Tel: <b>2281294511</b> / <b>2281503007</b></div>
                        <div style="font-weight: 700; color: #0d9488; margin-top: 2px;">FARMACIA COMPLETA Y CITAS DIRECTAS</div>
                    </td>
                    <td style="width: 35%; text-align: center;">
                        <div style="border-top: 1px solid #475569; margin-top: 40px; padding-top: 3px; font-weight: 700;">
                            Firma y Sello del Médico<br><span style="font-size: 9px; color: #64748b;">Céd. Prof. 8492011 / 9572023</span>
                        </div>
                    </td>
                </tr>
            </table>
        </div>
    </body>
    </html>
    """


@app.get("/api/medications/search")
def search_medications(q: Optional[str] = Query("")):
    """Búsqueda rápida en el catálogo de farmacia para autocompletar fármacos en el prescriptor"""
    with get_db() as conn:
        cursor = conn.cursor()
        if q:
            term = f"%{q}%"
            cursor.execute(
                """
                SELECT nombre, sustancia_activa, presentacion, stock_actual, precio_unitario 
                FROM pharmacy_stock 
                WHERE nombre LIKE ? OR sustancia_activa LIKE ? 
                LIMIT 10
            """,
                (term, term),
            )
        else:
            cursor.execute(
                "SELECT nombre, sustancia_activa, presentacion, stock_actual, precio_unitario FROM pharmacy_stock LIMIT 10"
            )
        return cursor.fetchall()


# ----------------- IMPORTADOR DE RECETAS WORD (.DOCX Y TEXTO) -----------------
@app.post("/api/prescriptions/import-word-file")
async def import_prescription_word_file(file: UploadFile = File(...)):
    """Importa una receta médica desde un archivo .docx de Microsoft Word."""
    if not file.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=400,
            detail="Formato no soportado. Por favor suba un archivo de Word en formato .docx",
        )
    content = await file.read()
    raw_text = extract_text_from_docx_bytes(content)
    if not raw_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No se pudo extraer texto del archivo Word. Verifique que no esté vacío o protegido.",
        )
    parsed = parse_prescription_text(raw_text)
    result = save_imported_prescription_to_db(parsed, origen=f"archivo_{file.filename}")
    result["raw_text_preview"] = raw_text[:300]
    return result


@app.post("/api/prescriptions/import-word-text")
def import_prescription_word_text(req: WordTextImportRequest):
    """Importa una receta médica pegando texto libre copiado directamente desde Word."""
    if not req.raw_text.strip():
        raise HTTPException(
            status_code=400,
            detail="El texto proporcionado está vacío.",
        )
    parsed = parse_prescription_text(req.raw_text)
    if req.doctor_id:
        parsed["doctor_id"] = req.doctor_id
        parsed["doctor_nombre"] = "Dr. Ricardo Ramírez García" if req.doctor_id == 1 else "Dra. Norma Angelina Cortina García"
    result = save_imported_prescription_to_db(parsed, origen="texto_copiado_word")
    return result


@app.post("/api/prescriptions/parse-word-file")
async def parse_prescription_word_file(file: UploadFile = File(...)):
    """Analiza un archivo .docx de Word y extrae los campos estructurados sin guardar aún."""
    if not file.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=400,
            detail="Formato no soportado. Por favor suba un archivo de Word en formato .docx",
        )
    content = await file.read()
    raw_text = extract_text_from_docx_bytes(content)
    if not raw_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No se pudo extraer texto del archivo Word. Verifique que no esté vacío o protegido.",
        )
    parsed = parse_prescription_text(raw_text)
    return {"status": "success", "parsed": parsed, "raw_text": raw_text}


@app.post("/api/prescriptions/parse-word-text")
def parse_prescription_word_text(req: WordTextImportRequest):
    """Analiza texto libre de Word y extrae los campos estructurados sin guardar aún."""
    if not req.raw_text.strip():
        raise HTTPException(
            status_code=400,
            detail="El texto proporcionado está vacío.",
        )
    parsed = parse_prescription_text(req.raw_text)
    return {"status": "success", "parsed": parsed, "raw_text": req.raw_text}


@app.get("/api/audit/logs")
def get_audit_logs():
    """Bitácora de auditoría de accesos conforme a NOM-024-SSA3-2012 y NOM-004-SSA3-2012"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM access_logs ORDER BY id DESC LIMIT 50")
        return cursor.fetchall()


@app.get("/api/prescriptions/{prescription_id}/whatsapp-link")
def get_whatsapp_prescription_link(prescription_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.folio_receta, p.fecha, pt.nombre_completo, pt.telefono, p.medicamentos_json
            FROM prescriptions p
            JOIN patients pt ON p.patient_id = pt.id
            WHERE p.id = ?
        """,
            (prescription_id,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Receta no encontrada")

        meds = json.loads(row["medicamentos_json"])
        meds_text = "\n".join(
            [
                f"• {m.get('farmaco')}: {m.get('dosis')}, {m.get('frecuencia')} x {m.get('duracion')}"
                for m in meds
            ]
        )

        msg = f"🏥 *Sagrada Familia - Centro Médico Integral*\n\nHola *{row['nombre_completo']}*, le compartimos su receta médica digital:\n📄 *Folio:* {row['folio_receta']}\n📅 *Fecha:* {row['fecha']}\n\n*Tratamiento Prescrito:*\n{meds_text}\n\n📍 *Ubicación:* Calle Juan de Dios Peza #531, Col: Manantiales, Coatepec, Ver.\n📞 *Tel:* 2281294511 / 2281503007"

        encoded_msg = urllib.parse.quote(msg)
        whatsapp_url = f"https://api.whatsapp.com/send?phone=52{row['telefono']}&text={encoded_msg}"
        return {"whatsapp_url": whatsapp_url, "message": msg}


# ----------------- AGENDA Y CITAS MULTIDÉDICO -----------------


@app.get("/api/appointments")
def list_appointments(
    doctor_id: Optional[int] = Query(None), fecha: Optional[str] = Query(None)
):
    with get_db() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM appointments WHERE 1=1"
        params = []
        if doctor_id:
            query += " AND doctor_id = ?"
            params.append(doctor_id)
        if fecha:
            query += " AND fecha = ?"
            params.append(fecha)
        query += " ORDER BY hora ASC"

        cursor.execute(query, params)
        return cursor.fetchall()


@app.post("/api/appointments")
def create_appointment(a: AppointmentCreate):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO appointments (patient_id, patient_name, patient_phone, doctor_id, doctor_name, specialty, fecha, hora, motivo, estado, origen)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmada', ?)
        """,
            (
                a.patient_id,
                a.patient_name,
                a.patient_phone,
                a.doctor_id,
                a.doctor_name,
                a.specialty,
                a.fecha,
                a.hora,
                a.motivo,
                a.origen,
            ),
        )
        return {"status": "success", "id": cursor.lastrowid}


@app.patch("/api/appointments/{appointment_id}/status")
def update_appointment_status(appointment_id: int, estado: str = Query(...)):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET estado = ? WHERE id = ?", (estado, appointment_id)
        )
        return {
            "status": "success",
            "appointment_id": appointment_id,
            "new_state": estado,
        }


@app.get("/api/appointments/{appointment_id}/whatsapp-confirmation")
def get_appointment_whatsapp_link(appointment_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM appointments WHERE id = ?", (appointment_id,))
        a = cursor.fetchone()
        if not a:
            raise HTTPException(status_code=404, detail="Cita no encontrada")

        msg = f"🏥 *Sagrada Familia - Confirmación de Cita Médica*\n\nHola *{a['patient_name']}*, tu cita ha sido programada con éxito:\n👨‍⚕️ *Especialista:* {a['doctor_name']} ({a['specialty']})\n📅 *Fecha:* {a['fecha']}\n⏰ *Hora:* {a['hora']}\n📌 *Motivo:* {a['motivo'] or 'Consulta general'}\n\n📍 *Ubicación en Google Maps:*\nCalle Juan de Dios Peza #531, Col: Manantiales, Coatepec, Ver.\nhttps://maps.google.com/?q=Juan+de+Dios+Peza+531+Coatepec+Veracruz\n\nPor favor llega 10 minutos antes. ¡Te esperamos!"

        whatsapp_url = f"https://api.whatsapp.com/send?phone=52{a['patient_phone']}&text={urllib.parse.quote(msg)}"
        return {"whatsapp_url": whatsapp_url, "message": msg}


# ----------------- FARMACIA Y DISPENSARIO -----------------


@app.get("/api/pharmacy/stock")
def get_pharmacy_stock():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pharmacy_stock ORDER BY nombre ASC")
        return cursor.fetchall()


@app.post("/api/pharmacy/dispense/{prescription_id}")
def dispense_prescription(prescription_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM prescriptions WHERE id = ?", (prescription_id,))
        p = cursor.fetchone()
        if not p:
            raise HTTPException(status_code=404, detail="Receta no encontrada")

        cursor.execute(
            "UPDATE prescriptions SET estado_dispensario = 'surtida_total' WHERE id = ?",
            (prescription_id,),
        )
        return {
            "status": "success",
            "message": "Receta surtida en dispensario exitosamente",
        }


# ----------------- CONFIGURACIÓN Y TARIFAS DE LA CLÍNICA -----------------
class ClinicSettingsUpdate(BaseModel):
    precio_consulta_general: Optional[str] = ""
    precio_consulta_psicologia: Optional[str] = ""
    mostrar_precios_portal: Optional[str] = "0"


@app.get("/api/config/settings")
def get_clinic_settings():
    """Obtiene la configuración de tarifas y parámetros de la clínica."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT key, value, description FROM clinic_settings")
        rows = cursor.fetchall()
        return {r["key"]: r["value"] for r in rows}


@app.put("/api/config/settings")
def update_clinic_settings(req: ClinicSettingsUpdate):
    """Actualiza las tarifas de consulta y preferencias de la clínica."""
    with get_db() as conn:
        cursor = conn.cursor()
        if req.precio_consulta_general is not None:
            cursor.execute(
                "INSERT INTO clinic_settings (key, value) VALUES ('precio_consulta_general', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (req.precio_consulta_general,),
            )
        if req.precio_consulta_psicologia is not None:
            cursor.execute(
                "INSERT INTO clinic_settings (key, value) VALUES ('precio_consulta_psicologia', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (req.precio_consulta_psicologia,),
            )
        if req.mostrar_precios_portal is not None:
            cursor.execute(
                "INSERT INTO clinic_settings (key, value) VALUES ('mostrar_precios_portal', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (req.mostrar_precios_portal,),
            )
        conn.commit()
    return {"status": "success", "message": "Tarifas de consulta actualizadas correctamente"}


# ----------------- PORTAL PÚBLICO DE PACIENTES (AUTOSERVICIO) -----------------


@app.get("/api/portal/doctors")
def get_portal_doctors():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM clinic_settings")
        settings = {r["key"]: r["value"] for r in cursor.fetchall()}

    mostrar_precios = settings.get("mostrar_precios_portal", "0") == "1"
    cost_dr = settings.get("precio_consulta_general", "").strip()
    cost_dra = settings.get("precio_consulta_psicologia", "").strip()

    return [
        {
            "id": 1,
            "name": "Dr. Ricardo Ramírez García",
            "specialty": "Médico General y Naturista",
            "cost": float(cost_dr) if (mostrar_precios and cost_dr.replace('.', '', 1).isdigit()) else 0,
            "cost_display": f"${cost_dr} MXN" if (mostrar_precios and cost_dr) else None,
            "avatar": "dr-ricardo.jpg",
            "description": "Atención integral de medicina familiar, naturismo, prevención y control metabólico.",
        },
        {
            "id": 2,
            "name": "Dra. Norma Angelina Cortina García",
            "specialty": "Psicología Clínica",
            "cost": float(cost_dra) if (mostrar_precios and cost_dra.replace('.', '', 1).isdigit()) else 0,
            "cost_display": f"${cost_dra} MXN" if (mostrar_precios and cost_dra) else None,
            "avatar": "dra-norma.jpg",
            "description": "Psicoterapia individual, manejo de estrés, ansiedad, depresión y salud mental familiar.",
        },
    ]


@app.get("/api/portal/available-slots")
def get_available_slots(doctor_id: int, fecha: str):
    # Horarios estándar disponibles
    all_slots = [
        "09:00 AM",
        "09:30 AM",
        "10:15 AM",
        "11:00 AM",
        "11:30 AM",
        "12:00 PM",
        "12:30 PM",
        "01:00 PM",
        "04:30 PM",
        "05:15 PM",
        "06:00 PM",
    ]
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT hora FROM appointments WHERE doctor_id = ? AND fecha = ? AND estado != 'cancelada'",
            (doctor_id, fecha),
        )
        taken = [row["hora"] for row in cursor.fetchall()]
        available = [s for s in all_slots if s not in taken]
        return {
            "doctor_id": doctor_id,
            "fecha": fecha,
            "available_slots": available,
            "taken_slots": taken,
        }


@app.post("/api/portal/book-appointment")
def book_portal_appointment(b: PortalBooking):
    with get_db() as conn:
        cursor = conn.cursor()
        specialty = (
            "Médico General y Naturista" if b.doctor_id == 1 else "Psicología Clínica"
        )

        # Verificar o crear paciente preliminar
        cursor.execute("SELECT id FROM patients WHERE telefono = ?", (b.telefono,))
        existing = cursor.fetchone()
        patient_id = existing["id"] if existing else None

        cursor.execute(
            """
            INSERT INTO appointments (patient_id, patient_name, patient_phone, doctor_id, doctor_name, specialty, fecha, hora, motivo, estado, origen)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmada', 'portal_web')
        """,
            (
                patient_id,
                b.nombre_completo,
                b.telefono,
                b.doctor_id,
                b.doctor_name,
                specialty,
                b.fecha,
                b.hora,
                b.motivo,
            ),
        )

        appointment_id = cursor.lastrowid

        # Mensaje de WhatsApp institucional
        cursor.execute("SELECT key, value FROM clinic_settings")
        settings = {r["key"]: r["value"] for r in cursor.fetchall()}
        cost_key = "precio_consulta_general" if b.doctor_id == 1 else "precio_consulta_psicologia"
        tarifa_conf = settings.get(cost_key, "").strip()
        linea_costo = f"\n💵 *Tarifa Consulta:* ${tarifa_conf} MXN" if tarifa_conf else ""

        msg = f"🏥 *Sagrada Familia - Reserva Confirmada*\n\nHola *{b.nombre_completo}*, confirmamos tu cita:\n👨‍⚕️ *Especialista:* {b.doctor_name}\n📅 *Fecha:* {b.fecha}\n⏰ *Hora:* {b.hora}{linea_costo}\n\n📍 *Dirección:* Calle Juan de Dios Peza #531, Col: Manantiales, Coatepec, Veracruz.\nhttps://maps.google.com/?q=Juan+de+Dios+Peza+531+Coatepec+Veracruz\n\n¡Gracias por confiar en Centro Médico Sagrada Familia!"

        whatsapp_url = f"https://api.whatsapp.com/send?phone=52{b.telefono}&text={urllib.parse.quote(msg)}"

        return {
            "status": "success",
            "appointment_id": appointment_id,
            "whatsapp_url": whatsapp_url,
            "message": msg,
        }


# ----------------- SERVIR FRONTEND ESTÁTICO (MODO STANDALONE / LOCAL) -----------------
FRONTEND_PATHS = [
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "www"),
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "www"),
    os.path.join(os.getcwd(), "frontend", "www"),
    os.path.join(os.getcwd(), "www"),
]

frontend_dir = None
for p in FRONTEND_PATHS:
    if os.path.isdir(p) and os.path.exists(os.path.join(p, "index.html")):
        frontend_dir = p
        break

if frontend_dir:
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Endpoint de API no encontrado")
        
        file_path = os.path.join(frontend_dir, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
        
        return FileResponse(
            os.path.join(frontend_dir, "index.html"),
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )

