import sys
import os
import json

# Ensure app package is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.main import app
from app.seed import seed_database

# Ensure database is seeded
seed_database()

client = TestClient(app)

def run_all_tests():
    print("=" * 65)
    print("🏥 INICIANDO TESTEO INTEGRAL - CLÍNICA SAGRADA FAMILIA")
    print("=" * 65)

    passed = 0
    failed = 0

    def assert_test(name, condition, extra=""):
        nonlocal passed, failed
        if condition:
            passed += 1
            print(f"  ✅ [PASS] {name} {extra}")
        else:
            failed += 1
            print(f"  ❌ [FAIL] {name} {extra}")

    # 1. TESTEO DE AUTENTICACIÓN Y ROLES (RBAC)
    print("\n--- 1. Pruebas de Autenticación y Control de Roles (RBAC) ---")
    roles_credentials = [
        ("dr.ricardo", "medico123", "medico_general"),
        ("dra.norma", "psico123", "psicologia"),
        ("recepcion", "recep123", "recepcion"),
        ("farmacia", "farma123", "farmacia"),
    ]

    tokens = {}
    for user, pwd, expected_role in roles_credentials:
        resp = client.post("/api/auth/login", json={"username": user, "password": pwd})
        assert_test(f"Login de {user} ({expected_role})", resp.status_code == 200 and "access_token" in resp.json())
        if resp.status_code == 200:
            tokens[expected_role] = resp.json()["access_token"]
            assert_test(f"Verificación de rol para {user}", resp.json()["user"]["role"] == expected_role)

    # Intento de login fallido
    resp_bad = client.post("/api/auth/login", json={"username": "dr.ricardo", "password": "password_incorrecto"})
    assert_test("Bloqueo de credenciales incorrectas (401)", resp_bad.status_code == 401)

    # Verificación de bandera must_change_password
    resp_chk = client.post("/api/auth/login", json={"username": "dr.ricardo", "password": "medico123"})
    assert_test("Bandera must_change_password presente en respuesta", "must_change_password" in resp_chk.json())

    # Prueba de cambio obligatorio de contraseña en primer acceso
    token_ricardo = resp_chk.json()["access_token"]
    # 1. Contraseña muy corta (< 6 caracteres)
    resp_short = client.post(
        "/api/auth/change-password",
        json={"current_password": "medico123", "new_password": "123"},
        headers={"Authorization": f"Bearer {token_ricardo}"}
    )
    assert_test("Validación: Contraseña menor a 6 caracteres rechazada (400)", resp_short.status_code == 400)

    # 2. Contraseña idéntica a la anterior
    resp_same = client.post(
        "/api/auth/change-password",
        json={"current_password": "medico123", "new_password": "medico123"},
        headers={"Authorization": f"Bearer {token_ricardo}"}
    )
    assert_test("Validación: Contraseña idéntica a la temporal rechazada (400)", resp_same.status_code == 400)

    # 3. Cambio exitoso de contraseña
    resp_change = client.post(
        "/api/auth/change-password",
        json={"current_password": "medico123", "new_password": "nuevaContrasena2026!"},
        headers={"Authorization": f"Bearer {token_ricardo}"}
    )
    assert_test("Cambio exitoso de contraseña en primer acceso (200)", resp_change.status_code == 200 and resp_change.json().get("must_change_password") is False)

    # 4. Login con la nueva contraseña comprueba must_change_password = False
    resp_new_login = client.post("/api/auth/login", json={"username": "dr.ricardo", "password": "nuevaContrasena2026!"})
    assert_test("Login con nueva contraseña activa y must_change_password = False", resp_new_login.status_code == 200 and resp_new_login.json().get("must_change_password") is False)

    # 5. Restaurar a credencial por defecto para mantener consistencia con los demos
    client.post(
        "/api/auth/change-password",
        json={"current_password": "nuevaContrasena2026!", "new_password": "medico123"},
        headers={"Authorization": f"Bearer {resp_new_login.json()['access_token']}"}
    )

    # Selector de perfiles rápidos
    resp_prof = client.get("/api/auth/profiles")
    assert_test("Endpoint perfiles rápidos", resp_prof.status_code == 200 and len(resp_prof.json()) >= 4)

    # 2. TESTEO DE CABECERAS DE SEGURIDAD (NOM-024-SSA3)
    print("\n--- 2. Pruebas de Cabeceras de Seguridad HTTP ---")
    resp_headers = client.get("/api/dashboard/kpis")
    assert_test("Header X-Content-Type-Options: nosniff", resp_headers.headers.get("x-content-type-options") == "nosniff")
    assert_test("Header X-Frame-Options: SAMEORIGIN", resp_headers.headers.get("x-frame-options") == "SAMEORIGIN")
    assert_test("Header X-XSS-Protection", "1; mode=block" in resp_headers.headers.get("x-xss-protection", ""))

    # 3. TESTEO DE DASHBOARD, KPIS Y SALA DE ESPERA
    print("\n--- 3. Pruebas de Dashboard y Monitor de Sala de Espera ---")
    kpis_resp = client.get("/api/dashboard/kpis")
    kpis = kpis_resp.json()
    assert_test("Carga de KPIs del consultorio", kpis_resp.status_code == 200 and kpis.get("consultas_hoy", 0) >= 14)
    assert_test("KPIs: Pacientes activos", kpis.get("pacientes_activos", 0) >= 800)

    wait_resp = client.get("/api/dashboard/waiting-room")
    assert_test("Monitor de Sala de Espera", wait_resp.status_code == 200 and len(wait_resp.json()) > 0)

    # Cambio de estatus de paciente (en espera -> en consulta -> atendido)
    patch_resp = client.patch("/api/dashboard/patients/1/status", json={"estado_atencion": "en_consulta"})
    assert_test("Llamado y cambio a 'en_consulta'", patch_resp.status_code == 200 and patch_resp.json().get("new_status") == "en_consulta")

    trends_resp = client.get("/api/dashboard/trends")
    assert_test("Gráfica de tendencias de afluencia", trends_resp.status_code == 200 and len(trends_resp.json().get("labels", [])) == 11)

    # 4. TESTEO DE PACIENTES Y EXPEDIENTE CLÍNICO DIGITAL
    print("\n--- 4. Pruebas de Expediente Clínico y Búsqueda ---")
    search_resp = client.get("/api/patients?query=Juan")
    assert_test("Búsqueda de paciente por nombre 'Juan'", search_resp.status_code == 200 and len(search_resp.json()) >= 1)

    # Crear nuevo paciente con alerta de alergia
    new_pat = {
        "nombre_completo": "Laura Martínez Méndez",
        "telefono": "2287654321",
        "fecha_nacimiento": "1994-06-15",
        "edad": 32,
        "sexo": "Femenino",
        "tipo_sangre": "A+",
        "alergias": "Sulfas y AINEs",
        "antecedentes": "Rinitis alérgica",
        "doctor_asignado": "Dr. Ricardo Ramírez García"
    }
    create_pat_resp = client.post("/api/patients", json=new_pat)
    assert_test("Alta de nuevo paciente (<1 min)", create_pat_resp.status_code == 200)
    created_pat = create_pat_resp.json()
    created_pat_id = created_pat.get("id")
    assert_test("Generación de Folio Oficial SF-XXXXX", "SF-" in created_pat.get("folio", ""))
    assert_test("Generación de Alerta Médica Crítica en Rojo", "ALERGIA: SULFAS Y AINES" in created_pat.get("alerta_alergia", ""))

    # Detalle de expediente de Juan Pérez (id=1)
    detail_resp = client.get("/api/patients/1")
    assert_test("Carga de Expediente Digital Integral", detail_resp.status_code == 200 and "vital_signs" in detail_resp.json())

    # Registrar nuevos signos vitales y cálculo automático de IMC
    vs_data = {
        "patient_id": 1,
        "ta_sistolica": 118,
        "ta_diastolica": 78,
        "glucosa": 92,
        "peso": 77.0,
        "talla": 1.75,
        "spo2": 99,
        "temperatura": 36.6,
        "frecuencia_cardiaca": 70
    }
    vs_resp = client.post("/api/patients/1/vital-signs", json=vs_data)
    assert_test("Registro de Signos Vitales", vs_resp.status_code == 200)
    assert_test("Cálculo automático de IMC", vs_resp.json().get("imc") == 25.1)

    # 5. PRIVACIDAD Y REGLAS DE ACCESO (NOM-004-SSA3 / NOM-024-SSA3)
    print("\n--- 5. Pruebas de Privacidad y Redacción Confidencial (RBAC) ---")
    # Recepción no debe ver notas médicas sensibles
    rec_detail = client.get("/api/patients/1?role=recepcion").json()
    has_redacted_medical = any("[Confidencial Médico" in c.get("notas_clinicas", "") for c in rec_detail.get("consultations", []))
    assert_test("Recepción: Notas clínicas redactadas confidencialmente", has_redacted_medical)

    # Médico general no debe ver notas privadas de psicología
    med_detail = client.get("/api/patients/1?role=medico_general").json()
    assert_test("Médico General: Notas médicas visibles", len(med_detail.get("consultations", [])) > 0)

    # Bitácora de auditoría
    audit_resp = client.get("/api/audit/logs")
    assert_test("Bitácora de Auditoría de Accesos (NOM-024-SSA3)", audit_resp.status_code == 200 and len(audit_resp.json()) > 0)

    # 6. TESTEO DE CONSULTA, CIE-10 Y RECETA OFICIAL SAGRADA FAMILIA
    print("\n--- 6. Pruebas de Catálogo CIE-10, Fármacos y Emisión de Receta ---")
    cie_resp = client.get("/api/cie10?q=respiratoria")
    assert_test("Búsqueda en catálogo CIE-10 ('J06.9')", cie_resp.status_code == 200 and any(c["codigo"] == "J06.9" for c in cie_resp.json()))

    meds_search = client.get("/api/medications/search?q=Amoxicilina")
    assert_test("Búsqueda en catálogo de fármacos de farmacia", meds_search.status_code == 200 and len(meds_search.json()) > 0)

    # Crear Consulta y Receta
    consultation_payload = {
        "patient_id": 1,
        "doctor_id": 1,
        "doctor_name": "Dr. Ricardo Ramírez García",
        "specialty": "Médico General y Naturista",
        "fecha": "2026-11-26",
        "motivo": "Revisión médica y control",
        "diagnostico_cie10_codigo": "J06.9",
        "diagnostico_cie10_desc": "Infección respiratoria aguda, no especificada",
        "notas_clinicas": "Mejoría franca tras esquema previo. Exploración orofaríngea sin exudados.",
        "plan_tratamiento": "Continuar medidas higiénico-dietéticas.",
        "recomendaciones_dieteticas": "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO.",
        "es_psicologia": False,
        "medicamentos": [
            {
                "farmaco": "Amoxicilina / Ácido Clavulánico 500/125mg",
                "presentacion": "Tabletas (Caja con 21)",
                "dosis": "1 tableta",
                "frecuencia": "cada 8 horas",
                "duracion": "7 días",
                "indicaciones": "Junto con alimentos"
            }
        ]
    }
    headers_doc = {"Authorization": f"Bearer {tokens.get('medico_general', '')}"}
    consult_resp = client.post("/api/consultations", json=consultation_payload, headers=headers_doc)
    assert_test("Emisión de Nueva Consulta Médica", consult_resp.status_code == 200)
    created_rx_id = consult_resp.json().get("prescription_id")
    assert_test("Generación de Folio de Receta Oficial", "SF-REC-" in str(consult_resp.json().get("folio_receta")))

    # 7. FORMATOS DE RECETA SAGRADA FAMILIA (HTML, PDF Y TALONARIO EN BLANCO)
    print("\n--- 7. Pruebas de Formatos Oficiales Sagrada Familia (Página 9) ---")
    rx_id_to_test = created_rx_id or 1

    # Formato HTML
    html_resp = client.get(f"/api/prescriptions/{rx_id_to_test}/print-html")
    assert_test("HTML Receta: HTTP 200", html_resp.status_code == 200)
    html_content = html_resp.text
    assert_test("HTML Receta: Logotipo SA+RADA FAMILIA", "SA+RADA FAMILIA" in html_content)
    assert_test("HTML Receta: Médicos Dr. Ricardo y Dra. Norma", "Dr. Ricardo Ramírez García" in html_content and "Dra. Norma Angelina Cortina" in html_content)
    assert_test("HTML Receta: Advertencia de alimentos azul", "NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS" in html_content)
    assert_test("HTML Receta: Dirección de Coatepec", "Calle Juan de Dios Peza #531" in html_content and "Coatepec" in html_content)

    # Formato PDF nativo (ReportLab)
    pdf_resp = client.get(f"/api/prescriptions/{rx_id_to_test}/pdf")
    assert_test("PDF Receta descargable (ReportLab)", pdf_resp.status_code == 200 and pdf_resp.headers.get("content-type") == "application/pdf")
    assert_test("PDF Receta contenido no vacío", len(pdf_resp.content) > 1000)

    # Plantillas de Receta Oficial en Blanco (Página 9)
    blank_html = client.get("/api/prescriptions/template/blank-html")
    assert_test("Plantilla HTML Talonario en Blanco", blank_html.status_code == 200 and "Receta Médica en Blanco" in blank_html.text)

    blank_pdf = client.get("/api/prescriptions/template/blank-pdf")
    assert_test("Plantilla PDF Talonario en Blanco", blank_pdf.status_code == 200 and len(blank_pdf.content) > 1000)

    # Enlace de WhatsApp
    wa_resp = client.get(f"/api/prescriptions/{rx_id_to_test}/whatsapp-link")
    assert_test("Generador de enlace WhatsApp oficial", wa_resp.status_code == 200 and "api.whatsapp.com/send" in wa_resp.json().get("whatsapp_url", ""))

    # 8. TESTEO DE AGENDA Y CITAS MULTIMÉDICO
    print("\n--- 8. Pruebas de Agenda Multimédico y Citas ---")
    appts_resp = client.get("/api/appointments")
    assert_test("Listado de Citas Multimédico", appts_resp.status_code == 200 and len(appts_resp.json()) > 0)

    # Filtrar por doctor
    doc1_appts = client.get("/api/appointments?doctor_id=1")
    assert_test("Agenda Dr. Ricardo Ramírez (Medicina General)", doc1_appts.status_code == 200 and all(a["doctor_id"] == 1 for a in doc1_appts.json()))

    doc2_appts = client.get("/api/appointments?doctor_id=2")
    assert_test("Agenda Dra. Norma Cortina (Psicología)", doc2_appts.status_code == 200 and all(a["doctor_id"] == 2 for a in doc2_appts.json()))

    # Crear nueva cita
    new_appt = {
        "patient_name": "Carlos Santillán",
        "patient_phone": "2285554433",
        "doctor_id": 1,
        "doctor_name": "Dr. Ricardo Ramírez García",
        "specialty": "Médico General y Naturista",
        "fecha": "2026-11-26",
        "hora": "05:15 PM",
        "motivo": "Consulta de valoración",
        "origen": "recepcion"
    }
    appt_create_resp = client.post("/api/appointments", json=new_appt)
    assert_test("Agendar cita en recepción", appt_create_resp.status_code == 200)

    # Confirmación de WhatsApp de Cita
    appt_id = appt_create_resp.json().get("id")
    wa_appt = client.get(f"/api/appointments/{appt_id}/whatsapp-confirmation")
    assert_test("Enlace WhatsApp de Cita con Google Maps Coatepec", wa_appt.status_code == 200 and "Coatepec" in wa_appt.json().get("message", ""))

    # 9. TESTEO DE FARMACIA Y DISPENSARIO
    print("\n--- 9. Pruebas de Farmacia y Dispensario ---")
    stock_resp = client.get("/api/pharmacy/stock")
    assert_test("Catálogo de Existencias en Farmacia", stock_resp.status_code == 200 and len(stock_resp.json()) >= 8)

    disp_resp = client.post(f"/api/pharmacy/dispense/{rx_id_to_test}")
    assert_test("Surtido de Receta en Dispensario", disp_resp.status_code == 200 and disp_resp.json().get("status") == "success")

    # 10. TESTEO DEL PORTAL DE PACIENTES Y CONFIGURACIÓN DE HORARIOS (DR. RICARDO)
    print("\n--- 10. Pruebas del Portal Web de Pacientes y Horarios (Dr. Ricardo) ---")
    from datetime import date, timedelta
    # Buscar próximo día laboral futuro (lunes a sábado) y próximo domingo
    today_d = date.today()
    next_workday = today_d + timedelta(days=1)
    while next_workday.weekday() == 6:
        next_workday += timedelta(days=1)
    next_sunday = today_d + timedelta(days=(6 - today_d.weekday()) % 7 or 7)
    past_day = (today_d - timedelta(days=3)).isoformat()

    portal_docs = client.get("/api/portal/doctors")
    assert_test("Portal: Lista de Doctores Disponibles y configuración de tarifas", portal_docs.status_code == 200 and len(portal_docs.json()) == 2)

    # Prueba de configuración de tarifas clínicas
    cfg_get = client.get("/api/config/settings")
    assert_test("Configuración: Consulta de tarifas de la clínica", cfg_get.status_code == 200)

    cfg_put = client.put("/api/config/settings", json={"precio_consulta_general": "380", "mostrar_precios_portal": "1"})
    assert_test("Configuración: Actualización de tarifas de consulta", cfg_put.status_code == 200 and cfg_put.json().get("status") == "success")

    # Prueba de configuración de horarios/días/doctores (solo Dr. Ricardo)
    sched_get = client.get("/api/config/schedule")
    assert_test("Horarios: Consulta de configuración de horarios y doctores", sched_get.status_code == 200 and len(sched_get.json().get("doctors", [])) >= 2)

    sched_payload = {
        "min_lead_minutes": 15,
        "mostrar_precios_portal": True,
        "doctors": sched_get.json()["doctors"],
    }
    sched_payload["doctors"][0]["cost"] = "420"
    sched_unauth = client.put("/api/config/schedule", json=sched_payload)
    assert_test("Seguridad Horarios: Petición anónima sin token bloqueada (401)", sched_unauth.status_code == 401)

    sched_denied = client.put("/api/config/schedule", json=sched_payload, headers={"Authorization": f"Bearer {tokens['recepcion']}"})
    assert_test("Seguridad Horarios: Recepción bloqueada para editar horarios (403)", sched_denied.status_code == 403)

    sched_ok = client.put("/api/config/schedule", json=sched_payload, headers={"Authorization": f"Bearer {tokens['medico_general']}"})
    assert_test("Seguridad Horarios: Dr. Ricardo puede configurar horarios, costos y doctores (200)", sched_ok.status_code == 200)

    portal_docs_after = client.get("/api/portal/doctors")
    assert_test("Costo Consulta: Nuevo costo ($420 MXN) reflejado en Portal de Pacientes", portal_docs_after.status_code == 200 and portal_docs_after.json()[0].get("cost_display") == "$420 MXN")

    portal_slots = client.get(f"/api/portal/available-slots?doctor_id=1&fecha={next_workday.isoformat()}")
    assert_test("Portal: Cálculo de horarios disponibles en tiempo real", portal_slots.status_code == 200 and len(portal_slots.json().get("available_slots", [])) > 0)

    # Validar rechazo de fecha pasada y día no laboral (domingo)
    past_slots = client.get(f"/api/portal/available-slots?doctor_id=1&fecha={past_day}")
    assert_test("Validación Horarios: Fecha pasada sin horarios disponibles", past_slots.status_code == 200 and len(past_slots.json().get("available_slots", [])) == 0)

    sunday_slots = client.get(f"/api/portal/available-slots?doctor_id=1&fecha={next_sunday.isoformat()}")
    assert_test("Validación Horarios: Domingo (día no laboral) sin horarios", sunday_slots.status_code == 200 and len(sunday_slots.json().get("available_slots", [])) == 0)

    chosen_slot = portal_slots.json()["available_slots"][0]
    portal_booking = {
        "doctor_id": 1,
        "doctor_name": "Dr. Ricardo Ramírez García",
        "fecha": next_workday.isoformat(),
        "hora": chosen_slot,
        "nombre_completo": "Patricia Morales Rivera",
        "telefono": "2289991122",
        "motivo": "Control de presión arterial"
    }
    book_resp = client.post("/api/portal/book-appointment", json=portal_booking)
    assert_test("Portal: Reserva de Cita en 3 Pasos validada", book_resp.status_code == 200)
    assert_test("Portal: Confirmación WhatsApp con Google Maps en Coatepec", "maps.google.com" in book_resp.json().get("message", ""))

    # Rechazar reserva duplicada / fuera de horario
    dup_resp = client.post("/api/portal/book-appointment", json=portal_booking)
    assert_test("Validación Horarios: Bloqueo de horario ya ocupado (400)", dup_resp.status_code == 400)

    past_book_resp = client.post("/api/portal/book-appointment", json={**portal_booking, "fecha": past_day})
    assert_test("Validación Horarios: Bloqueo de reserva en fecha pasada (400)", past_book_resp.status_code == 400)

    # 11. TESTEO DEL IMPORTADOR DE RECETAS EN WORD (.DOCX Y TEXTO)
    print("\n--- 11. Pruebas de Importación de Recetas en Microsoft Word ---")
    texto_prueba = """
    CENTRO MEDICO SAGRADA FAMILIA
    Paciente: Roberto Alarcon Reyes
    Diagnostico: Rinosinusitis aguda (J01.9)
    Tratamiento:
    1. Cefalexina 500 mg - Tomar 1 capsula cada 8 horas por 7 dias
    2. Loratadina 10 mg - Tomar 1 tableta cada 24 horas por 5 dias
    Indicaciones: Hidratacion abundante y reposo relativo.
    """
    word_text_resp = client.post("/api/prescriptions/import-word-text", json={"raw_text": texto_prueba, "doctor_id": 1})
    assert_test("Word: Importar receta desde texto copiado", word_text_resp.status_code == 200 and "folio_receta" in word_text_resp.json())
    
    # Probar archivo .docx binario en memoria
    import io, zipfile
    docx_buf = io.BytesIO()
    with zipfile.ZipFile(docx_buf, 'w') as z:
        z.writestr('word/document.xml', '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Paciente: Ana Morales</w:t></w:r></w:p><w:p><w:r><w:t>1. Paracetamol 500mg - 1 tab c/8h</w:t></w:r></w:p></w:body></w:document>')
    
    word_file_resp = client.post(
        "/api/prescriptions/import-word-file",
        files={"file": ("receta_test.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    )
    assert_test("Word: Importar archivo binario .docx", word_file_resp.status_code == 200 and word_file_resp.json().get("paciente_nombre") == "Ana Morales")

    # 12. TESTEO DE PERFIL SUPERADMIN (ALBERTO) Y MONITOR DE ERRORES
    print("\n--- 12. Pruebas de Perfil Superadmin y Monitor de Errores ---")
    admin_login = client.post("/api/auth/login", json={"username": "alberto.admin", "password": "SagradaAdmin2026!"})
    assert_test("Superadmin: Login exitoso de alberto.admin", admin_login.status_code == 200 and admin_login.json().get("user", {}).get("role") == "superadmin")
    admin_token = admin_login.json().get("access_token", "")

    err_unauth = client.get("/api/admin/errors")
    assert_test("Seguridad Errores: Bloqueado sin token (401)", err_unauth.status_code == 401)

    err_dr = client.get("/api/admin/errors", headers={"Authorization": f"Bearer {tokens['medico_general']}"})
    assert_test("Seguridad Errores: Bloqueado para médicos (403)", err_dr.status_code == 403)

    rep_err = client.post("/api/system/client-error", json={"level": "ERROR", "message": "Prueba E2E error UI", "path": "/portal", "method": "UI"})
    assert_test("Monitor Errores: Registro de error frontend (200)", rep_err.status_code == 200)

    err_list = client.get("/api/admin/errors", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Monitor Errores: Superadmin visualiza errores registrados (200)", err_list.status_code == 200 and err_list.json().get("summary", {}).get("total", 0) >= 1)

    first_err_id = err_list.json()["errors"][0]["id"]
    err_res = client.patch(f"/api/admin/errors/{first_err_id}/resolve?resolved=1", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Monitor Errores: Superadmin marca error como resuelto (200)", err_res.status_code == 200)

    health_resp = client.get("/api/admin/system-health", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Monitor Errores: Diagnóstico de salud del servidor (200)", health_resp.status_code == 200 and health_resp.json().get("status") == "ok")

    # 13. TESTEO DE GESTIÓN DE USUARIOS, RESPALDOS Y HEALTH CHECK
    print("\n--- 13. Pruebas de Gestión de Usuarios, Respaldos y Health Check ---")
    ping_resp = client.get("/api/health")
    assert_test("Keep-Alive: Endpoint /api/health responde 200 OK", ping_resp.status_code == 200 and ping_resp.json().get("status") == "ok")

    u_list = client.get("/api/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Admin Usuarios: Listado de cuentas (200)", u_list.status_code == 200 and len(u_list.json()) >= 5)

    u_new = client.post(
        "/api/admin/users",
        json={
            "username": "test.operador",
            "email": "test.operador@sagradafamilia.com",
            "full_name": "Operador Prueba",
            "role": "recepcion",
            "password": "TempPassword123",
            "specialty": "Pruebas",
            "must_change_password": True,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert_test("Admin Usuarios: Creación de nuevo usuario (200)", u_new.status_code == 200 and "id" in u_new.json())
    created_uid = u_new.json().get("id")

    u_rst = client.patch(
        f"/api/admin/users/{created_uid}/reset-password",
        json={"new_password": "ResetPassword999", "must_change_password": True},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert_test("Admin Usuarios: Restablecimiento de contraseña (200)", u_rst.status_code == 200)

    u_del = client.delete(f"/api/admin/users/{created_uid}", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Admin Usuarios: Eliminación de usuario de prueba (200)", u_del.status_code == 200)

    bk_json = client.get("/api/admin/backup/json", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Respaldos: Descarga de respaldo completo JSON (200)", bk_json.status_code == 200 and "tables" in bk_json.json())

    exp_pts = client.get("/api/admin/export/patients-csv", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Respaldos: Exportación de Pacientes CSV/Excel (200)", exp_pts.status_code == 200 and "Folio" in exp_pts.text)

    exp_appts = client.get("/api/admin/export/appointments-csv", headers={"Authorization": f"Bearer {admin_token}"})
    assert_test("Respaldos: Exportación de Citas CSV/Excel (200)", exp_appts.status_code == 200 and "Paciente" in exp_appts.text)

    print("\n" + "=" * 65)
    print(f"📊 RESULTADOS DEL TESTEO INTEGRAL:")
    print(f"   Pruebas Exitosas: {passed}")
    print(f"   Pruebas Fallidas: {failed}")
    print(f"   Efectividad: {round(passed / (passed + failed) * 100, 1)}%")
    print("=" * 65)

    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
