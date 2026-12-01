"""
Servicio de configuración de horarios, días disponibles y doctores disponibles
para el Consultorio Sagrada Familia (configurable por el Dr. Ricardo Ramírez García).
Incluye validación estricta contra horario designado y hora actual en Coatepec, Veracruz.
"""
import json
from datetime import datetime, date, time, timedelta
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

CLINIC_TZ = ZoneInfo("America/Mexico_City")

DAY_NAMES_ES = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
}

DAY_SHORT_ES = {
    0: "Lun",
    1: "Mar",
    2: "Mié",
    3: "Jue",
    4: "Vie",
    5: "Sáb",
    6: "Dom",
}


def get_default_schedule_config() -> Dict:
    return {
        "min_lead_minutes": 15,
        "mostrar_precios_portal": True,
        "doctors": [
            {
                "id": 1,
                "name": "Dr. Ricardo Ramírez García",
                "specialty": "Médico General y Naturista",
                "description": "Atención integral de medicina familiar, naturismo, prevención y control metabólico.",
                "active": True,
                "cost": "",
                "show_cost": True,
                "days": [0, 1, 2, 3, 4, 5],  # Lunes a Sábado
                "morning_enabled": True,
                "morning_start": "09:00",
                "morning_end": "13:30",
                "afternoon_enabled": True,
                "afternoon_start": "16:30",
                "afternoon_end": "19:00",
                "slot_interval_minutes": 30,
                "blocked_dates": [],
            },
            {
                "id": 2,
                "name": "Dra. Norma Angelina Cortina García",
                "specialty": "Psicología Clínica",
                "description": "Psicoterapia individual, manejo de estrés, ansiedad, depresión y salud mental familiar.",
                "active": True,
                "cost": "",
                "show_cost": True,
                "days": [0, 1, 2, 3, 4, 5],  # Lunes a Sábado
                "morning_enabled": True,
                "morning_start": "09:00",
                "morning_end": "13:30",
                "afternoon_enabled": True,
                "afternoon_start": "16:30",
                "afternoon_end": "19:00",
                "slot_interval_minutes": 45,
                "blocked_dates": [],
            },
        ],
    }


def load_schedule_config(conn) -> Dict:
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM clinic_settings")
    settings = {r["key"]: r["value"] for r in cursor.fetchall()}

    raw_cfg = settings.get("portal_schedule_config")
    parsed = None
    if raw_cfg:
        try:
            candidate = json.loads(raw_cfg)
            if isinstance(candidate, dict) and isinstance(candidate.get("doctors"), list):
                parsed = candidate
        except Exception:
            parsed = None

    if not parsed:
        parsed = get_default_schedule_config()

    if "min_lead_minutes" not in parsed:
        parsed["min_lead_minutes"] = 15

    # Sincronizar con tarifas globales de clinic_settings
    mostrar_portal = settings.get("mostrar_precios_portal", "0") == "1"
    parsed["mostrar_precios_portal"] = mostrar_portal
    cost_gen = (settings.get("precio_consulta_general") or "").strip()
    cost_psi = (settings.get("precio_consulta_psicologia") or "").strip()

    for doc in parsed["doctors"]:
        if "show_cost" not in doc:
            doc["show_cost"] = True
        if doc.get("id") == 1 and cost_gen and not str(doc.get("cost", "")).strip():
            doc["cost"] = cost_gen
        elif doc.get("id") == 2 and cost_psi and not str(doc.get("cost", "")).strip():
            doc["cost"] = cost_psi
        elif "cost" not in doc:
            doc["cost"] = ""

    return parsed


