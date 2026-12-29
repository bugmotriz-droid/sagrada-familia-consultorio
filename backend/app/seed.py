import json
from .database import get_db, init_db
from .auth import get_password_hash

def ensure_superadmin(conn):
    """Garantiza que el perfil exclusivo de Alberto (superadmin) exista siempre."""
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = 'alberto.admin'")
    if not cursor.fetchone():
        cursor.execute(
            """
            INSERT INTO users (username, email, hashed_password, full_name, role, cedula, specialty, must_change_password)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                "alberto.admin",
                "alberto.admin@sagradafamilia.com",
                get_password_hash("SagradaAdmin2026!"),
                "Alberto Hernández (Administrador)",
                "superadmin",
                None,
                "Administración y Soporte Técnico",
            ),
        )
        conn.commit()


def seed_database(force_demo_clinical: bool = False):
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        ensure_superadmin(conn)

        # Check if users exist (more than just superadmin)
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE username != 'alberto.admin'")
        users_exist = cursor.fetchone()["count"] > 0
        if users_exist and not force_demo_clinical:
            return # Ya sembrado

        if force_demo_clinical:
            cursor.execute("SELECT COUNT(*) as count FROM patients")
            if cursor.fetchone()["count"] > 0:
                return # Ya existen datos clínicos demo

        print("Sembrando datos iniciales de Sagrada Familia...")

        # 1. Usuarios / Médicos / Personal
        users_data = [
            (
                "dr.ricardo", "ricardo.ramirez@sagradafamilia.com", 
                get_password_hash("medico123"), "Dr. Ricardo Ramírez García", 
                "medico_general", "SF-RP-2022", "Médico General y Naturista"
            ),
            (
                "dra.norma", "norma.cortina@sagradafamilia.com", 
                get_password_hash("psico123"), "Dra. Norma Angelina Cortina García", 
                "psicologia", "SF-057-2023", "Psicóloga Clínica"
            ),
            (
                "recepcion", "recepcion@sagradafamilia.com", 
                get_password_hash("recep123"), "Recepción Sagrada Familia", 
                "recepcion", None, "Atención y Citas"
            ),
            (
                "farmacia", "farmacia@sagradafamilia.com", 
                get_password_hash("farma123"), "Dispensario y Farmacia Sagrada Familia", 
                "farmacia", None, "Dispensario Farmacéutico"
            ),
            (
                "paciente", "juan.perez@gmail.com", 
                get_password_hash("paciente123"), "Juan Pérez Pérez", 
                "paciente", None, "Paciente"
            )
        ]

        if not users_exist:
            cursor.executemany("""
            INSERT OR IGNORE INTO users (username, email, hashed_password, full_name, role, cedula, specialty, must_change_password)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """, users_data)

        # 2. Catálogo CIE-10
        cie10_data = [
            ("J06.9", "Infección respiratoria aguda, no especificada"),
            ("I10", "Hipertensión esencial (primaria)"),
            ("E11.9", "Diabetes mellitus tipo 2 sin mención de complicación"),
            ("K29.7", "Gastritis, no especificada"),
            ("J02.9", "Faringitis aguda, no especificada"),
            ("F41.1", "Trastorno de ansiedad generalizada"),
            ("F32.9", "Episodio depresivo, no especificado"),
            ("M54.5", "Lumbago no especificado"),
            ("K30", "Dispepsia funcional"),
            ("R51", "Cefalea tensional")
        ]
        cursor.executemany("INSERT OR IGNORE INTO cie10_catalog (codigo, descripcion) VALUES (?, ?)", cie10_data)

        # 3. Pacientes (Exacto como en el documento de propuesta)
        patients_data = [
            ("SF-10482", "Juan Pérez Pérez", "2281234567", "1984-05-12", 42, "Masculino", "O+", "Penicilina", "ALERGIA: PENICILINA", "Hipertensión arterial en control desde hace 3 años.", "en_consulta", "Dr. Ricardo Ramírez García", "09:30 AM"),
            ("SF-10483", "Rohma Saraya", "2289876541", "1992-08-20", 34, "Femenino", "A+", "Ninguna conocida", None, "Rinitis alérgica estacional.", "en_espera", "Dr. Ricardo Ramírez García", "12:00 PM"),
            ("SF-10484", "Margina Sainoz", "2285412398", "1978-11-04", 47, "Femenino", "O+", "Sulfas", "ALERGIA: SULFAS", "Control metabólico anual.", "en_consulta", "Dr. Ricardo Ramírez García", "01:00 PM"),
            ("SF-10485", "Joranna Vadrez", "2286745123", "1995-03-15", 31, "Femenino", "B+", "Ninguna", None, "Terapia de manejo de estrés y ansiedad.", "en_consulta", "Dra. Norma Cortina", "01:00 PM"),
            ("SF-10486", "Bolenan Barren", "2287896541", "1969-07-25", 57, "Masculino", "O+", "AINEs (Aspirina)", "ALERGIA: ASPIRINA", "Lumbalgia mecánica crónica.", "atendido", "Dr. Ricardo Ramírez García", "13:00 PM"),
            ("SF-10487", "Steimea Marica", "2283214569", "1988-02-18", 38, "Femenino", "A-", "Ninguna", None, "Consulta de control naturista.", "atendido", "Dr. Ricardo Ramírez García", "13:00 PM"),
            ("SF-10488", "Amay Porrils", "2286541230", "1981-09-30", 45, "Femenino", "O+", "Ninguna", None, "Evaluación psicológica preventiva.", "atendido", "Dra. Norma Cortina", "12:00 PM"),
            ("SF-10489", "Ensarith Biagin", "2289998877", "1975-01-14", 51, "Masculino", "AB+", "Mariscos", "ALERGIA: MARISCOS", "Control de presión arterial.", "atendido", "Dr. Ricardo Ramírez García", "13:00 PM"),
            ("SF-10490", "Joseph Baliaez", "2281112233", "2000-06-22", 26, "Masculino", "O+", "Ninguna", None, "Certificado médico laboral.", "atendido", "Dr. Ricardo Ramírez García", "13:00 PM"),
            ("SF-10491", "Jaman Pnilidá", "2284445566", "1963-12-05", 63, "Masculino", "O+", "Ninguna", None, "Revisión rutinaria de signos vitales.", "atendido", "Dr. Ricardo Ramírez García", "12:00 PM")
        ]

        cursor.executemany("""
        INSERT INTO patients (folio, nombre_completo, telefono, fecha_nacimiento, edad, sexo, tipo_sangre, alergias, alerta_alergia, antecedentes, estado_atencion, doctor_asignado, hora_llegada)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, patients_data)

        cursor.execute("SELECT id FROM patients ORDER BY id ASC")
        p_ids = [r["id"] for r in cursor.fetchall()]
        p1 = p_ids[0] if len(p_ids) > 0 else 1
        p2 = p_ids[1] if len(p_ids) > 1 else p1
        p3 = p_ids[2] if len(p_ids) > 2 else p1
        p4 = p_ids[3] if len(p_ids) > 3 else p1

        # 4. Signos vitales con serie temporal (para gráficas en expediente)
        # Juan Pérez (p1)
        vital_signs_data = [
            (p1, None, 135, 88, "135/88", 110, 81.2, 1.75, 26.5, 97, 36.6, 78, "2026-08-10 10:00:00"),
            (p1, None, 130, 85, "130/85", 102, 80.0, 1.75, 26.1, 98, 36.5, 75, "2026-09-28 11:30:00"),
            (p1, None, 125, 82, "125/82", 98, 79.1, 1.75, 25.8, 98, 36.6, 74, "2026-10-15 09:15:00"),
            (p1, None, 120, 80, "120/80", 95, 78.5, 1.75, 25.4, 98, 36.4, 72, "2026-11-26 10:30:00")
        ]
        cursor.executemany("""
        INSERT INTO vital_signs (patient_id, consultation_id, ta_sistolica, ta_diastolica, ta_texto, glucosa, peso, talla, imc, spo2, temperatura, frecuencia_cardiaca, fecha)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, vital_signs_data)

        # 5. Consultas previas para Juan Pérez
        consultations_data = [
            (
                p1, 1, "Dr. Ricardo Ramírez García", "Medicina General", "2026-09-28",
                "Dolor de garganta, febrícula y malestar general.",
                "J02.9", "Faringitis aguda, no especificada",
                "Faringe hiperémica con exudado leve. Resto de exploración cardiopulmonar normal.",
                "Tratamiento sintomático y antibiótico por 7 días. Abundante ingesta de líquidos.",
                "Evitar irritantes y bebidas muy frías.", 0
            ),
            (
                p1, 1, "Dr. Ricardo Ramírez García", "Medicina General", "2026-10-15",
                "Revisión y control de hipertensión arterial.",
                "I10", "Hipertensión esencial (primaria)",
                "Presión arterial con mejor control (125/82 mmHg). Paciente refiere apego al medicamento y caminatas diarias.",
                "Continuar con esquema antihipertensivo habitual. Próxima cita de control en 4 semanas.",
                "Dieta baja en sodio, reducción de café y grasas saturadas.", 0
            )
        ]
        cursor.executemany("""
        INSERT INTO consultations (patient_id, doctor_id, doctor_name, specialty, fecha, motivo, diagnostico_cie10_codigo, diagnostico_cie10_desc, notas_clinicas, plan_tratamiento, recomendaciones_dieteticas, es_psicologia)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, consultations_data)

        # 6. Receta de ejemplo con el formato oficial Sagrada Familia
        receta_meds = [
            {
                "farmaco": "Amoxicilina / Ácido Clavulánico 500/125mg",
                "presentacion": "Tabletas (Caja con 21 tabletas)",
                "dosis": "1 tableta",
                "frecuencia": "cada 8 horas",
                "duracion": "7 días",
                "indicaciones": "Tomar una (1) tableta vía oral cada ocho (8) horas por un periodo de siete (7) días junto con alimentos."
            },
            {
                "farmaco": "Ibuprofeno 400mg",
                "presentacion": "Cápsulas (Caja con 10 cápsulas)",
                "dosis": "1 cápsula",
                "frecuencia": "cada 8 horas si hay dolor o fiebre",
                "duracion": "3 días",
                "indicaciones": "Tomar una (1) cápsula vía oral cada ocho (8) horas en caso de dolor o fiebre, por un periodo de tres (3) días. No exceder la dosis máxima diaria."
            }
        ]

        cursor.execute("""
        INSERT OR IGNORE INTO prescriptions (folio_receta, consultation_id, patient_id, doctor_id, doctor_name, fecha, medicamentos_json, recomendaciones_dieteticas, estado_dispensario)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "SF-REC-2026-001", None, p1, 1, "Dr. Ricardo Ramírez García", "2026-11-26",
            json.dumps(receta_meds),
            "NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO. Dieta líquida y blanda, abundante hidratación, reposo relativo, evitar cambios bruscos de temperatura. Monitorear T/A.",
            "emitida"
        ))

        # 7. Citas agendadas multidoctor
        appointments_data = [
            (p1, "Juan Pérez Pérez", "2281234567", 1, "Dr. Ricardo Ramírez García", "Medicina General", "2026-11-26", "09:30 AM", "Control de hipertensión y revisión", "en_consulta", "clinica", "Paciente ya en consultorio"),
            (p2, "Rohma Saraya", "2289876541", 1, "Dr. Ricardo Ramírez García", "Medicina General", "2026-11-26", "12:00 PM", "Revisión general y signos", "en_espera", "clinica", "En sala de espera"),
            (p3, "Margina Sainoz", "2285412398", 1, "Dr. Ricardo Ramírez García", "Medicina General", "2026-11-26", "01:00 PM", "Control de glucosa y dolor articular", "confirmada", "portal_web", "Confirmado vía WhatsApp"),
            (p4, "Joranna Vadrez", "2286745123", 2, "Dra. Norma Angelina Cortina García", "Psicología Clínica", "2026-11-26", "01:00 PM", "Sesión de seguimiento psicoterapéutico", "en_consulta", "clinica", "Sesión privada"),
            (None, "Ana Gómez", "2283334455", 1, "Dr. Ricardo Ramírez García", "Medicina General", "2026-11-26", "10:15 AM", "Valoración primera vez", "pendiente_whatsapp", "portal_web", "Esperando confirmación WhatsApp"),
            (None, "Nara Gómez", "2287778899", 2, "Dra. Norma Angelina Cortina García", "Psicología Clínica", "2026-11-26", "11:30 AM", "Terapia emocional inicial", "confirmada", "clinica", "Confirmada en recepción")
        ]
        cursor.executemany("""
        INSERT INTO appointments (patient_id, patient_name, patient_phone, doctor_id, doctor_name, specialty, fecha, hora, motivo, estado, origen, notas)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, appointments_data)

        # 8. Inventario de farmacia (solo si está vacío)
        cursor.execute("SELECT COUNT(*) as count FROM pharmacy_stock")
        if cursor.fetchone()["count"] == 0:
            pharmacy_data = [
                ("7501008491015", "Amoxicilina / Ácido Clavulánico 500/125mg", "Amoxicilina / Clavulanato", "Caja 21 Tabletas", 38, 5, 185.00, "L-2026-A1", "2028-05-30"),
                ("7501008491022", "Ibuprofeno 400mg", "Ibuprofeno", "Caja 10 Cápsulas", 65, 10, 45.00, "L-2026-B4", "2028-11-15"),
                ("7501008491039", "Paracetamol 500mg", "Paracetamol", "Caja 20 Tabletas", 80, 10, 32.00, "L-2026-C2", "2029-01-20"),
                ("7501008491046", "Losartán 50mg", "Losartán Potásico", "Caja 30 Tabletas", 42, 5, 88.00, "L-2026-D8", "2027-12-10"),
                ("7501008491053", "Metformina 850mg", "Metformina Clorhidrato", "Caja 30 Tabletas", 50, 5, 75.00, "L-2026-E3", "2028-03-22"),
                ("7501008491060", "Omeprazol 20mg", "Omeprazol", "Caja 14 Cápsulas", 45, 5, 55.00, "L-2026-F9", "2028-09-18"),
                ("7501008491077", "Jarabe Naturista Propóleo y Eucalipto", "Extractos Herbales", "Frasco 250ml", 24, 3, 120.00, "L-2026-NAT1", "2027-10-30"),
                ("7501008491084", "Complejo B + Tiamina", "Vitaminas B1, B6, B12", "Frasco 60 Tabletas", 30, 4, 140.00, "L-2026-NAT2", "2028-04-15")
            ]
            cursor.executemany("""
            INSERT INTO pharmacy_stock (codigo_barras, nombre, sustancia_activa, presentacion, stock_actual, stock_minimo, precio_unitario, lote, fecha_caducidad)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, pharmacy_data)

        # 9. Configuración de tarifas clínicas (Precios configurables)
        cursor.execute("""
        INSERT OR IGNORE INTO clinic_settings (key, value, description)
        VALUES 
            ('precio_consulta_general', '', 'Costo de consulta para Medicina General'),
            ('precio_consulta_psicologia', '', 'Costo de consulta para Psicología Clínica'),
            ('mostrar_precios_portal', '0', '1 para mostrar precios en el portal público, 0 para ocultar')
        """)

        print("Base de datos de Sagrada Familia inicializada y sembrada con éxito.")

if __name__ == "__main__":
    seed_database()
