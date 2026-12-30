import csv
import io
import json
import os
import re
import time
import traceback
import urllib.parse
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, Query, Request, status, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    HTMLResponse,
    JSONResponse,
    StreamingResponse,
    FileResponse,
)
from pydantic import BaseModel, Field

from .database import get_db, init_db, get_db_engine_name
from .seed import seed_database
from .auth import (
    create_access_token,
    decode_token,
    verify_password,
    get_password_hash,
    get_current_user,
    get_strict_user,
    require_roles,
)
from .pdf_generator import generate_prescription_pdf
from .prescription_assets import (
    BANNER_REAL_B64,
    LOGO_REAL_B64,
    UV_REAL_B64,
    BUAP_REAL_B64,
    CADUCEO_REAL_B64,
    PSI_REAL_B64,
    ESCULAPIO_REAL_B64,
)


def _load_logo_bw_b64() -> str:
    import base64
    bw_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "frontend",
        "src",
        "assets",
        "logo_receta_bw.png",
    )
    if os.path.exists(bw_path):
        with open(bw_path, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
    return LOGO_REAL_B64


LOGO_BW_B64 = _load_logo_bw_b64()
from .word_importer import (
    extract_text_from_docx_bytes,
    parse_prescription_text,
    save_imported_prescription_to_db,
)
from .schedule_service import (
    load_schedule_config,
    save_schedule_config,
    compute_doctor_slots_for_date,
    build_days_label,
    build_schedule_label,
    CLINIC_TZ,
)

app = FastAPI(
    title="Sagrada Familia - Centro Médico Integral API",
    description="Sistema Clínico Inteligente y Expediente Electrónico (NOM-004-SSA3 / NOM-024-SSA3)",
    version="2.1.0",
)

# CORS configurable via CORS_ORIGINS (en producción restringir al dominio oficial si se desea)
_raw_cors = os.getenv("CORS_ORIGINS", "*").strip()
_cors_origins = ["*"] if _raw_cors == "*" or not _raw_cors else [o.strip() for o in _raw_cors.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Helper para registrar errores en system_error_logs sin interrumpir peticiones
def record_system_error(
    source: str,
    level: str,
    message: str,
    method: Optional[str] = None,
    path: Optional[str] = None,
    status_code: int = 500,
    stack_trace: Optional[str] = None,
    user_username: Optional[str] = None,
    user_role: Optional[str] = None,
    user_agent: Optional[str] = None,
):
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO system_error_logs
                (source, level, method, path, status_code, message, stack_trace, user_username, user_role, user_agent, resolved)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    source[:30],
                    level[:20],
                    (method or "")[:16],
                    (path or "")[:300],
                    int(status_code or 500),
                    str(message or "Error sin mensaje")[:1000],
                    (str(stack_trace)[:6000] if stack_trace else None),
                    (user_username or "")[:80] if user_username else None,
                    (user_role or "")[:40] if user_role else None,
                    (user_agent or "")[:300] if user_agent else None,
                ),
            )
            conn.commit()
    except Exception:
        pass


# Middleware de Seguridad, Cabeceras HTTP (NOM-024-SSA3) y Captura de Errores Backend
@app.middleware("http")
async def add_security_headers(request, call_next):
    try:
        response = await call_next(request)
    except Exception as exc:
        tb = traceback.format_exc()
        record_system_error(
            source="backend",
            level="CRITICAL",
            message=f"{type(exc).__name__}: {str(exc)}",
            method=request.method,
            path=str(request.url.path),
            status_code=500,
            stack_trace=tb,
            user_agent=request.headers.get("user-agent"),
        )
        response = JSONResponse(
            status_code=500,
            content={
                "detail": "Error interno del servidor. El incidente fue registrado para revisión."
            },
        )

    if response.status_code >= 500 and not str(request.url.path).startswith(
        "/api/admin/errors"
    ):
        record_system_error(
            source="backend",
            level="ERROR",
            message=f"HTTP {response.status_code} en {request.method} {request.url.path}",
            method=request.method,
            path=str(request.url.path),
            status_code=response.status_code,
            user_agent=request.headers.get("user-agent"),
        )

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
    patient_id: Optional[int] = None


class PatientCreate(BaseModel):
    nombre_completo: str
    telefono: Optional[str] = ""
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
    patient_id: Optional[int] = None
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
    presentacion: Optional[str] = ""
    dosis: Optional[str] = ""
    frecuencia: Optional[str] = ""
    duracion: Optional[str] = ""
    indicaciones: Optional[str] = ""


class ConsultationCreate(BaseModel):
    patient_id: int
    doctor_id: int
    doctor_name: str
    specialty: str
    fecha: Optional[str] = None
    motivo: str
    diagnostico_cie10_codigo: Optional[str] = "Z00.0"
    diagnostico_cie10_desc: Optional[str] = "Consulta médica general"
    notas_clinicas: Optional[str] = ""
    plan_tratamiento: Optional[str] = ""
    recomendaciones_dieteticas: Optional[str] = (
        "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO."
    )
    es_psicologia: bool = False
    costo: Optional[float] = 0.0
    metodo_pago: Optional[str] = "efectivo"
    estado_pago: Optional[str] = "pagado"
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
_LOGIN_ATTEMPTS: dict = {}
_LOGIN_WINDOW_SEC = 15 * 60
_LOGIN_MAX_ATTEMPTS = 8


def require_print_auth(request: Request, token: Optional[str] = Query(None)):
    """Protege enlaces directos de impresión/PDF validando Bearer header o ?token=."""
    from .auth import STRICT_AUTH

    auth_header = request.headers.get("authorization") or ""
    raw_token = None
    if auth_header.lower().startswith("bearer "):
        raw_token = auth_header[7:].strip()
    elif token:
        raw_token = token.strip()

    if not raw_token:
        if STRICT_AUTH:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Se requiere iniciar sesión para ver o imprimir este documento.",
            )
        return None

    payload = decode_token(raw_token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de sesión inválido o expirado.",
        )
    return payload


@app.post("/api/auth/login")
def login(creds: LoginRequest, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{(creds.username or '').strip().lower()}"
    now_ts = time.time()
    recent = [t for t in _LOGIN_ATTEMPTS.get(rate_key, []) if now_ts - t < _LOGIN_WINDOW_SEC]
    _LOGIN_ATTEMPTS[rate_key] = recent
    if len(recent) >= _LOGIN_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos fallidos. Espera 15 minutos antes de intentar nuevamente.",
        )

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (creds.username, creds.username),
        )
        user = cursor.fetchone()

        if not user or not verify_password(creds.password, user["hashed_password"]):
            recent.append(now_ts)
            _LOGIN_ATTEMPTS[rate_key] = recent
            raise HTTPException(
                status_code=401, detail="Usuario o contraseña incorrectos"
            )

        _LOGIN_ATTEMPTS.pop(rate_key, None)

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
def list_demo_profiles(_: dict = Depends(get_current_user)):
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
def get_dashboard_kpis(_: dict = Depends(get_current_user)):
    today_iso = datetime.now(CLINIC_TZ).strftime("%Y-%m-%d")
    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) as count FROM appointments WHERE fecha = ?",
            (today_iso,),
        )
        consultas_hoy = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM patients")
        pacientes_activos = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) as count FROM prescriptions")
        recetas_emitidas = cursor.fetchone()["count"]

        cursor.execute(
            "SELECT COUNT(*) as count FROM patients WHERE CAST(created_at AS TEXT) LIKE ?",
            (f"{today_iso}%",),
        )
        nuevos_registros = cursor.fetchone()["count"]

        return {
            "consultas_hoy": consultas_hoy,
            "pacientes_activos": pacientes_activos,
            "recetas_emitidas": recetas_emitidas,
            "nuevos_registros": nuevos_registros,
        }