def save_schedule_config(conn, config: Dict) -> Dict:
    # Normalizar y sanitizar estructura
    lead = int(config.get("min_lead_minutes", 15))
    lead = max(0, min(lead, 240))
    mostrar_precios = bool(config.get("mostrar_precios_portal", True))

    cleaned_doctors = []
    next_id = 1
    existing_ids = set()
    for raw_doc in config.get("doctors", []):
        doc_id = raw_doc.get("id")
        if not isinstance(doc_id, int) or doc_id <= 0 or doc_id in existing_ids:
            while next_id in existing_ids:
                next_id += 1
            doc_id = next_id
        existing_ids.add(doc_id)

        days_raw = raw_doc.get("days", [0, 1, 2, 3, 4, 5])
        days = sorted({int(d) for d in days_raw if str(d).isdigit() and 0 <= int(d) <= 6})

        interval = int(raw_doc.get("slot_interval_minutes", 30))
        if interval not in (15, 20, 30, 45, 60):
            interval = 30

        blocked = []
        for bd in raw_doc.get("blocked_dates", []):
            s = str(bd).strip()
            if len(s) == 10 and s[4] == "-" and s[7] == "-":
                blocked.append(s)

        raw_cost = str(raw_doc.get("cost", "") or "").strip().replace("$", "").replace(",", "")

        cleaned_doctors.append(
            {
                "id": doc_id,
                "name": str(raw_doc.get("name", "")).strip() or f"Doctor #{doc_id}",
                "specialty": str(raw_doc.get("specialty", "")).strip() or "Medicina General",
                "description": str(raw_doc.get("description", "")).strip(),
                "active": bool(raw_doc.get("active", True)),
                "cost": raw_cost,
                "show_cost": bool(raw_doc.get("show_cost", True)),
                "days": days,
                "morning_enabled": bool(raw_doc.get("morning_enabled", True)),
                "morning_start": _normalize_hhmm(raw_doc.get("morning_start"), "09:00"),
                "morning_end": _normalize_hhmm(raw_doc.get("morning_end"), "13:30"),
                "afternoon_enabled": bool(raw_doc.get("afternoon_enabled", True)),
                "afternoon_start": _normalize_hhmm(raw_doc.get("afternoon_start"), "16:30"),
                "afternoon_end": _normalize_hhmm(raw_doc.get("afternoon_end"), "19:00"),
                "slot_interval_minutes": interval,
                "blocked_dates": sorted(set(blocked)),
            }
        )

    final_config = {
        "min_lead_minutes": lead,
        "mostrar_precios_portal": mostrar_precios,
        "doctors": cleaned_doctors,
    }
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO clinic_settings (key, value, description)
        VALUES ('portal_schedule_config', ?, 'Configuración de horarios, costos, días y doctores disponibles')
        ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """,
        (json.dumps(final_config, ensure_ascii=False),),
    )

    # Sincronizar también las llaves clásicas de tarifas para compatibilidad con Recepción y reportes
    cursor.execute(
        "INSERT INTO clinic_settings (key, value) VALUES ('mostrar_precios_portal', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        ("1" if mostrar_precios else "0",),
    )
    doc1 = next((d for d in cleaned_doctors if d["id"] == 1), None)
    doc2 = next((d for d in cleaned_doctors if d["id"] == 2), None)
    if doc1 is not None:
        cursor.execute(
            "INSERT INTO clinic_settings (key, value) VALUES ('precio_consulta_general', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (doc1["cost"],),
        )
    if doc2 is not None:
        cursor.execute(
            "INSERT INTO clinic_settings (key, value) VALUES ('precio_consulta_psicologia', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (doc2["cost"],),
        )

    conn.commit()
    return final_config


def _normalize_hhmm(val: Optional[str], default: str) -> str:
    if not val:
        return default
    parts = str(val).strip().split(":")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        h, m = int(parts[0]), int(parts[1])
        if 0 <= h <= 23 and 0 <= m <= 59:
            return f"{h:02d}:{m:02d}"
    return default


def _parse_hhmm(hhmm: str) -> time:
    h, m = map(int, hhmm.split(":"))
    return time(h, m)


def format_time_12h(t: time) -> str:
    dt = datetime(2000, 1, 1, t.hour, t.minute)
    return dt.strftime("%I:%M %p")


def parse_slot_label_to_time(slot_str: str) -> Optional[time]:
    s = slot_str.strip().upper()
    for fmt in ("%I:%M %p", "%H:%M"):
        try:
            return datetime.strptime(s, fmt).time()
        except ValueError:
            continue
    return None


def build_days_label(days: List[int]) -> str:
    if not days:
        return "Sin días habilitados"
    ordered = sorted(days)
    if ordered == [0, 1, 2, 3, 4, 5, 6]:
        return "Todos los días"
    if ordered == [0, 1, 2, 3, 4, 5]:
        return "Lun – Sáb"
    if ordered == [0, 1, 2, 3, 4]:
        return "Lun – Vie"
    return ", ".join(DAY_SHORT_ES[d] for d in ordered)


def build_schedule_label(doc: Dict) -> str:
    parts = []
    if doc.get("morning_enabled"):
        s = format_time_12h(_parse_hhmm(doc.get("morning_start", "09:00")))
        e = format_time_12h(_parse_hhmm(doc.get("morning_end", "13:30")))
        parts.append(f"{s} – {e}")
    if doc.get("afternoon_enabled"):
        s = format_time_12h(_parse_hhmm(doc.get("afternoon_start", "16:30")))
        e = format_time_12h(_parse_hhmm(doc.get("afternoon_end", "19:00")))
        parts.append(f"{s} – {e}")
    hours_txt = " y ".join(parts) if parts else "Sin horario configurado"
    return f"{build_days_label(doc.get('days', []))} • {hours_txt}"


def generate_designated_slots(doc: Dict) -> List[Tuple[time, str]]:
    """Genera todos los horarios designados (time_obj, 'HH:MM AM/PM') para un doctor."""
    interval = int(doc.get("slot_interval_minutes", 30))
    slots: List[Tuple[time, str]] = []
    seen = set()

    def add_block(start_str: str, end_str: str):
        start_t = _parse_hhmm(start_str)
        end_t = _parse_hhmm(end_str)
        cur = datetime(2000, 1, 1, start_t.hour, start_t.minute)
        end_dt = datetime(2000, 1, 1, end_t.hour, end_t.minute)
        while cur <= end_dt:
            t_obj = cur.time()
            lbl = format_time_12h(t_obj)
            if lbl not in seen:
                seen.add(lbl)
                slots.append((t_obj, lbl))
            cur += timedelta(minutes=interval)

    if doc.get("morning_enabled"):
        add_block(doc.get("morning_start", "09:00"), doc.get("morning_end", "13:30"))
    if doc.get("afternoon_enabled"):
        add_block(doc.get("afternoon_start", "16:30"), doc.get("afternoon_end", "19:00"))

    slots.sort(key=lambda x: x[0])
    return slots


def compute_doctor_slots_for_date(
    conn,
    config: Dict,
    doctor_id: int,
    fecha_str: str,
    now_dt: Optional[datetime] = None,
) -> Dict:
    """
    Calcula los horarios disponibles validando:
    1) Que el doctor exista y esté activo.
    2) Que la fecha no sea pasada respecto a la hora actual en Veracruz/México.
    3) Que el día de la semana esté habilitado y la fecha no esté bloqueada.
    4) Que los horarios pertenezcan al horario designado del doctor.
    5) Que si la fecha es HOY, el horario sea posterior a la hora actual + margen mínimo.
    6) Que el horario no esté ya reservado en appointments.
    """
    now_mx = now_dt or datetime.now(CLINIC_TZ)
    today_mx = now_mx.date()
    lead_minutes = int(config.get("min_lead_minutes", 15))

    doc = next((d for d in config.get("doctors", []) if d["id"] == doctor_id), None)
    if not doc:
        return {
            "doctor_id": doctor_id,
            "fecha": fecha_str,
            "available_slots": [],
            "taken_slots": [],
            "reason": "Doctor no encontrado en la configuración.",
            "current_time_mx": now_mx.strftime("%I:%M %p"),
            "current_date_mx": today_mx.isoformat(),
            "next_available_date": None,
        }

    if not doc.get("active", True):
        return {
            "doctor_id": doctor_id,
            "fecha": fecha_str,
            "available_slots": [],
            "taken_slots": [],
            "reason": f"{doc['name']} no se encuentra disponible para citas en línea en este momento.",
            "current_time_mx": now_mx.strftime("%I:%M %p"),
            "current_date_mx": today_mx.isoformat(),
            "doctor_days": doc.get("days", []),
            "schedule_label": build_schedule_label(doc),
            "next_available_date": None,
        }

    try:
        target_date = date.fromisoformat(fecha_str)
    except ValueError:
        return {
            "doctor_id": doctor_id,
            "fecha": fecha_str,
            "available_slots": [],
            "taken_slots": [],
            "reason": "Formato de fecha inválido (use AAAA-MM-DD).",
            "current_time_mx": now_mx.strftime("%I:%M %p"),
            "current_date_mx": today_mx.isoformat(),
            "next_available_date": None,
        }

    designated = generate_designated_slots(doc)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT hora FROM appointments WHERE doctor_id = ? AND fecha = ? AND estado != 'cancelada'",
        (doctor_id, fecha_str),
    )
    taken = [row["hora"] for row in cursor.fetchall()]

    reason = None
    available: List[str] = []

    if target_date < today_mx:
        reason = "No es posible agendar citas en fechas pasadas."
    elif fecha_str in doc.get("blocked_dates", []):
        reason = "El doctor tiene esta fecha marcada como no disponible."
    elif target_date.weekday() not in doc.get("days", []):
        day_name = DAY_NAMES_ES.get(target_date.weekday(), "ese día")
        reason = f"{doc['name']} no tiene consulta programada los {day_name.lower()}."
    elif not designated:
        reason = "El doctor no tiene horarios configurados actualmente."
    else:
        cutoff_dt = now_mx + timedelta(minutes=lead_minutes)
        for slot_time, slot_label in designated:
            if slot_label in taken:
                continue
            if target_date == today_mx:
                slot_dt = datetime(
                    target_date.year,
                    target_date.month,
                    target_date.day,
                    slot_time.hour,
                    slot_time.minute,
                    tzinfo=CLINIC_TZ,
                )
                if slot_dt <= cutoff_dt:
                    continue
            available.append(slot_label)

        if not available:
            if target_date == today_mx:
                reason = f"Los horarios de hoy ya concluyeron o están ocupados (hora actual: {now_mx.strftime('%I:%M %p')}). Selecciona otro día."
            else:
                reason = "Todos los horarios de esta fecha ya están reservados. Elige otra fecha."

    next_date = None
    if not available:
        next_date = find_next_available_date(conn, config, doc, max(target_date + timedelta(days=1), today_mx), now_mx)

    return {
        "doctor_id": doctor_id,
        "fecha": fecha_str,
        "available_slots": available,
        "taken_slots": taken,
        "reason": reason,
        "current_time_mx": now_mx.strftime("%I:%M %p"),
        "current_date_mx": today_mx.isoformat(),
        "doctor_days": doc.get("days", []),
        "schedule_label": build_schedule_label(doc),
        "next_available_date": next_date,
    }


def find_next_available_date(
    conn,
    config: Dict,
    doc: Dict,
    start_date: date,
    now_mx: datetime,
    horizon_days: int = 30,
) -> Optional[str]:
    if not doc.get("active", True) or not doc.get("days"):
        return None
    designated = generate_designated_slots(doc)
    if not designated:
        return None
    lead_minutes = int(config.get("min_lead_minutes", 15))
    cutoff_dt = now_mx + timedelta(minutes=lead_minutes)
    today_mx = now_mx.date()
    blocked = set(doc.get("blocked_dates", []))
    allowed_days = set(doc.get("days", []))
    cursor = conn.cursor()

    for offset in range(horizon_days):
        d = start_date + timedelta(days=offset)
        d_str = d.isoformat()
        if d.weekday() not in allowed_days or d_str in blocked:
            continue
        cursor.execute(
            "SELECT hora FROM appointments WHERE doctor_id = ? AND fecha = ? AND estado != 'cancelada'",
            (doc["id"], d_str),
        )
        taken = {row["hora"] for row in cursor.fetchall()}
        for slot_time, slot_label in designated:
            if slot_label in taken:
                continue
            if d == today_mx:
                slot_dt = datetime(d.year, d.month, d.day, slot_time.hour, slot_time.minute, tzinfo=CLINIC_TZ)
                if slot_dt <= cutoff_dt:
                    continue
            return d_str
    return None