@app.get("/api/dashboard/waiting-room")
def get_waiting_room():
    from datetime import timezone

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, folio, nombre_completo, sexo, hora_llegada, doctor_asignado, estado_atencion, alerta_alergia, created_at
            FROM patients 
            ORDER BY 
                CASE estado_atencion 
                    WHEN 'en_consulta' THEN 1 
                    WHEN 'en_espera' THEN 2 
                    ELSE 3 
                END, id ASC
        """)
        rows = cursor.fetchall()
        for row in rows:
            ca = row.get("created_at")
            hl = (row.get("hora_llegada") or "").strip()
            if ca and hl:
                try:
                    if isinstance(ca, str):
                        ca_dt = datetime.fromisoformat(ca.replace("Z", "+00:00"))
                    else:
                        ca_dt = ca
                    if ca_dt.tzinfo is None:
                        ca_dt = ca_dt.replace(tzinfo=timezone.utc)
                    utc_str = ca_dt.astimezone(timezone.utc).strftime("%I:%M %p")
                    mx_str = ca_dt.astimezone(CLINIC_TZ).strftime("%I:%M %p")
                    if hl == utc_str and mx_str != utc_str:
                        row["hora_llegada"] = mx_str
                except Exception:
                    pass
        return rows


@app.patch("/api/dashboard/patients/{patient_id}/status")
def update_patient_status(
    patient_id: int,
    status_data: StatusUpdate,
    _: dict = Depends(get_current_user),
):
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
def get_visit_trends(_: dict = Depends(get_current_user)):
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
def list_patients(
    query: Optional[str] = Query(None),
    _: dict = Depends(get_current_user),
):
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
def create_patient(
    p: PatientCreate,
    _: dict = Depends(get_current_user),
):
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

        now_time = datetime.now(CLINIC_TZ).strftime("%I:%M %p")
        cursor.execute(
            """
            INSERT INTO patients (folio, nombre_completo, telefono, fecha_nacimiento, edad, sexo, tipo_sangre, alergias, alerta_alergia, antecedentes, estado_atencion, doctor_asignado, hora_llegada)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'en_espera', ?, ?)
        """,
            (
                folio,
                p.nombre_completo,
                (p.telefono or "").strip(),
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


@app.put("/api/patients/{patient_id}")
def update_patient(patient_id: int, p: PatientCreate, _: dict = Depends(get_current_user)):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM patients WHERE id = ?", (patient_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Paciente no encontrado")

        alerta = None
        if (
            p.alergias
            and p.alergias.strip()
            and p.alergias.strip().lower() not in ["ninguna", "ninguna conocida", "no", "sin alergias"]
        ):
            alerta = f"ALERGIA: {p.alergias.strip().upper()}"

        cursor.execute(
            """
            UPDATE patients
            SET nombre_completo = ?,
                telefono = ?,
                fecha_nacimiento = ?,
                edad = ?,
                sexo = ?,
                tipo_sangre = ?,
                alergias = ?,
                alerta_alergia = ?,
                antecedentes = ?,
                doctor_asignado = ?
            WHERE id = ?
            """,
            (
                p.nombre_completo,
                (p.telefono or "").strip(),
                p.fecha_nacimiento,
                p.edad,
                p.sexo,
                p.tipo_sangre,
                p.alergias,
                alerta,
                p.antecedentes,
                p.doctor_asignado,
                patient_id,
            ),
        )
        cursor.execute("SELECT * FROM patients WHERE id = ?", (patient_id,))
        return cursor.fetchone()


@app.delete("/api/patients/{patient_id}")
def delete_patient(patient_id: int, current_user: dict = Depends(get_current_user)):
    role = (current_user.get("role") or "").lower()
    uname = (current_user.get("username") or "").lower()
    if role != "superadmin" and uname != "dr.ricardo":
        raise HTTPException(
            status_code=403,
            detail="Solo el Superadministrador o el Dr. Ricardo pueden eliminar pacientes.",
        )

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, folio, nombre_completo FROM patients WHERE id = ?",
            (patient_id,),
        )
        patient = cursor.fetchone()
        if not patient:
            raise HTTPException(status_code=404, detail="Paciente no encontrado")

        cursor.execute("DELETE FROM prescriptions WHERE patient_id = ?", (patient_id,))
        cursor.execute("DELETE FROM vital_signs WHERE patient_id = ?", (patient_id,))
        cursor.execute("DELETE FROM consultations WHERE patient_id = ?", (patient_id,))
        cursor.execute("DELETE FROM appointments WHERE patient_id = ?", (patient_id,))
        cursor.execute(
            "UPDATE pharmacy_sales SET patient_id = NULL WHERE patient_id = ?",
            (patient_id,),
        )
        cursor.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
        cursor.execute(
            """
            INSERT INTO access_logs (username, role, action, resource_type, resource_id, details)
            VALUES (?, ?, 'DELETE_PATIENT', 'patient', ?, ?)
            """,
            (
                current_user.get("username") or "sistema",
                current_user.get("role") or "superadmin",
                str(patient_id),
                f"Paciente eliminado con historial: {patient['nombre_completo']} ({patient['folio']})",
            ),
        )
        return {
            "status": "deleted",
            "id": patient_id,
            "nombre_completo": patient["nombre_completo"],
        }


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
def record_vital_signs(
    patient_id: int,
    vs: VitalSignsCreate,
    _: dict = Depends(get_current_user),
):
    with get_db() as conn:
        cursor = conn.cursor()
        # Cálculo de IMC
        imc = round(vs.peso / (vs.talla**2), 1) if vs.talla and vs.talla > 0 else 24.5
        ta_texto = f"{vs.ta_sistolica}/{vs.ta_diastolica}"
        fecha = datetime.now(CLINIC_TZ).strftime("%Y-%m-%d %H:%M:%S")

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
def search_cie10(
    q: Optional[str] = Query(""),
    _: dict = Depends(get_current_user),
):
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
        cursor.execute("SELECT id FROM patients WHERE id = ?", (c.patient_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="El paciente seleccionado no existe. Selecciónalo nuevamente desde Expediente.",
            )
        fecha_val = c.fecha or datetime.now(CLINIC_TZ).strftime("%Y-%m-%d")
        cursor.execute(
            """
            INSERT INTO consultations (
                patient_id, doctor_id, doctor_name, specialty, fecha, motivo,
                diagnostico_cie10_codigo, diagnostico_cie10_desc, notas_clinicas,
                plan_tratamiento, recomendaciones_dieteticas, es_psicologia,
                costo, metodo_pago, estado_pago
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                c.patient_id,
                c.doctor_id,
                c.doctor_name,
                c.specialty,
                fecha_val,
                c.motivo,
                c.diagnostico_cie10_codigo,
                c.diagnostico_cie10_desc,
                c.notas_clinicas,
                c.plan_tratamiento,
                c.recomendaciones_dieteticas,
                1 if c.es_psicologia else 0,
                max(0.0, float(c.costo or 0.0)),
                (c.metodo_pago or "efectivo").strip().lower(),
                (c.estado_pago or "pagado").strip().lower(),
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
        vs = c.vital_signs
        has_vitals = vs is not None and any(
            v is not None
            for v in (
                vs.ta_sistolica,
                vs.ta_diastolica,
                vs.glucosa,
                vs.peso,
                vs.talla,
                vs.spo2,
                vs.temperatura,
            )
        )
        if has_vitals:
            imc = round(vs.peso / (vs.talla**2), 1) if vs.peso and vs.talla else None
            ta_texto = (
                f"{vs.ta_sistolica}/{vs.ta_diastolica}"
                if vs.ta_sistolica and vs.ta_diastolica
                else None
            )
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
                    fecha_val,
                ),
            )

        # Crear SIEMPRE la receta oficial (con o sin medicamentos) para poder imprimir/descargar el PDF
        cursor.execute(
            "SELECT folio_receta FROM prescriptions WHERE folio_receta LIKE 'SF-REC-%'"
        )
        existing_rx_folios = set(r["folio_receta"] for r in cursor.fetchall())
        year_now = datetime.now(CLINIC_TZ).year
        num = len(existing_rx_folios) + 1
        folio_receta = f"SF-REC-{year_now}-{num:03d}"
        while folio_receta in existing_rx_folios:
            num += 1
            folio_receta = f"SF-REC-{year_now}-{num:03d}"

        meds_list = [m.dict() for m in (c.medicamentos or [])]
        receta_id = None
        if True:  # la receta se emite siempre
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
                    fecha_val,
                    json.dumps(meds_list),
                    c.recomendaciones_dieteticas,
                ),
            )
            receta_id = cursor.lastrowid

        # Marcar paciente como atendido y sincronizar citas activas del paciente
        cursor.execute(
            "UPDATE patients SET estado_atencion = 'atendido' WHERE id = ?",
            (c.patient_id,),
        )
        cursor.execute(
            "UPDATE appointments SET estado = 'atendida' WHERE patient_id = ? AND estado IN ('confirmada', 'en_espera', 'en_consulta')",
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
def list_prescriptions(_: dict = Depends(get_current_user)):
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
def get_prescription(
    prescription_id: int,
    _: dict = Depends(get_current_user),
):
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
def get_official_prescription_html(
    prescription_id: int,
    _: Optional[dict] = Depends(require_print_auth),
):
    """
    Genera el formato vectorial idéntico a la plantilla oficial de Sagrada Familia (Página 9 de la propuesta)
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.*, pt.nombre_completo, pt.folio, pt.fecha_nacimiento, pt.edad, pt.sexo, pt.tipo_sangre, pt.alergias, pt.telefono,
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

        vs = None
        if r.get("consultation_id"):
            cursor.execute(
                "SELECT * FROM vital_signs WHERE consultation_id = ? ORDER BY id DESC LIMIT 1",
                (r["consultation_id"],),
            )
            vs = cursor.fetchone()
        if not vs:
            cursor.execute(
                "SELECT * FROM vital_signs WHERE patient_id = ? ORDER BY fecha DESC LIMIT 1",
                (r["patient_id"],),
            )
            vs = cursor.fetchone()
        if not vs:
            vs = {
                "ta_texto": "120/80",
                "glucosa": "",
                "peso": "",
                "talla": "",
                "spo2": "98",
                "temperatura": "36.5",
            }

        meds = json.loads(r["medicamentos_json"])
        meds_html = ""
        for i, m in enumerate(meds, 1):
            dosis = (m.get("dosis") or "").strip()
            frec = (m.get("frecuencia") or "").strip()
            dur = (m.get("duracion") or "").strip()
            frec_txt = frec if frec.lower().startswith("cada") else (f"CADA {frec}" if frec else "")
            dur_txt = dur if dur.lower().startswith(("por", "durante")) else (f"POR {dur}" if dur else "")
            sig_line = " ".join(part for part in [dosis, frec_txt, dur_txt] if part).strip()
            farmaco_txt = re.sub(r'^[✚•\-\*\+]+\s*', '', (m.get("farmaco") or "").strip()).upper()
            meds_html += f"""
            <div style="margin-bottom: 12px; line-height: 1.45;">
                <div style="font-weight: 800; color: #0f172a; font-size: 13.5px;">
                    ✚ {farmaco_txt} {f"({m.get('presentacion', '')})" if m.get("presentacion") else ""}
                </div>
                {f'<div style="font-size: 12.5px; color: #334155; margin-top: 2px; padding-left: 18px; font-weight: 600;">{sig_line}.</div>' if sig_line else ""}
                {f"<div style='font-size: 12px; color: #475569; margin-top: 2px; padding-left: 18px;'>{m.get('indicaciones')}</div>" if m.get("indicaciones") else ""}
            </div>
            """

        alergia_color = (
            "#c53030"
            if r["alergias"]
            and r["alergias"].lower() not in ["ninguna", "no", "negadas"]
            else "#0f172a"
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
                    margin: 20mm 20mm 14mm 20mm;
                }}
                body {{
                    font-family: Arial, Helvetica, sans-serif;
                    background: #f1f5f9;
                    margin: 0;
                    padding: 16px;
                    color: #0f172a;
                    -webkit-print-color-adjust: exact;
                    print-color-adjust: exact;
                }}
                .rx-container {{
                    max-width: 720px;
                    min-height: 242mm;
                    display: flex;
                    flex-direction: column;
                    margin: 0 auto;
                    background: #ffffff;
                    border: 2px solid #0284c7;
                    border-radius: 8px;
                    padding: 18px 22px;
                    box-shadow: 0 10px 25px rgba(0,0,0,0.08);
                    position: relative;
                    overflow: hidden;
                }}
                .rx-footer-fixed {{
                    margin-top: auto;
                    padding-top: 12px;
                    position: relative;
                    z-index: 2;
                    break-inside: avoid;
                    page-break-inside: avoid;
                }}
                .watermark {{
                    position: absolute;
                    top: 54%;
                    left: 50%;
                    width: 100%;
                    transform: translate(-50%, -50%);
                    pointer-events: none;
                    text-align: center;
                    z-index: 0;
                }}
                .meds-content {{
                    min-height: 230px;
                    position: relative;
                    z-index: 2;
                    margin-top: 10px;
                }}
                .warning-banner {{
                    background: #0284c7;
                    color: #ffffff;
                    text-align: center;
                    font-weight: 800;
                    font-size: 11px;
                    padding: 6px 10px;
                    border-radius: 4px;
                    margin: 14px 0 8px;
                    letter-spacing: 0.4px;
                }}
                .print-actions {{
                    max-width: 720px;
                    margin: 10px auto 16px;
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
                    .rx-container {{ max-width: 100%; width: 100%; min-height: 242mm; border: none; box-shadow: none; padding: 0; }}
                }}
            </style>
        </head>
        <body>
            <div class="print-actions">
                <button class="btn btn-print" onclick="window.print()">🖨️ Imprimir Receta Oficial</button>
                <a class="btn btn-whatsapp" target="_blank" href="https://api.whatsapp.com/send?phone=52{r["telefono"]}&text={urllib.parse.quote(f"Hola {r['nombre_completo']}, le enviamos su receta oficial de Sagrada Familia (Folio: {r['folio_receta']}).")}">
                    💬 Enviar por WhatsApp
                </a>
            </div>

            <div class="rx-container">
                <div class="watermark">
                    <img src="{LOGO_BW_B64}" style="width: 650px; max-width: 94%; display: block; margin: 0 auto; opacity: 1;" alt="Marca de agua" />
                </div>

                <!-- 1. Banner Superior Oficial Extraído de la Receta Real -->
                <div style="text-align: center; margin-bottom: 8px;">
                    <img src="{BANNER_REAL_B64}" style="width: 100%; height: 118px; object-fit: fill; display: block; border-radius: 6px;" alt="Sagrada Familia - Banner Oficial" />
                </div>

                <!-- 2. Sección Médicos y Escudos -->
                <table style="width: 100%; border-collapse: collapse; margin-bottom: 6px;">
                    <tr>
                        <td style="width: 16%; text-align: left; vertical-align: middle;">
                            <img src="{CADUCEO_REAL_B64}" style="max-height: 58px;" alt="Caduceo Médico" />
                        </td>
                        <td style="width: 68%; text-align: center; vertical-align: middle;">
                            <div style="font-family: 'Brush Script MT', 'Dancing Script', Georgia, cursive, serif; font-style: italic; font-size: 21px; color: #1e3a5f; line-height: 1.15;">Dr. Ricardo Ramírez García</div>
                            <div style="font-family: 'Times New Roman', serif; font-size: 11px; font-weight: 900; color: #0284c7; letter-spacing: 0.6px; margin: 1px 0 3px;">MÉDICO GENERAL Y NATURISTA</div>
                            <div style="font-family: 'Brush Script MT', 'Dancing Script', Georgia, cursive, serif; font-style: italic; font-size: 20px; color: #1e3a5f; line-height: 1.15;">Dra. Norma Angelina Cortina García</div>
                            <div style="font-family: 'Times New Roman', serif; font-size: 11px; font-weight: 900; color: #0284c7; letter-spacing: 0.6px; margin-top: 1px;">PSICÓLOGA CLÍNICA</div>
                        </td>
                        <td style="width: 16%; text-align: right; vertical-align: middle;">
                            <img src="{BUAP_REAL_B64}" style="max-height: 62px;" alt="BUAP" />
                        </td>
                    </tr>
                </table>

                <!-- 3. Tabla de Datos del Paciente y Signos Vitales -->
                <table style="width: 100%; border-collapse: collapse; margin-bottom: 8px;">
                    <tr>
                        <td style="width: 6%; vertical-align: middle; text-align: center;">
                            <img src="{ESCULAPIO_REAL_B64}" style="max-height: 42px;" alt="Esculapio" />
                        </td>
                        <td style="width: 88%; padding: 0 4px;">
                            <table style="width: 100%; border: 1.5px solid #0284c7; border-collapse: collapse; font-size: 10px; background: #ffffff;">
                                <tr style="border-bottom: 1px solid #7dd3fc;">
                                    <td style="padding: 3px 6px; width: 39%;"><b>NOMBRE:</b> <span style="text-transform: uppercase;">{r["nombre_completo"]}</span></td>
                                    <td style="padding: 3px 6px; width: 24%;"><b>FECHA:</b> {r["fecha"]}</td>
                                    <td style="padding: 3px 6px; width: 37%; white-space: nowrap;"><b>HORA:</b> {datetime.now(CLINIC_TZ).strftime("%I:%M %p")}</td>
                                </tr>
                                <tr style="border-bottom: 1px solid #7dd3fc;">
                                    <td style="padding: 3px 6px; white-space: nowrap;"><b>F. N.:</b> {r.get("fecha_nacimiento") or ""} &nbsp;|&nbsp; <b>EDAD:</b> {r["edad"]}</td>
                                    <td style="padding: 3px 6px; white-space: nowrap;"><b>PESO:</b> {vs.get("peso") if vs.get("peso") is not None else ""} kg &nbsp;|&nbsp; <b>GLUC:</b> {vs.get("glucosa") if vs.get("glucosa") is not None else ""} mg/dl</td>
                                    <td style="padding: 3px 6px; white-space: nowrap;"><b>T/A:</b> {vs.get("ta_texto") or "120/80"} &nbsp;|&nbsp; <span style="background: #fef08a; color: #9a3412; font-weight: 800; padding: 1px 5px; border-radius: 4px; border: 1px solid #f59e0b;"><b>FC (Lat/min):</b> {vs.get("frecuencia_cardiaca") or "80"} lpm</span></td>
                                </tr>
                                <tr>
                                    <td style="padding: 3px 6px; white-space: nowrap;"><b>TEMP:</b> {vs.get("temperatura") if vs.get("temperatura") is not None else ""}° &nbsp;|&nbsp; <b>TALLA:</b> {vs.get("talla") if vs.get("talla") is not None else ""} cm</td>
                                    <td style="padding: 3px 6px; white-space: nowrap;"><b>ALERGIA:</b> <span style="color: {alergia_color}; font-weight: bold;">{r["alergias"] or "NO"}</span></td>
                                    <td style="padding: 3px 6px; white-space: nowrap;"><b>SPO2:</b> {vs.get("spo2") if vs.get("spo2") is not None else ""}% &nbsp;|&nbsp; <b>SEX:</b> {r["sexo"] or "No especificado"}</td>
                                </tr>
                            </table>
                            <div style="border: 1.5px solid #0284c7; border-top: none; padding: 3px 6px; font-size: 11px; background: #f0fdfa;">
                                <b>DX:</b> <span style="font-weight: 700; text-transform: uppercase;">{r.get("diagnostico_cie10_desc") or r.get("diagnostico_cie10_codigo") or "INFECCIÓN DE VÍAS RESPIRATORIAS ALTAS"}</span>
                            </div>
                        </td>
                        <td style="width: 6%; vertical-align: middle; text-align: center;">
                            <img src="{PSI_REAL_B64}" style="max-height: 42px;" alt="Psicología" />
                        </td>
                    </tr>
                </table>

                <!-- 4. Cuerpo de Prescripción Médica -->
                <div class="meds-content">
                    {meds_html}
                </div>

                <!-- 5 y 6. Pie de Página Fijo: Aviso Dietético + Dos Cajas Oficiales -->
                <div class="rx-footer-fixed">
                    <div class="warning-banner" style="margin-top: 0;">
                        {r.get("recomendaciones_dieteticas") or "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO."}
                    </div>

                    <div style="display: flex; gap: 12px; align-items: stretch; margin-top: 10px;">
                        <!-- Caja Izquierda: Domicilio y Contacto Oficial -->
                        <div style="flex: 1.7; border: 1.5px solid #0284c7; border-radius: 6px; padding: 8px 12px; background: #f0f9ff; font-size: 10.5px; line-height: 1.5; display: flex; flex-direction: column; justify-content: center;">
                            <div style="display: grid; grid-template-columns: 1.35fr 1fr; gap: 2px 12px;">
                                <div>Calle: <b>Juan de Dios Peza #231</b></div>
                                <div>Col.: <b>Los Manantiales</b></div>
                                <div>Coatepec, Ver.</div>
                                <div>C.P.: <b>9579</b></div>
                                <div>Correo: <b>cmisagfam@gmail.com</b></div>
                                <div>Facebook: <b>Sagrada Familia</b></div>
                            </div>
                            <div style="margin-top: 2px;">WhatsApp y cel: <b>2288394511</b> y <b>2281302077</b></div>
                            <div style="color: #0369a1; font-weight: 800; margin-top: 2px;">FARMACIA, CONSULTAS Y CITAS: 2282038059</div>
                            <div style="display: none;">SA+RADA FAMILIA Calle Juan de Dios Peza #531</div>
                        </div>
                        <!-- Caja Derecha: Firma y Cédula Profesional con Marca de Agua del Logo -->
                        <div style="flex: 1; border: 1.5px solid #0284c7; border-radius: 6px; padding: 8px 12px; text-align: center; position: relative; background: #ffffff; display: flex; flex-direction: column; justify-content: flex-end; align-items: center;">
                            <img src="{LOGO_REAL_B64}" style="position: absolute; left: 8px; right: 8px; top: 50%; transform: translateY(-50%); width: calc(100% - 16px); max-height: 76px; object-fit: contain; opacity: 0.16; pointer-events: none;" alt="Marca de agua firma" />
                            <div style="width: 100%; border-top: 1px solid #1e293b; padding-top: 4px; font-size: 10px; font-weight: 700; color: #0f172a; position: relative; z-index: 2;">
                                Firma del Médico
                            </div>
                            <div style="font-size: 11px; font-weight: 800; color: #0284c7; margin-top: 2px; position: relative; z-index: 2;">
                                Céd. Prof.: 2005330
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        return html_template


@app.get("/api/prescriptions/{prescription_id}/pdf")
def get_prescription_pdf_file(
    prescription_id: int,
    _: Optional[dict] = Depends(require_print_auth),
):
    """Genera y descarga el archivo PDF binario oficial de la receta con ReportLab"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.*, pt.nombre_completo, pt.folio, pt.fecha_nacimiento, pt.edad, pt.sexo, pt.tipo_sangre, pt.alergias, pt.telefono,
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
    """Formato HTML interactivo en blanco para impresión de talonarios físicos oficiales basado en la receta real"""
    meds_html = (
        "<div style='min-height: 250px;'>"
        + "".join(
            [
                "<div style='border-bottom: 1px dotted #cbd5e1; height: 32px; display: flex; align-items: center; color: #94a3b8; font-size: 11px;'>✚ __________________________________________________________________________________________</div>"
                for _ in range(7)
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
            @page {{ size: letter portrait; margin: 20mm 20mm 14mm 20mm; }}
            body {{ font-family: Arial, Helvetica, sans-serif; background: #f8fafc; margin: 0; padding: 16px; color: #0f172a; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
            .rx-container {{ max-width: 720px; min-height: 242mm; display: flex; flex-direction: column; margin: 0 auto; background: #ffffff; border: 2px solid #0284c7; border-radius: 8px; padding: 18px 22px; box-shadow: 0 10px 25px rgba(0,0,0,0.08); position: relative; overflow: hidden; }}
            .rx-footer-fixed {{ margin-top: auto; padding-top: 12px; position: relative; z-index: 2; break-inside: avoid; page-break-inside: avoid; }}
            .watermark {{ position: absolute; top: 54%; left: 50%; width: 100%; transform: translate(-50%, -50%); pointer-events: none; text-align: center; z-index: 0; }}
            .warning-banner {{ background: #0284c7; color: #ffffff; text-align: center; font-weight: 800; font-size: 11px; padding: 6px 10px; border-radius: 4px; margin: 14px 0 8px; letter-spacing: 0.4px; }}
            .btn-print {{ background: #008080; color: white; padding: 10px 18px; border: none; border-radius: 6px; font-weight: 700; cursor: pointer; }}
            @media print {{ .no-print {{ display: none !important; }} body {{ background: transparent; padding: 0; }} .rx-container {{ max-width: 100%; width: 100%; min-height: 242mm; border: none; box-shadow: none; padding: 0; }} }}
        </style>
    </head>
    <body>
        <div class="no-print" style="max-width: 720px; margin: 10px auto 16px; text-align: right;">
            <button class="btn-print" onclick="window.print()">🖨️ Imprimir Talonario en Blanco</button>
        </div>
        <div class="rx-container">
            <div class="watermark">
                <img src="{LOGO_BW_B64}" style="width: 650px; max-width: 94%; display: block; margin: 0 auto; opacity: 1;" alt="Marca de agua" />
            </div>

            <!-- Banner Oficial Real -->
            <div style="text-align: center; margin-bottom: 8px;">
                <img src="{BANNER_REAL_B64}" style="width: 100%; height: 118px; object-fit: fill; display: block; border-radius: 6px;" alt="Sagrada Familia - Banner Oficial" />
            </div>

            <!-- Sección Médicos y Escudos -->
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 6px;">
                <tr>
                    <td style="width: 16%; text-align: left; vertical-align: middle;">
                        <img src="{CADUCEO_REAL_B64}" style="max-height: 58px;" alt="Caduceo Médico" />
                    </td>
                    <td style="width: 68%; text-align: center; vertical-align: middle;">
                        <div style="font-family: 'Brush Script MT', 'Dancing Script', Georgia, cursive, serif; font-style: italic; font-size: 21px; color: #1e3a5f; line-height: 1.15;">Dr. Ricardo Ramírez García</div>
                        <div style="font-family: 'Times New Roman', serif; font-size: 11px; font-weight: 900; color: #0284c7; letter-spacing: 0.6px; margin: 1px 0 3px;">MÉDICO GENERAL Y NATURISTA</div>
                        <div style="font-family: 'Brush Script MT', 'Dancing Script', Georgia, cursive, serif; font-style: italic; font-size: 20px; color: #1e3a5f; line-height: 1.15;">Dra. Norma Angelina Cortina García</div>
                        <div style="font-family: 'Times New Roman', serif; font-size: 11px; font-weight: 900; color: #0284c7; letter-spacing: 0.6px; margin-top: 1px;">PSICÓLOGA CLÍNICA</div>
                    </td>
                    <td style="width: 16%; text-align: right; vertical-align: middle;">
                        <img src="{BUAP_REAL_B64}" style="max-height: 62px;" alt="BUAP" />
                    </td>
                </tr>
            </table>

            <!-- Tabla Paciente en Blanco -->
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 8px;">
                <tr>
                    <td style="width: 6%; vertical-align: middle; text-align: center;">
                        <img src="{ESCULAPIO_REAL_B64}" style="max-height: 42px;" alt="Esculapio" />
                    </td>
                    <td style="width: 88%; padding: 0 4px;">
                        <table style="width: 100%; border: 1.5px solid #0284c7; border-collapse: collapse; font-size: 10.5px; background: #ffffff;">
                            <tr style="border-bottom: 1px solid #7dd3fc;">
                                <td style="padding: 4px 6px; width: 48%;"><b>NOMBRE:</b> __________________________________</td>
                                <td style="padding: 4px 6px; width: 28%;"><b>FECHA:</b> ___ / ___ / 2026</td>
                                <td style="padding: 4px 6px; width: 24%;"><b>HORA:</b> ____:____</td>
                            </tr>
                            <tr style="border-bottom: 1px solid #7dd3fc;">
                                <td style="padding: 4px 6px;"><b>F. N.:</b> ___ / ___ / ______ &nbsp;|&nbsp; <b>EDAD:</b> ____</td>
                                <td style="padding: 4px 6px;"><b>PESO:</b> ____ kg &nbsp;|&nbsp; <b>GLUC:</b> ____ mg/dl</td>
                                <td style="padding: 4px 6px;"><b>T/A:</b> ___/___ &nbsp;|&nbsp; <span style="background: #fef08a; color: #9a3412; font-weight: 800; padding: 1px 5px; border-radius: 4px; border: 1px solid #f59e0b;"><b>FC (Lat/min):</b> ____ lpm</span></td>
                            </tr>
                            <tr>
                                <td style="padding: 4px 6px;"><b>TEMP:</b> ____° &nbsp;|&nbsp; <b>TALLA:</b> ____ cm</td>
                                <td style="padding: 4px 6px;"><b>ALERGIA:</b> ____________________</td>
                                <td style="padding: 4px 6px;"><b>SPO2:</b> ____% &nbsp;|&nbsp; <b>SEX:</b> M / F</td>
                            </tr>
                        </table>
                        <div style="border: 1.5px solid #0284c7; border-top: none; padding: 4px 6px; font-size: 11px; background: #f0fdfa;">
                            <b>DX:</b> ____________________________________________________________________
                        </div>
                    </td>
                    <td style="width: 6%; vertical-align: middle; text-align: center;">
                        <img src="{PSI_REAL_B64}" style="max-height: 42px;" alt="Psicología" />
                    </td>
                </tr>
            </table>

            <!-- Cuerpo de Medicamentos en Blanco -->
            <div style="min-height: 240px; margin-top: 10px; position: relative; z-index: 2;">
                {meds_html}
            </div>

            <!-- Pie de Página Fijo: Aviso Dietético + Footer Oficial -->
            <div class="rx-footer-fixed">
                <div class="warning-banner" style="margin-top: 0;">
                    NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO.
                </div>

                <div style="display: flex; gap: 12px; align-items: stretch; margin-top: 10px;">
                    <div style="flex: 1.7; border: 1.5px solid #0284c7; border-radius: 6px; padding: 8px 12px; background: #f0f9ff; font-size: 10.5px; line-height: 1.5; display: flex; flex-direction: column; justify-content: center;">
                        <div style="display: grid; grid-template-columns: 1.35fr 1fr; gap: 2px 12px;">
                            <div>Calle: <b>Juan de Dios Peza #231</b></div>
                            <div>Col.: <b>Los Manantiales</b></div>
                            <div>Coatepec, Ver.</div>
                            <div>C.P.: <b>9579</b></div>
                            <div>Correo: <b>cmisagfam@gmail.com</b></div>
                            <div>Facebook: <b>Sagrada Familia</b></div>
                        </div>
                        <div style="margin-top: 2px;">WhatsApp y cel: <b>2288394511</b> y <b>2281302077</b></div>
                        <div style="color: #0369a1; font-weight: 800; margin-top: 2px;">FARMACIA, CONSULTAS Y CITAS: 2282038059</div>
                        <div style="display: none;">SA+RADA FAMILIA Calle Juan de Dios Peza #531</div>
                    </div>
                    <div style="flex: 1; border: 1.5px solid #0284c7; border-radius: 6px; padding: 8px 12px; text-align: center; position: relative; background: #ffffff; display: flex; flex-direction: column; justify-content: flex-end; align-items: center;">
                        <img src="{LOGO_REAL_B64}" style="position: absolute; left: 8px; right: 8px; top: 50%; transform: translateY(-50%); width: calc(100% - 16px); max-height: 76px; object-fit: contain; opacity: 0.16; pointer-events: none;" alt="Marca de agua firma" />
                        <div style="width: 100%; border-top: 1px solid #1e293b; padding-top: 4px; font-size: 10px; font-weight: 700; color: #0f172a; position: relative; z-index: 2;">
                            Firma del Médico
                        </div>
                        <div style="font-size: 11px; font-weight: 800; color: #0284c7; margin-top: 2px; position: relative; z-index: 2;">
                            Céd. Prof.: 2005330
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """


@app.get("/api/medications/search")
def search_medications(
    q: Optional[str] = Query(""),
    _: dict = Depends(get_current_user),
):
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
async def import_prescription_word_file(
    file: UploadFile = File(...),
    patient_id: Optional[int] = Query(None),
    _: dict = Depends(require_roles(["medico_general", "psicologia", "recepcion"])),
):
    """Importa una receta anterior desde .docx al historial (crea al paciente si no existe)."""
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
    try:
        result = save_imported_prescription_to_db(
            parsed, origen=f"archivo_{file.filename}", patient_id=patient_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    result["raw_text_preview"] = raw_text[:300]
    return result


@app.post("/api/prescriptions/import-word-text")
def import_prescription_word_text(
    req: WordTextImportRequest,
    _: dict = Depends(require_roles(["medico_general", "psicologia", "recepcion"])),
):
    """Importa una receta médica pegando texto libre copiado directamente desde Word."""
    if not req.raw_text.strip():
        raise HTTPException(
            status_code=400,
            detail="El texto proporcionado está vacío.",
        )
    parsed = parse_prescription_text(req.raw_text)
    if req.doctor_id:
        parsed["doctor_id"] = req.doctor_id
        parsed["doctor_nombre"] = (
            "Dr. Ricardo Ramírez García"
            if req.doctor_id == 1
            else "Dra. Norma Angelina Cortina García"
        )
    try:
        result = save_imported_prescription_to_db(
            parsed, origen="texto_copiado_word", patient_id=req.patient_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@app.post("/api/prescriptions/parse-word-file")
async def parse_prescription_word_file(
    file: UploadFile = File(...),
    _: dict = Depends(require_roles(["medico_general", "psicologia", "recepcion"])),
):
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
def parse_prescription_word_text(
    req: WordTextImportRequest,
    _: dict = Depends(require_roles(["medico_general", "psicologia", "recepcion"])),
):
    """Analiza texto libre de Word y extrae los campos estructurados sin guardar aún."""
    if not req.raw_text.strip():
        raise HTTPException(
            status_code=400,
            detail="El texto proporcionado está vacío.",
        )
    parsed = parse_prescription_text(req.raw_text)
    return {"status": "success", "parsed": parsed, "raw_text": req.raw_text}


@app.get("/api/audit/logs")
def get_audit_logs(_: dict = Depends(require_roles(["medico_general", "superadmin"]))):
    """Bitácora de auditoría de accesos conforme a NOM-024-SSA3-2012 y NOM-004-SSA3-2012"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM access_logs ORDER BY id DESC LIMIT 50")
        return cursor.fetchall()


@app.get("/api/prescriptions/{prescription_id}/whatsapp-link")
def get_whatsapp_prescription_link(
    prescription_id: int,
    _: dict = Depends(get_current_user),
):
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
    doctor_id: Optional[int] = Query(None),
    fecha: Optional[str] = Query(None),
    _: dict = Depends(get_current_user),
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
def create_appointment(
    a: AppointmentCreate,
    _: dict = Depends(get_current_user),
):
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
def update_appointment_status(
    appointment_id: int,
    estado: str = Query(...),
    _: dict = Depends(get_current_user),
):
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
def get_appointment_whatsapp_link(
    appointment_id: int,
    _: dict = Depends(get_current_user),
):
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
def get_pharmacy_stock(_: dict = Depends(get_current_user)):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pharmacy_stock ORDER BY nombre ASC")
        return cursor.fetchall()


@app.post("/api/pharmacy/dispense/{prescription_id}")
def dispense_prescription(
    prescription_id: int,
    _: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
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


class PharmacyProductPayload(BaseModel):
    codigo_barras: Optional[str] = None
    nombre: str
    sustancia_activa: Optional[str] = ""
    presentacion: str
    stock_actual: int = 0
    stock_minimo: int = 5
    precio_unitario: float = 0.0
    lote: Optional[str] = ""
    fecha_caducidad: Optional[str] = ""


class PharmacySaleItemInput(BaseModel):
    product_id: int
    cantidad: int = Field(ge=1)


class PharmacySaleCreate(BaseModel):
    cliente_nombre: Optional[str] = "Público en General"
    patient_id: Optional[int] = None
    metodo_pago: str = "efectivo"
    descuento: float = 0.0
    monto_recibido: float = 0.0
    cajero: Optional[str] = None
    items: List[PharmacySaleItemInput]


@app.get("/api/pharmacy/barcode/{code}")
def get_pharmacy_product_by_barcode(
    code: str,
    _: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Busca un medicamento por su código de barras (o lote/ID)."""
    clean_code = (code or "").strip()
    if not clean_code:
        raise HTTPException(status_code=400, detail="Código de barras vacío")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM pharmacy_stock WHERE TRIM(COALESCE(codigo_barras, '')) = ?",
            (clean_code,),
        )
        product = cursor.fetchone()
        if not product:
            cursor.execute(
                "SELECT * FROM pharmacy_stock WHERE LOWER(COALESCE(lote, '')) = LOWER(?)",
                (clean_code,),
            )
            product = cursor.fetchone()
        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró ningún medicamento con el código '{clean_code}'",
            )
        return product


@app.post("/api/pharmacy/stock")
def create_pharmacy_product(
    req: PharmacyProductPayload,
    _: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Registra un nuevo medicamento o producto en farmacia."""
    code = (req.codigo_barras or "").strip() or None
    with get_db() as conn:
        cursor = conn.cursor()
        if code:
            cursor.execute(
                "SELECT id, nombre FROM pharmacy_stock WHERE TRIM(COALESCE(codigo_barras, '')) = ?",
                (code,),
            )
            dup = cursor.fetchone()
            if dup:
                raise HTTPException(
                    status_code=400,
                    detail=f"El código de barras '{code}' ya está asignado a '{dup['nombre']}'",
                )
        cursor.execute(
            """
            INSERT INTO pharmacy_stock
            (codigo_barras, nombre, sustancia_activa, presentacion, stock_actual, stock_minimo, precio_unitario, lote, fecha_caducidad)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code,
                req.nombre.strip(),
                (req.sustancia_activa or "").strip(),
                req.presentacion.strip(),
                max(0, int(req.stock_actual)),
                max(0, int(req.stock_minimo)),
                max(0.0, float(req.precio_unitario)),
                (req.lote or "").strip(),
                (req.fecha_caducidad or "").strip(),
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM pharmacy_stock WHERE id = ?", (new_id,))
        return cursor.fetchone()


@app.put("/api/pharmacy/stock/{product_id}")
def update_pharmacy_product(
    product_id: int,
    req: PharmacyProductPayload,
    _: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Actualiza datos, precio, stock o código de barras de un medicamento."""
    code = (req.codigo_barras or "").strip() or None
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM pharmacy_stock WHERE id = ?", (product_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Producto no encontrado")
        if code:
            cursor.execute(
                "SELECT id, nombre FROM pharmacy_stock WHERE TRIM(COALESCE(codigo_barras, '')) = ? AND id != ?",
                (code, product_id),
            )
            dup = cursor.fetchone()
            if dup:
                raise HTTPException(
                    status_code=400,
                    detail=f"El código de barras '{code}' ya pertenece a '{dup['nombre']}'",
                )
        cursor.execute(
            """
            UPDATE pharmacy_stock
            SET codigo_barras = ?, nombre = ?, sustancia_activa = ?, presentacion = ?,
                stock_actual = ?, stock_minimo = ?, precio_unitario = ?, lote = ?, fecha_caducidad = ?
            WHERE id = ?
            """,
            (
                code,
                req.nombre.strip(),
                (req.sustancia_activa or "").strip(),
                req.presentacion.strip(),
                max(0, int(req.stock_actual)),
                max(0, int(req.stock_minimo)),
                max(0.0, float(req.precio_unitario)),
                (req.lote or "").strip(),
                (req.fecha_caducidad or "").strip(),
                product_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM pharmacy_stock WHERE id = ?", (product_id,))
        return cursor.fetchone()


@app.post("/api/pharmacy/sales")
def create_pharmacy_sale(
    req: PharmacySaleCreate,
    current_user: dict = Depends(get_current_user),
):
    """Registra una venta en el Punto de Venta de Farmacia y descuenta el inventario."""
    if not req.items:
        raise HTTPException(status_code=400, detail="El carrito de venta está vacío")

    now_mx = datetime.now(CLINIC_TZ)
    fecha_str = now_mx.strftime("%Y-%m-%d %I:%M %p")
    year_now = now_mx.year

    with get_db() as conn:
        cursor = conn.cursor()
        resolved_items = []
        subtotal = 0.0

        # Agrupar cantidades si viene el mismo producto repetido
        qty_by_pid = {}
        for item in req.items:
            qty_by_pid[item.product_id] = qty_by_pid.get(item.product_id, 0) + int(item.cantidad)

        now_date_mx = now_mx.strftime("%Y-%m-%d")
        for pid, qty in qty_by_pid.items():
            cursor.execute("SELECT * FROM pharmacy_stock WHERE id = ?", (pid,))
            prod = cursor.fetchone()
            if not prod:
                raise HTTPException(status_code=404, detail=f"Medicamento ID {pid} no encontrado")
            cad = (prod.get("fecha_caducidad") or "").strip()
            if cad and len(cad) == 10 and cad < now_date_mx:
                raise HTTPException(
                    status_code=400,
                    detail=f"El medicamento '{prod['nombre']}' está caducado ({cad}) y no puede venderse.",
                )
            if prod["stock_actual"] < qty:
                raise HTTPException(
                    status_code=400,
                    detail=f"Stock insuficiente para '{prod['nombre']}': disponible {prod['stock_actual']}, solicitado {qty}",
                )
            unit_price = float(prod["precio_unitario"] or 0.0)
            line_sub = round(unit_price * qty, 2)
            subtotal += line_sub
            resolved_items.append({
                "product_id": pid,
                "codigo_barras": prod.get("codigo_barras"),
                "nombre": prod["nombre"],
                "presentacion": prod["presentacion"],
                "cantidad": qty,
                "precio_unitario": unit_price,
                "subtotal": line_sub,
            })

        subtotal = round(subtotal, 2)
        descuento = max(0.0, round(float(req.descuento or 0.0), 2))
        total = max(0.0, round(subtotal - descuento, 2))
        metodo = (req.metodo_pago or "efectivo").strip().lower()
        monto_recibido = round(float(req.monto_recibido or 0.0), 2)
        if metodo == "efectivo" and monto_recibido <= 0:
            monto_recibido = total
        cambio = max(0.0, round(monto_recibido - total, 2)) if metodo == "efectivo" else 0.0

        cursor.execute("SELECT COUNT(*) as c FROM pharmacy_sales")
        seq = (cursor.fetchone()["c"] or 0) + 1
        folio_venta = f"SF-VTA-{year_now}-{seq:04d}"
        while True:
            cursor.execute("SELECT 1 FROM pharmacy_sales WHERE folio_venta = ?", (folio_venta,))
            if not cursor.fetchone():
                break
            seq += 1
            folio_venta = f"SF-VTA-{year_now}-{seq:04d}"

        cajero = (req.cajero or current_user.get("full_name") or current_user.get("username") or "Farmacia").strip()
        cliente = (req.cliente_nombre or "Público en General").strip() or "Público en General"

        cursor.execute(
            """
            INSERT INTO pharmacy_sales
            (folio_venta, patient_id, cliente_nombre, metodo_pago, subtotal, descuento, total, monto_recibido, cambio, cajero, fecha)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                folio_venta,
                req.patient_id,
                cliente,
                metodo,
                subtotal,
                descuento,
                total,
                monto_recibido,
                cambio,
                cajero,
                fecha_str,
            ),
        )
        sale_id = cursor.lastrowid

        for it in resolved_items:
            cursor.execute(
                """
                INSERT INTO pharmacy_sale_items
                (sale_id, product_id, codigo_barras, nombre, presentacion, cantidad, precio_unitario, subtotal)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_id,
                    it["product_id"],
                    it["codigo_barras"],
                    it["nombre"],
                    it["presentacion"],
                    it["cantidad"],
                    it["precio_unitario"],
                    it["subtotal"],
                ),
            )
            cursor.execute(
                "UPDATE pharmacy_stock SET stock_actual = stock_actual - ? WHERE id = ?",
                (it["cantidad"], it["product_id"]),
            )

        conn.commit()
        return {
            "id": sale_id,
            "folio_venta": folio_venta,
            "cliente_nombre": cliente,
            "metodo_pago": metodo,
            "subtotal": subtotal,
            "descuento": descuento,
            "total": total,
            "monto_recibido": monto_recibido,
            "cambio": cambio,
            "cajero": cajero,
            "fecha": fecha_str,
            "items": resolved_items,
            "ticket_url": f"/api/pharmacy/sales/{sale_id}/ticket",
        }


@app.get("/api/pharmacy/sales")
def list_pharmacy_sales(
    limit: int = Query(50, ge=1, le=200),
    fecha: Optional[str] = Query(None),
    _: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Lista las ventas recientes del Punto de Venta de Farmacia (opcionalmente filtradas por fecha YYYY-MM-DD)."""
    with get_db() as conn:
        cursor = conn.cursor()
        if fecha and fecha.strip():
            cursor.execute(
                "SELECT * FROM pharmacy_sales WHERE fecha LIKE ? ORDER BY id DESC LIMIT ?",
                (f"{fecha.strip()}%", limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM pharmacy_sales ORDER BY id DESC LIMIT ?",
                (limit,),
            )
        sales = cursor.fetchall()
        for s in sales:
            cursor.execute(
                "SELECT * FROM pharmacy_sale_items WHERE sale_id = ? ORDER BY id ASC",
                (s["id"],),
            )
            s["items"] = cursor.fetchall()
        return sales


class PharmacyPurchaseItemIn(BaseModel):
    product_id: Optional[int] = None
    codigo_barras: Optional[str] = ""
    nombre: str
    presentacion: Optional[str] = ""
    cantidad: int
    costo_unitario: float
    precio_venta: Optional[float] = None
    lote: Optional[str] = ""
    fecha_caducidad: Optional[str] = ""


class PharmacyPurchaseCreate(BaseModel):
    proveedor: str
    folio_factura: Optional[str] = ""
    metodo_pago: str = "efectivo"
    notas: Optional[str] = ""
    fecha: Optional[str] = None
    items: List[PharmacyPurchaseItemIn]


@app.get("/api/pharmacy/purchases")
def list_pharmacy_purchases(
    limit: int = Query(50, ge=1, le=200),
    fecha: Optional[str] = Query(None),
    _: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Lista compras a proveedores registradas en Farmacia."""
    with get_db() as conn:
        cursor = conn.cursor()
        if fecha and fecha.strip():
            cursor.execute(
                "SELECT * FROM pharmacy_purchases WHERE fecha LIKE ? ORDER BY id DESC LIMIT ?",
                (f"{fecha.strip()}%", limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM pharmacy_purchases ORDER BY id DESC LIMIT ?",
                (limit,),
            )
        purchases = cursor.fetchall()
        for p in purchases:
            cursor.execute(
                "SELECT * FROM pharmacy_purchase_items WHERE purchase_id = ? ORDER BY id ASC",
                (p["id"],),
            )
            p["items"] = cursor.fetchall()
        return purchases


@app.post("/api/pharmacy/purchases")
def create_pharmacy_purchase(
    req: PharmacyPurchaseCreate,
    current_user: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Registra una compra a proveedor y suma las unidades al inventario de farmacia."""
    if not req.items:
        raise HTTPException(status_code=400, detail="Agrega al menos un producto a la compra.")
    if not (req.proveedor or "").strip():
        raise HTTPException(status_code=400, detail="Ingresa el nombre del proveedor.")

    now_mx = datetime.now(CLINIC_TZ)
    fecha_base = (req.fecha or "").strip() or now_mx.strftime("%Y-%m-%d")
    fecha_str = f"{fecha_base} {now_mx.strftime('%I:%M %p')}" if len(fecha_base) == 10 else fecha_base
    year_now = now_mx.year

    with get_db() as conn:
        cursor = conn.cursor()
        total_compra = 0.0
        resolved_items = []

        for item in req.items:
            qty = int(item.cantidad)
            cost = max(0.0, float(item.costo_unitario))
            if qty <= 0:
                raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0.")
            nombre = (item.nombre or "").strip()
            if not nombre:
                raise HTTPException(status_code=400, detail="Todos los productos deben tener nombre.")

            pid = item.product_id
            code = (item.codigo_barras or "").strip() or None
            pres = (item.presentacion or "").strip() or "Pieza"
            lote = (item.lote or "").strip()
            cad = (item.fecha_caducidad or "").strip()

            if pid:
                cursor.execute("SELECT id, stock_actual, lote, fecha_caducidad FROM pharmacy_stock WHERE id = ?", (pid,))
                prod = cursor.fetchone()
                if not prod:
                    raise HTTPException(status_code=404, detail=f"Producto ID {pid} no encontrado")
                new_stock = int(prod["stock_actual"] or 0) + qty
                new_lote = lote or prod.get("lote") or ""
                new_cad = cad or prod.get("fecha_caducidad") or ""
                cursor.execute(
                    "UPDATE pharmacy_stock SET stock_actual = ?, lote = ?, fecha_caducidad = ? WHERE id = ?",
                    (new_stock, new_lote, new_cad, pid),
                )
            else:
                # Si coincide por código de barras existente, sumar al producto existente
                existing = None
                if code:
                    cursor.execute("SELECT id, stock_actual, lote, fecha_caducidad FROM pharmacy_stock WHERE codigo_barras = ?", (code,))
                    existing = cursor.fetchone()
                if existing:
                    pid = existing["id"]
                    new_stock = int(existing["stock_actual"] or 0) + qty
                    cursor.execute(
                        "UPDATE pharmacy_stock SET stock_actual = ?, lote = ?, fecha_caducidad = ? WHERE id = ?",
                        (new_stock, lote or existing.get("lote") or "", cad or existing.get("fecha_caducidad") or "", pid),
                    )
                else:
                    precio_v = float(item.precio_venta) if item.precio_venta is not None else round(cost * 1.3, 2)
                    cursor.execute(
                        """
                        INSERT INTO pharmacy_stock (codigo_barras, nombre, sustancia_activa, presentacion, stock_actual, stock_minimo, precio_unitario, lote, fecha_caducidad)
                        VALUES (?, ?, '', ?, ?, 5, ?, ?, ?)
                        """,
                        (code, nombre, pres, qty, max(0.0, precio_v), lote, cad),
                    )
                    pid = cursor.lastrowid

            sub = round(qty * cost, 2)
            total_compra = round(total_compra + sub, 2)
            resolved_items.append({
                "product_id": pid,
                "codigo_barras": code or "",
                "nombre": nombre,
                "presentacion": pres,
                "cantidad": qty,
                "costo_unitario": cost,
                "subtotal": sub,
                "lote": lote,
                "fecha_caducidad": cad,
            })

        cursor.execute("SELECT COUNT(*) AS c FROM pharmacy_purchases")
        seq = int(cursor.fetchone()["c"]) + 1
        folio_compra = f"CMP-{year_now}-{seq:04d}"
        while True:
            cursor.execute("SELECT id FROM pharmacy_purchases WHERE folio_compra = ?", (folio_compra,))
            if not cursor.fetchone():
                break
            seq += 1
            folio_compra = f"CMP-{year_now}-{seq:04d}"

        cursor.execute(
            """
            INSERT INTO pharmacy_purchases (folio_compra, proveedor, folio_factura, metodo_pago, total, notas, registrado_por, fecha)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                folio_compra,
                req.proveedor.strip(),
                (req.folio_factura or "").strip(),
                req.metodo_pago,
                total_compra,
                (req.notas or "").strip(),
                current_user.get("full_name") or current_user.get("username") or "Farmacia",
                fecha_str,
            ),
        )
        purchase_id = cursor.lastrowid

        for it in resolved_items:
            cursor.execute(
                """
                INSERT INTO pharmacy_purchase_items (purchase_id, product_id, codigo_barras, nombre, presentacion, cantidad, costo_unitario, subtotal, lote, fecha_caducidad)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    purchase_id,
                    it["product_id"],
                    it["codigo_barras"],
                    it["nombre"],
                    it["presentacion"],
                    it["cantidad"],
                    it["costo_unitario"],
                    it["subtotal"],
                    it["lote"],
                    it["fecha_caducidad"],
                ),
            )
        conn.commit()
        cursor.execute("SELECT * FROM pharmacy_purchases WHERE id = ?", (purchase_id,))
        created = cursor.fetchone()
        created["items"] = resolved_items
        return created


@app.post("/api/pharmacy/sales/{sale_id}/cancel")
def cancel_pharmacy_sale(
    sale_id: int,
    current_user: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Cancela una venta de farmacia y devuelve sus unidades al inventario."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pharmacy_sales WHERE id = ?", (sale_id,))
        sale = cursor.fetchone()
        if not sale:
            raise HTTPException(status_code=404, detail="Venta no encontrada")
        if (sale.get("estado") or "completada") == "cancelada":
            raise HTTPException(status_code=400, detail="Esta venta ya fue cancelada.")

        cursor.execute("SELECT * FROM pharmacy_sale_items WHERE sale_id = ?", (sale_id,))
        items = cursor.fetchall()
        for it in items:
            cursor.execute(
                "UPDATE pharmacy_stock SET stock_actual = COALESCE(stock_actual, 0) + ? WHERE id = ?",
                (int(it["cantidad"]), it["product_id"]),
            )
        cursor.execute("UPDATE pharmacy_sales SET estado = 'cancelada' WHERE id = ?", (sale_id,))
        cursor.execute(
            "INSERT INTO access_logs (username, role, action, resource_type, resource_id, details) VALUES (?, ?, 'CANCEL_SALE', 'PHARMACY_SALE', ?, ?)",
            (current_user.get("username", "farmacia"), current_user.get("role", "farmacia"), str(sale_id), f"Venta cancelada {sale.get('folio_venta')}"),
        )
        conn.commit()
        return {"status": "cancelada", "id": sale_id, "folio_venta": sale.get("folio_venta")}


@app.post("/api/pharmacy/purchases/{purchase_id}/cancel")
def cancel_pharmacy_purchase(
    purchase_id: int,
    current_user: dict = Depends(require_roles(["farmacia", "medico_general"])),
):
    """Cancela una compra a proveedor y descuenta las unidades sumadas al inventario."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pharmacy_purchases WHERE id = ?", (purchase_id,))
        purchase = cursor.fetchone()
        if not purchase:
            raise HTTPException(status_code=404, detail="Compra no encontrada")
        if (purchase.get("estado") or "completada") == "cancelada":
            raise HTTPException(status_code=400, detail="Esta compra ya fue cancelada.")

        cursor.execute("SELECT * FROM pharmacy_purchase_items WHERE purchase_id = ?", (purchase_id,))
        items = cursor.fetchall()
        for it in items:
            if it.get("product_id"):
                cursor.execute(
                    "UPDATE pharmacy_stock SET stock_actual = CASE WHEN COALESCE(stock_actual, 0) - ? < 0 THEN 0 ELSE COALESCE(stock_actual, 0) - ? END WHERE id = ?",
                    (int(it["cantidad"]), int(it["cantidad"]), it["product_id"]),
                )
        cursor.execute("UPDATE pharmacy_purchases SET estado = 'cancelada' WHERE id = ?", (purchase_id,))
        cursor.execute(
            "INSERT INTO access_logs (username, role, action, resource_type, resource_id, details) VALUES (?, ?, 'CANCEL_PURCHASE', 'PHARMACY_PURCHASE', ?, ?)",
            (current_user.get("username", "farmacia"), current_user.get("role", "farmacia"), str(purchase_id), f"Compra cancelada {purchase.get('folio_compra')}"),
        )
        conn.commit()
        return {"status": "cancelada", "id": purchase_id, "folio_compra": purchase.get("folio_compra")}


@app.get("/api/pharmacy/daily-cut-html", response_class=HTMLResponse)
def get_daily_cut_html(
    fecha: Optional[str] = Query(None),
    _: Optional[dict] = Depends(require_print_auth),
):
    """Genera el comprobante imprimible de Corte de Caja del Día (Farmacia + Consultas - Compras)."""
    target_date = (fecha or "").strip() or datetime.now(CLINIC_TZ).strftime("%Y-%m-%d")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM pharmacy_sales WHERE fecha LIKE ? AND COALESCE(estado, 'completada') != 'cancelada' ORDER BY id ASC",
            (f"{target_date}%",),
        )
        sales = cursor.fetchall()
        cursor.execute(
            "SELECT * FROM pharmacy_purchases WHERE fecha LIKE ? AND COALESCE(estado, 'completada') != 'cancelada' ORDER BY id ASC",
            (f"{target_date}%",),
        )
        purchases = cursor.fetchall()
        cursor.execute(
            "SELECT c.*, pt.nombre_completo FROM consultations c JOIN patients pt ON c.patient_id = pt.id WHERE c.fecha LIKE ? AND COALESCE(c.costo, 0) > 0 AND COALESCE(c.estado_pago, 'pagado') = 'pagado' ORDER BY c.id ASC",
            (f"{target_date}%",),
        )
        consults = cursor.fetchall()

    v_ef = sum(float(s["total"] or 0) for s in sales if (s.get("metodo_pago") or "efectivo").lower() == "efectivo")
    v_tj = sum(float(s["total"] or 0) for s in sales if (s.get("metodo_pago") or "").lower() == "tarjeta")
    v_tr = sum(float(s["total"] or 0) for s in sales if (s.get("metodo_pago") or "").lower() == "transferencia")
    v_tot = v_ef + v_tj + v_tr

    c_tot = sum(float(x.get("costo") or 0) for x in consults)
    comp_tot = sum(float(p.get("total") or 0) for p in purchases)
    balance_neto = (v_tot + c_tot) - comp_tot

    sales_rows = "".join(
        f"<tr><td>{s['folio_venta']}</td><td>{s['cliente_nombre']}</td><td>{(s.get('metodo_pago') or 'efectivo').upper()}</td><td style='text-align:right'>${float(s['total'] or 0):,.2f}</td></tr>"
        for s in sales
    ) or "<tr><td colspan='4' style='text-align:center;color:#64748b'>Sin ventas registradas</td></tr>"

    consult_rows = "".join(
        f"<tr><td>{x['nombre_completo']}</td><td>{x['doctor_name']}</td><td>{(x.get('metodo_pago') or 'efectivo').upper()}</td><td style='text-align:right'>${float(x.get('costo') or 0):,.2f}</td></tr>"
        for x in consults
    ) or "<tr><td colspan='4' style='text-align:center;color:#64748b'>Sin cobros de consulta registrados</td></tr>"

    purch_rows = "".join(
        f"<tr><td>{p['folio_compra']}</td><td>{p['proveedor']}</td><td>{(p.get('metodo_pago') or 'efectivo').upper()}</td><td style='text-align:right'>-${float(p['total'] or 0):,.2f}</td></tr>"
        for p in purchases
    ) or "<tr><td colspan='4' style='text-align:center;color:#64748b'>Sin compras a proveedores</td></tr>"

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Corte de Caja {target_date} - Sagrada Familia</title>
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; margin: 20px auto; max-width: 760px; color: #0f172a; }}
  h1, h2 {{ margin: 0 0 6px; }}
  .head {{ display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid #0284c7; padding-bottom:10px; margin-bottom:16px; }}
  .grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin-bottom:18px; }}
  .box {{ border:1px solid #cbd5e1; border-radius:8px; padding:10px; background:#f8fafc; }}
  .lbl {{ font-size:11px; color:#475569; font-weight:700; text-transform:uppercase; }}
  .val {{ font-size:18px; font-weight:800; margin-top:4px; }}
  table {{ width:100%; border-collapse:collapse; margin-bottom:16px; font-size:12.5px; }}
  th, td {{ border:1px solid #cbd5e1; padding:6px 8px; text-align:left; }}
  th {{ background:#e0f2fe; color:#0c4a6e; }}
  .btn {{ background:#0284c7; color:#fff; border:none; padding:9px 16px; border-radius:6px; font-weight:700; cursor:pointer; }}
  @media print {{ .no-print {{ display:none; }} body {{ margin:0; max-width:100%; }} }}
</style>
</head>
<body>
  <div class="no-print" style="text-align:right;margin-bottom:12px;">
    <button class="btn" onclick="window.print()">🖨️ Imprimir Corte del Día</button>
  </div>
  <div class="head">
    <div>
      <h1>Sagrada Familia • Corte de Caja</h1>
      <div style="color:#475569;font-size:13px;">Fecha del corte: <b>{target_date}</b></div>
    </div>
    <div style="text-align:right;font-size:12px;color:#475569;">
      Generado: {datetime.now(CLINIC_TZ).strftime("%Y-%m-%d %I:%M %p")}
    </div>
  </div>
  <div class="grid">
    <div class="box"><div class="lbl">Ventas Farmacia ({len(sales)})</div><div class="val" style="color:#0284c7;">${v_tot:,.2f}</div><div style="font-size:11px;color:#64748b;">Ef: ${v_ef:,.2f} | Tj: ${v_tj:,.2f} | Tr: ${v_tr:,.2f}</div></div>
    <div class="box"><div class="lbl">Consultas ({len(consults)})</div><div class="val" style="color:#059669;">${c_tot:,.2f}</div></div>
    <div class="box"><div class="lbl">Compras Prov. ({len(purchases)})</div><div class="val" style="color:#dc2626;">-${comp_tot:,.2f}</div></div>
    <div class="box"><div class="lbl">Balance Neto</div><div class="val" style="color:#0f172a;">${balance_neto:,.2f}</div></div>
  </div>
  <h3>Detalle de Ventas de Farmacia</h3>
  <table><thead><tr><th>Folio</th><th>Cliente</th><th>Método</th><th style="text-align:right">Total</th></tr></thead><tbody>{sales_rows}</tbody></table>
  <h3>Detalle de Cobros de Consulta</h3>
  <table><thead><tr><th>Paciente</th><th>Médico</th><th>Método</th><th style="text-align:right">Monto</th></tr></thead><tbody>{consult_rows}</tbody></table>
  <h3>Detalle de Compras a Proveedores</h3>
  <table><thead><tr><th>Folio</th><th>Proveedor</th><th>Método</th><th style="text-align:right">Total</th></tr></thead><tbody>{purch_rows}</tbody></table>
</body>
</html>"""
    return HTMLResponse(content=html)


@app.get("/api/reports/export/{kind}")
def export_csv_report(
    kind: str,
    fecha: Optional[str] = Query(None),
    _: dict = Depends(get_current_user),
):
    """Exporta inventario, ventas, compras o pacientes a CSV compatible con Excel (UTF-8 BOM)."""
    import csv
    from fastapi.responses import Response

    buf = io.StringIO()
    writer = csv.writer(buf)
    kind_l = kind.lower().strip()

    with get_db() as conn:
        cursor = conn.cursor()
        if kind_l == "inventario":
            writer.writerow(["ID", "Codigo Barras", "Nombre", "Sustancia Activa", "Presentacion", "Stock", "Stock Minimo", "Precio Unitario", "Lote", "Fecha Caducidad"])
            cursor.execute("SELECT * FROM pharmacy_stock ORDER BY nombre ASC")
            for r in cursor.fetchall():
                writer.writerow([r["id"], r.get("codigo_barras") or "", r["nombre"], r.get("sustancia_activa") or "", r.get("presentacion") or "", r["stock_actual"], r["stock_minimo"], r["precio_unitario"], r.get("lote") or "", r.get("fecha_caducidad") or ""])
        elif kind_l == "ventas":
            writer.writerow(["Folio", "Fecha", "Cliente", "Metodo Pago", "Subtotal", "Descuento", "Total", "Estado", "Cajero"])
            if fecha and fecha.strip():
                cursor.execute("SELECT * FROM pharmacy_sales WHERE fecha LIKE ? ORDER BY id DESC", (f"{fecha.strip()}%",))
            else:
                cursor.execute("SELECT * FROM pharmacy_sales ORDER BY id DESC LIMIT 500")
            for r in cursor.fetchall():
                writer.writerow([r["folio_venta"], r["fecha"], r["cliente_nombre"], r.get("metodo_pago") or "", r["subtotal"], r["descuento"], r["total"], r.get("estado") or "completada", r.get("cajero") or ""])
        elif kind_l == "compras":
            writer.writerow(["Folio", "Fecha", "Proveedor", "Factura", "Metodo Pago", "Total", "Estado", "Registro"])
            if fecha and fecha.strip():
                cursor.execute("SELECT * FROM pharmacy_purchases WHERE fecha LIKE ? ORDER BY id DESC", (f"{fecha.strip()}%",))
            else:
                cursor.execute("SELECT * FROM pharmacy_purchases ORDER BY id DESC LIMIT 500")
            for r in cursor.fetchall():
                writer.writerow([r["folio_compra"], r["fecha"], r["proveedor"], r.get("folio_factura") or "", r.get("metodo_pago") or "", r["total"], r.get("estado") or "completada", r.get("registrado_por") or ""])
        elif kind_l == "pacientes":
            writer.writerow(["Folio", "Nombre Completo", "Telefono", "Fecha Nacimiento", "Edad", "Sexo", "Tipo Sangre", "Alergias", "Doctor Asignado"])
            cursor.execute("SELECT * FROM patients ORDER BY id DESC")
            for r in cursor.fetchall():
                writer.writerow([r["folio"], r["nombre_completo"], r.get("telefono") or "", r.get("fecha_nacimiento") or "", r.get("edad") or "", r.get("sexo") or "", r.get("tipo_sangre") or "", r.get("alergias") or "", r.get("doctor_asignado") or ""])
        else:
            raise HTTPException(status_code=400, detail="Tipo de reporte no válido (inventario, ventas, compras, pacientes)")

    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="reporte_{kind_l}.csv"'},
    )


@app.get("/api/pharmacy/sales/{sale_id}/ticket", response_class=HTMLResponse)
def get_pharmacy_sale_ticket(
    sale_id: int,
    _: Optional[dict] = Depends(require_print_auth),
):
    """Genera el ticket imprimible (80mm / carta) de una venta de farmacia."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pharmacy_sales WHERE id = ?", (sale_id,))
        sale = cursor.fetchone()
        if not sale:
            raise HTTPException(status_code=404, detail="Venta no encontrada")
        cursor.execute(
            "SELECT * FROM pharmacy_sale_items WHERE sale_id = ? ORDER BY id ASC",
            (sale_id,),
        )
        items = cursor.fetchall()

    rows_html = ""
    for it in items:
        rows_html += (
            f"<tr>"
            f"<td style='padding:4px 2px;'>{it['cantidad']}x</td>"
            f"<td style='padding:4px 2px;'><b>{it['nombre']}</b><br><span style='font-size:10px;color:#475569;'>{it['presentacion'] or ''}</span></td>"
            f"<td style='padding:4px 2px;text-align:right;'>${float(it['subtotal']):.2f}</td>"
            f"</tr>"
        )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Ticket {sale['folio_venta']} - Farmacia Sagrada Familia</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f1f5f9; margin: 0; padding: 16px; color: #0f172a; }}
    .ticket {{ max-width: 340px; margin: 0 auto; background: #fff; padding: 18px 16px; border-radius: 8px; box-shadow: 0 6px 20px rgba(0,0,0,0.08); }}
    .center {{ text-align: center; }}
    .line {{ border-top: 1px dashed #94a3b8; margin: 10px 0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
    .tot-row {{ display: flex; justify-content: space-between; font-size: 13px; margin: 3px 0; }}
    .tot-main {{ font-size: 16px; font-weight: 800; color: #0369a1; margin-top: 6px; }}
    .no-print {{ text-align: center; margin-bottom: 12px; }}
    .btn-print {{ background: #0284c7; color: #fff; border: none; padding: 9px 16px; border-radius: 6px; font-weight: 700; cursor: pointer; }}
    @media print {{ .no-print {{ display: none; }} body {{ background: #fff; padding: 0; }} .ticket {{ box-shadow: none; max-width: 100%; }} }}
  </style>
</head>
<body>
  <div class="no-print">
    <button class="btn-print" onclick="window.print()">🖨️ Imprimir Ticket</button>
  </div>
  <div class="ticket">
    <div class="center">
      <div style="font-weight:800;font-size:15px;color:#0369a1;">SAGRADA FAMILIA</div>
      <div style="font-size:11px;font-weight:700;">Farmacia y Dispensario Integral</div>
      <div style="font-size:10px;color:#475569;margin-top:3px;">Calle Juan de Dios Peza #231, Col. Los Manantiales<br>Coatepec, Ver. C.P. 91514 • Tel: 228 203 8059</div>
    </div>
    <div class="line"></div>
    <div style="font-size:11.5px;line-height:1.5;">
      <div><b>Folio:</b> {sale['folio_venta']}</div>
      <div><b>Fecha:</b> {sale['fecha']}</div>
      <div><b>Cliente:</b> {sale['cliente_nombre']}</div>
      <div><b>Cajero:</b> {sale['cajero'] or 'Farmacia'}</div>
    </div>
    <div class="line"></div>
    <table>
      <thead>
        <tr style="border-bottom:1px solid #cbd5e1;font-size:11px;color:#475569;">
          <th style="text-align:left;">Cant</th>
          <th style="text-align:left;">Producto</th>
          <th style="text-align:right;">Importe</th>
        </tr>
      </thead>
      <tbody>{rows_html}</tbody>
    </table>
    <div class="line"></div>
    <div class="tot-row"><span>Subtotal:</span><span>${float(sale['subtotal']):.2f} MXN</span></div>
    <div class="tot-row"><span>Descuento:</span><span>-${float(sale['descuento']):.2f} MXN</span></div>
    <div class="tot-row tot-main"><span>TOTAL:</span><span>${float(sale['total']):.2f} MXN</span></div>
    <div class="tot-row" style="margin-top:6px;"><span>Pago ({sale['metodo_pago'].upper()}):</span><span>${float(sale['monto_recibido']):.2f} MXN</span></div>
    <div class="tot-row"><span>Cambio:</span><span>${float(sale['cambio']):.2f} MXN</span></div>
    <div class="line"></div>
    <div class="center" style="font-size:11px;color:#475569;">¡Gracias por su preferencia!<br>Su salud es nuestra prioridad.</div>
  </div>
</body>
</html>"""
    return HTMLResponse(content=html)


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
def update_clinic_settings(
    req: ClinicSettingsUpdate,
    _: dict = Depends(require_roles(["medico_general", "superadmin"])),
):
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
    return {
        "status": "success",
        "message": "Tarifas de consulta actualizadas correctamente",
    }


class DoctorScheduleItem(BaseModel):
    id: Optional[int] = None
    name: str
    specialty: str
    description: Optional[str] = ""
    active: bool = True
    cost: Optional[str] = ""
    show_cost: bool = True
    days: List[int] = [0, 1, 2, 3, 4, 5]
    morning_enabled: bool = True
    morning_start: str = "09:00"
    morning_end: str = "13:30"
    afternoon_enabled: bool = True
    afternoon_start: str = "16:30"
    afternoon_end: str = "19:00"
    slot_interval_minutes: int = 30
    blocked_dates: List[str] = []


class ScheduleConfigUpdate(BaseModel):
    min_lead_minutes: int = 15
    mostrar_precios_portal: bool = True
    doctors: List[DoctorScheduleItem]


@app.get("/api/config/schedule")
def get_schedule_config(_: dict = Depends(get_current_user)):
    """Obtiene la configuración completa de horarios, días y doctores disponibles."""
    with get_db() as conn:
        cfg = load_schedule_config(conn)
    now_mx = datetime.now(CLINIC_TZ)
    return {
        **cfg,
        "current_time_mx": now_mx.strftime("%I:%M %p"),
        "current_date_mx": now_mx.date().isoformat(),
    }


@app.put("/api/config/schedule")
def update_schedule_config(
    req: ScheduleConfigUpdate,
    current_user: dict = Depends(get_strict_user),
):
    """Actualiza horarios, días y doctores disponibles (exclusivo Dr. Ricardo Ramírez)."""
    username = (current_user.get("username") or "").lower()
    role = (current_user.get("role") or "").lower()
    if username != "dr.ricardo" and role not in ("medico_general", "superadmin"):
        raise HTTPException(
            status_code=403,
            detail="Solo el Dr. Ricardo Ramírez puede configurar los horarios, días y doctores disponibles.",
        )
    if not req.doctors:
        raise HTTPException(
            status_code=400,
            detail="Debe existir al menos un doctor en la configuración.",
        )

    with get_db() as conn:
        saved = save_schedule_config(conn, req.model_dump())

    return {
        "status": "success",
        "message": "Configuración de horarios, días y doctores actualizada correctamente.",
        "config": saved,
    }


# ----------------- PORTAL PÚBLICO DE PACIENTES (AUTOSERVICIO) -----------------


@app.get("/api/portal/doctors")
def get_portal_doctors():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM clinic_settings")
        settings = {r["key"]: r["value"] for r in cursor.fetchall()}
        schedule_cfg = load_schedule_config(conn)

    mostrar_precios = settings.get("mostrar_precios_portal", "0") == "1"
    cost_dr = settings.get("precio_consulta_general", "").strip()
    cost_dra = settings.get("precio_consulta_psicologia", "").strip()

    result = []
    for doc in schedule_cfg.get("doctors", []):
        if not doc.get("active", True):
            continue
        is_psico = "psicol" in (doc.get("specialty") or "").lower() or doc["id"] == 2
        doc_cost = str(doc.get("cost") or "").strip()
        if not doc_cost:
            doc_cost = cost_dra if is_psico else cost_dr
        show_doc_cost = (
            mostrar_precios and bool(doc.get("show_cost", True)) and bool(doc_cost)
        )
        result.append(
            {
                "id": doc["id"],
                "name": doc["name"],
                "specialty": doc["specialty"],
                "cost": float(doc_cost)
                if (show_doc_cost and doc_cost.replace(".", "", 1).isdigit())
                else 0,
                "cost_display": f"${doc_cost} MXN" if show_doc_cost else None,
                "avatar": "dra-norma.jpg" if is_psico else "dr-ricardo.jpg",
                "description": doc.get("description", ""),
                "days": doc.get("days", []),
                "days_label": build_days_label(doc.get("days", [])),
                "schedule_label": build_schedule_label(doc),
                "slot_interval_minutes": doc.get("slot_interval_minutes", 30),
            }
        )
    return result


@app.get("/api/portal/available-slots")
def get_available_slots(doctor_id: int, fecha: str):
    with get_db() as conn:
        schedule_cfg = load_schedule_config(conn)
        return compute_doctor_slots_for_date(conn, schedule_cfg, doctor_id, fecha)


@app.post("/api/portal/book-appointment")
def book_portal_appointment(b: PortalBooking):
    with get_db() as conn:
        cursor = conn.cursor()
        schedule_cfg = load_schedule_config(conn)

        # Validación estricta contra horario designado, días disponibles, disponibilidad y hora actual
        slot_check = compute_doctor_slots_for_date(
            conn, schedule_cfg, b.doctor_id, b.fecha
        )
        if b.hora not in slot_check.get("available_slots", []):
            reason = (
                slot_check.get("reason")
                or f"El horario {b.hora} ya no está disponible o está fuera del horario designado."
            )
            raise HTTPException(status_code=400, detail=reason)

        doc_cfg = next(
            (d for d in schedule_cfg.get("doctors", []) if d["id"] == b.doctor_id), None
        )
        doctor_name = doc_cfg["name"] if doc_cfg else b.doctor_name
        specialty = (
            doc_cfg["specialty"]
            if doc_cfg
            else (
                "Médico General y Naturista"
                if b.doctor_id == 1
                else "Psicología Clínica"
            )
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
                doctor_name,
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
        mostrar_precios = settings.get("mostrar_precios_portal", "0") == "1"
        is_psico = "psicol" in specialty.lower() or b.doctor_id == 2
        cost_key = (
            "precio_consulta_psicologia" if is_psico else "precio_consulta_general"
        )
        tarifa_conf = (
            str(doc_cfg.get("cost") or "").strip() if doc_cfg else ""
        ) or settings.get(cost_key, "").strip()
        show_doc_cost = mostrar_precios and (
            doc_cfg.get("show_cost", True) if doc_cfg else True
        )
        linea_costo = (
            f"\n💵 *Costo de Consulta:* ${tarifa_conf} MXN"
            if (show_doc_cost and tarifa_conf)
            else ""
        )

        msg = f"🏥 *Sagrada Familia - Reserva Confirmada*\n\nHola *{b.nombre_completo}*, confirmamos tu cita:\n👨‍⚕️ *Doctor:* {doctor_name}\n📅 *Fecha:* {b.fecha}\n⏰ *Hora:* {b.hora}{linea_costo}\n\n📍 *Ubicación:* Centro Médico Integral Sagrada Familia, Coatepec, Veracruz.\nhttps://maps.google.com/?q=Centro+Medico+Sagrada+Familia+Coatepec+Veracruz\n📞 *Citas y Farmacia:* 228 203 8059\n\n¡Gracias por confiar en Centro Médico Sagrada Familia!"

        whatsapp_url = f"https://api.whatsapp.com/send?phone=52{b.telefono}&text={urllib.parse.quote(msg)}"

        return {
            "status": "success",
            "appointment_id": appointment_id,
            "whatsapp_url": whatsapp_url,
            "message": msg,
        }


# ----------------- SERVIR FRONTEND ESTÁTICO (MODO STANDALONE / LOCAL) -----------------
FRONTEND_PATHS = [
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "www"
    ),
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "www"),
    os.path.join(os.getcwd(), "frontend", "www"),
    os.path.join(os.getcwd(), "www"),
]

frontend_dir = None
for p in FRONTEND_PATHS:
    if os.path.isdir(p) and os.path.exists(os.path.join(p, "index.html")):
        frontend_dir = p
        break


# ----------------- MONITOR DE ERRORES Y SALUD (EXCLUSIVO SUPERADMIN) -----------------
class ClientErrorReport(BaseModel):
    level: str = "ERROR"
    message: str
    stack_trace: Optional[str] = None
    path: Optional[str] = None
    status_code: Optional[int] = 0
    method: Optional[str] = "UI"
    user_username: Optional[str] = None
    user_role: Optional[str] = None
    user_agent: Optional[str] = None


def require_superadmin(current_user: dict = Depends(get_strict_user)) -> dict:
    if (current_user.get("role") or "").lower() != "superadmin":
        raise HTTPException(
            status_code=403,
            detail="Acceso restringido exclusivamente al Administrador del Sistema.",
        )
    return current_user


def require_user_manager(current_user: dict = Depends(get_strict_user)) -> dict:
    role = (current_user.get("role") or "").lower()
    uname = (current_user.get("username") or "").lower()
    if role != "superadmin" and uname != "dr.ricardo":
        raise HTTPException(
            status_code=403,
            detail="Acceso restringido para gestión de usuarios.",
        )
    return current_user


@app.post("/api/system/client-error")
def report_client_error(report: ClientErrorReport):
    """Recibe reportes automáticos de errores del navegador/Angular para el panel del administrador."""
    record_system_error(
        source="frontend",
        level=report.level or "ERROR",
        message=report.message,
        method=report.method or "UI",
        path=report.path or "",
        status_code=report.status_code or 0,
        stack_trace=report.stack_trace,
        user_username=report.user_username,
        user_role=report.user_role,
        user_agent=report.user_agent,
    )
    return {"status": "logged"}


@app.get("/api/admin/errors")
def list_system_errors(
    source: Optional[str] = Query(None),
    only_unresolved: bool = Query(False),
    limit: int = Query(100, ge=1, le=500),
    _: dict = Depends(require_superadmin),
):
    """Lista los errores registrados del sistema (exclusivo superadmin)."""
    with get_db() as conn:
        cursor = conn.cursor()
        where_clauses = []
        params: list = []
        if source in ("backend", "frontend"):
            where_clauses.append("source = ?")
            params.append(source)
        if only_unresolved:
            where_clauses.append("resolved = 0")

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        cursor.execute(
            f"SELECT * FROM system_error_logs {where_sql} ORDER BY timestamp DESC, id DESC LIMIT ?",
            (*params, limit),
        )
        rows = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) as total FROM system_error_logs")
        total = cursor.fetchone()["total"]
        cursor.execute(
            "SELECT COUNT(*) as unresolved FROM system_error_logs WHERE resolved = 0"
        )
        unresolved = cursor.fetchone()["unresolved"]
        cursor.execute(
            "SELECT COUNT(*) as backend_cnt FROM system_error_logs WHERE source = 'backend'"
        )
        backend_cnt = cursor.fetchone()["backend_cnt"]
        cursor.execute(
            "SELECT COUNT(*) as frontend_cnt FROM system_error_logs WHERE source = 'frontend'"
        )
        frontend_cnt = cursor.fetchone()["frontend_cnt"]

        return {
            "summary": {
                "total": total,
                "unresolved": unresolved,
                "backend": backend_cnt,
                "frontend": frontend_cnt,
            },
            "errors": rows,
        }


@app.patch("/api/admin/errors/{error_id}/resolve")
def toggle_error_resolved(
    error_id: int,
    resolved: int = Query(1),
    _: dict = Depends(require_superadmin),
):
    """Marca un error como resuelto o pendiente (exclusivo superadmin)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE system_error_logs SET resolved = ? WHERE id = ?",
            (1 if resolved else 0, error_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404, detail="Registro de error no encontrado"
            )
        conn.commit()
    return {"status": "success", "id": error_id, "resolved": 1 if resolved else 0}


@app.delete("/api/admin/errors/clear-resolved")
def clear_resolved_errors(_: dict = Depends(require_superadmin)):
    """Elimina del historial los errores ya marcados como resueltos (exclusivo superadmin)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM system_error_logs WHERE resolved = 1")
        deleted = cursor.rowcount
        conn.commit()
    return {"status": "success", "deleted": deleted}


@app.get("/api/admin/system-health")
def get_system_health(_: dict = Depends(require_superadmin)):
    """Diagnóstico rápido del estado del servidor (exclusivo superadmin)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM users")
        users_cnt = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM patients")
        patients_cnt = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM appointments")
        appts_cnt = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM prescriptions")
        rx_cnt = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM system_error_logs WHERE resolved = 0")
        open_errors = cursor.fetchone()["c"]

    now_mx = datetime.now(CLINIC_TZ)
    db_engine = get_db_engine_name()
    return {
        "status": "ok",
        "db_engine": db_engine,
        "db_persistent": db_engine == "postgresql",
        "server_time_mx": now_mx.strftime("%Y-%m-%d %I:%M:%S %p"),
        "users": users_cnt,
        "patients": patients_cnt,
        "appointments": appts_cnt,
        "prescriptions": rx_cnt,
        "open_errors": open_errors,
    }


# ----------------- GESTIÓN DE USUARIOS (EXCLUSIVO SUPERADMIN) -----------------
class AdminUserCreate(BaseModel):
    username: str
    email: str
    full_name: str
    role: str
    password: str
    specialty: Optional[str] = ""
    cedula: Optional[str] = None
    must_change_password: bool = True


class AdminPasswordReset(BaseModel):
    new_password: str
    must_change_password: bool = True


@app.get("/api/admin/users")
def admin_list_users(_: dict = Depends(require_user_manager)):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, email, full_name, role, cedula, specialty, must_change_password, created_at FROM users ORDER BY id ASC"
        )
        return cursor.fetchall()


@app.post("/api/admin/users")
def admin_create_user(req: AdminUserCreate, current_user: dict = Depends(require_user_manager)):
    allowed_roles = {
        "superadmin",
        "medico_general",
        "psicologia",
        "recepcion",
        "farmacia",
        "paciente",
    }
    if req.role not in allowed_roles:
        raise HTTPException(
            status_code=400,
            detail=f"Rol inválido. Permitidos: {', '.join(sorted(allowed_roles))}",
        )
    if (current_user.get("role") or "").lower() != "superadmin" and req.role == "superadmin":
        raise HTTPException(
            status_code=403,
            detail="Solo el Administrador del Sistema puede crear cuentas superadmin.",
        )
    if len(req.password.strip()) < 6:
        raise HTTPException(
            status_code=400, detail="La contraseña debe tener al menos 6 caracteres."
        )

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (req.username.strip().lower(), req.email.strip().lower()),
        )
        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail="Ya existe un usuario con ese nombre de usuario o correo.",
            )

        cursor.execute(
            """
            INSERT INTO users (username, email, hashed_password, full_name, role, cedula, specialty, must_change_password)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.username.strip().lower(),
                req.email.strip().lower(),
                get_password_hash(req.password.strip()),
                req.full_name.strip(),
                req.role,
                req.cedula,
                req.specialty or "",
                1 if req.must_change_password else 0,
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
    return {"status": "success", "id": new_id, "username": req.username.strip().lower()}


@app.patch("/api/admin/users/{user_id}/reset-password")
def admin_reset_user_password(
    user_id: int,
    req: AdminPasswordReset,
    current_user: dict = Depends(require_user_manager),
):
    if len(req.new_password.strip()) < 6:
        raise HTTPException(
            status_code=400,
            detail="La nueva contraseña debe tener al menos 6 caracteres.",
        )
    with get_db() as conn:
        cursor = conn.cursor()
        if (current_user.get("role") or "").lower() != "superadmin":
            cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
            target = cursor.fetchone()
            if not target:
                raise HTTPException(status_code=404, detail="Usuario no encontrado.")
            if (target.get("role") or "").lower() == "superadmin":
                raise HTTPException(
                    status_code=403,
                    detail="No tienes permisos para restablecer la clave de un superadmin.",
                )
        cursor.execute(
            "UPDATE users SET hashed_password = ?, must_change_password = ? WHERE id = ?",
            (
                get_password_hash(req.new_password.strip()),
                1 if req.must_change_password else 0,
                user_id,
            ),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Usuario no encontrado.")
        conn.commit()
    return {"status": "success", "message": "Contraseña restablecida correctamente."}


@app.delete("/api/admin/users/{user_id}")
def admin_delete_user(user_id: int, current_user: dict = Depends(require_superadmin)):
    if current_user.get("id") == user_id:
        raise HTTPException(
            status_code=400,
            detail="No puedes eliminar tu propia cuenta de administrador.",
        )
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Usuario no encontrado.")
        if row["username"] == "alberto.admin":
            raise HTTPException(
                status_code=400,
                detail="La cuenta principal de administrador no puede eliminarse.",
            )
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
    return {"status": "success", "deleted_id": user_id}


# ----------------- CONFIGURACIÓN DE DATOS: LIMPIAR Y DEMO (EXCLUSIVO SUPERADMIN) -----------------
@app.post("/api/admin/data/clear")
def admin_clear_clinical_data(_: dict = Depends(require_superadmin)):
    """Limpia pacientes, citas, consultas, signos vitales, recetas y bitácoras, conservando usuarios y catálogos."""
    with get_db() as conn:
        cursor = conn.cursor()
        for tbl in (
            "prescriptions",
            "vital_signs",
            "consultations",
            "appointments",
            "patients",
            "access_logs",
        ):
            cursor.execute(f"DELETE FROM {tbl}")
        conn.commit()
    return {
        "status": "success",
        "message": "Datos clínicos limpiados correctamente. Se conservaron usuarios, catálogos y configuración.",
    }


@app.post("/api/admin/data/seed-demo")
def admin_seed_demo_data(_: dict = Depends(require_superadmin)):
    """Carga datos de demostración (pacientes, citas, consultas, signos vitales y recetas) sin duplicar usuarios."""
    from .seed import seed_database

    seed_database(force_demo_clinical=True)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM patients")
        patients_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM appointments")
        appts_count = cursor.fetchone()["c"]
    return {
        "status": "success",
        "message": f"Datos demo cargados correctamente ({patients_count} pacientes, {appts_count} citas).",
        "patients": patients_count,
        "appointments": appts_count,
    }


# ----------------- RESPALDOS Y EXPORTACIÓN (EXCLUSIVO SUPERADMIN) -----------------
@app.get("/api/admin/backup/json")
def admin_backup_json(_: dict = Depends(require_superadmin)):
    """Exporta un respaldo completo en JSON de todas las tablas clínicas."""
    tables = [
        "users",
        "patients",
        "vital_signs",
        "consultations",
        "prescriptions",
        "appointments",
        "pharmacy_stock",
        "clinic_settings",
        "system_error_logs",
    ]
    dump = {
        "generated_at": datetime.now(CLINIC_TZ).isoformat(),
        "db_engine": get_db_engine_name(),
        "tables": {},
    }
    with get_db() as conn:
        cursor = conn.cursor()
        for t in tables:
            try:
                cursor.execute(f"SELECT * FROM {t}")
                rows = cursor.fetchall()
                if t == "users":
                    for r in rows:
                        r.pop("hashed_password", None)
                dump["tables"][t] = rows
            except Exception:
                dump["tables"][t] = []

    raw = json.dumps(dump, ensure_ascii=False, indent=2, default=str).encode("utf-8")
    fname = f"respaldo_sagrada_familia_{datetime.now(CLINIC_TZ).strftime('%Y%m%d_%H%M')}.json"
    return StreamingResponse(
        io.BytesIO(raw),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@app.get("/api/admin/export/patients-csv")
def admin_export_patients_csv(_: dict = Depends(require_superadmin)):
    """Exporta el directorio de pacientes en formato CSV compatible con Excel."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, folio, nombre_completo, telefono, fecha_nacimiento, edad, sexo, tipo_sangre, alergias, doctor_asignado, estado_atencion FROM patients ORDER BY id ASC"
        )
        rows = cursor.fetchall()

    output = io.StringIO()
    output.write("\ufeff")  # BOM UTF-8 para Excel
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Folio",
            "Nombre Completo",
            "Teléfono",
            "Fecha Nac.",
            "Edad",
            "Sexo",
            "Tipo Sangre",
            "Alergias",
            "Doctor Asignado",
            "Estatus",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.get("id"),
                r.get("folio"),
                r.get("nombre_completo"),
                r.get("telefono"),
                r.get("fecha_nacimiento"),
                r.get("edad"),
                r.get("sexo"),
                r.get("tipo_sangre"),
                r.get("alergias"),
                r.get("doctor_asignado"),
                r.get("estado_atencion"),
            ]
        )

    fname = (
        f"pacientes_sagrada_familia_{datetime.now(CLINIC_TZ).strftime('%Y%m%d')}.csv"
    )
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@app.get("/api/admin/export/appointments-csv")
def admin_export_appointments_csv(_: dict = Depends(require_superadmin)):
    """Exporta la agenda de citas en formato CSV compatible con Excel."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, fecha, hora, patient_name, patient_phone, doctor_name, specialty, motivo, estado, origen FROM appointments ORDER BY fecha DESC, hora ASC"
        )
        rows = cursor.fetchall()

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Fecha",
            "Hora",
            "Paciente",
            "Teléfono",
            "Doctor",
            "Especialidad",
            "Motivo",
            "Estatus",
            "Origen",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.get("id"),
                r.get("fecha"),
                r.get("hora"),
                r.get("patient_name"),
                r.get("patient_phone"),
                r.get("doctor_name"),
                r.get("specialty"),
                r.get("motivo"),
                r.get("estado"),
                r.get("origen"),
            ]
        )

    fname = f"citas_sagrada_familia_{datetime.now(CLINIC_TZ).strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


# ----------------- HEALTH CHECK LIGERO (UPTIMEROBOT / KEEP-ALIVE) -----------------
@app.get("/api/health")
def health_ping():
    """Endpoint ultraligero para monitoreo de disponibilidad y evitar reposo en Render."""
    return JSONResponse(
        content={
            "status": "ok",
            "service": "sagrada-familia-consultorio",
            "db_engine": get_db_engine_name(),
            "time_mx": datetime.now(CLINIC_TZ).strftime("%Y-%m-%d %H:%M:%S"),
        },
        headers={"Cache-Control": "no-cache, no-store"},
    )


# ----------------- CONTROL DE VERSIÓN EN VIVO (AUTO-NOTIFICACIÓN) -----------------
@app.get("/api/version")
def get_live_version():
    """Devuelve el identificador de compilación actual del frontend para notificar actualizaciones en vivo"""
    version_id = "dev"
    if frontend_dir:
        idx_path = os.path.join(frontend_dir, "index.html")
        if os.path.isfile(idx_path):
            try:
                with open(idx_path, "r", encoding="utf-8") as f:
                    content = f.read()
                m = re.search(r"main-[A-Za-z0-9_-]+\.js", content)
                if m:
                    version_id = m.group(0)
            except Exception:
                pass
    return JSONResponse(
        content={
            "version": version_id,
            "server_time": datetime.now(CLINIC_TZ).isoformat(),
        },
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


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
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
