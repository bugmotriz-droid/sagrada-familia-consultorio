import sqlite3
import os
from contextlib import contextmanager

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sagrada_familia.db")
DB_PATH = os.getenv("DB_PATH", DEFAULT_DB)
if not os.path.isabs(DB_PATH):
    DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), DB_PATH)

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = dict_factory
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Users table (RBAC: medico_general, psicologia, recepcion, farmacia, paciente)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            cedula TEXT,
            specialty TEXT,
            must_change_password INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Migration: Add must_change_password column if it does not exist
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 1;")
        except Exception:
            pass

        # Patients table (NOM-004-SSA3 compliant fields)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            folio TEXT UNIQUE NOT NULL,
            nombre_completo TEXT NOT NULL,
            telefono TEXT NOT NULL,
            fecha_nacimiento TEXT NOT NULL,
            edad INTEGER NOT NULL,
            sexo TEXT NOT NULL,
            tipo_sangre TEXT DEFAULT 'O+',
            alergias TEXT,
            alerta_alergia TEXT,
            antecedentes TEXT,
            estado_atencion TEXT DEFAULT 'en_espera', -- 'en_espera', 'en_consulta', 'atendido'
            doctor_asignado TEXT,
            hora_llegada TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Appointments table (Multidoctor: Dr. Ricardo Ramírez & Dra. Norma Cortina)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            patient_name TEXT NOT NULL,
            patient_phone TEXT NOT NULL,
            doctor_id INTEGER,
            doctor_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            motivo TEXT,
            estado TEXT DEFAULT 'confirmada', -- 'confirmada', 'pendiente_whatsapp', 'en_espera', 'en_consulta', 'atendido', 'cancelada'
            origen TEXT DEFAULT 'clinica', -- 'clinica', 'portal_web'
            notas TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
        """)

        # Consultations table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            doctor_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            fecha TEXT NOT NULL,
            motivo TEXT NOT NULL,
            diagnostico_cie10_codigo TEXT,
            diagnostico_cie10_desc TEXT,
            notas_clinicas TEXT,
            plan_tratamiento TEXT,
            recomendaciones_dieteticas TEXT,
            es_psicologia INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
        """)

        # Vital Signs table (T/A, Glucosa, Peso, Talla, IMC, SpO2, Temp)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS vital_signs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            consultation_id INTEGER,
            ta_sistolica INTEGER,
            ta_diastolica INTEGER,
            ta_texto TEXT, -- e.g. "120/80"
            glucosa INTEGER, -- mg/dL
            peso REAL, -- kg
            talla REAL, -- m
            imc REAL,
            spo2 INTEGER, -- %
            temperatura REAL, -- °C
            frecuencia_cardiaca INTEGER, -- bpm
            fecha TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
        """)

        # Prescriptions table (Sagrada Familia Official Prescription format)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            folio_receta TEXT UNIQUE NOT NULL,
            consultation_id INTEGER,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            doctor_name TEXT NOT NULL,
            fecha TEXT NOT NULL,
            medicamentos_json TEXT NOT NULL, -- JSON array of items [{farmaco, presentacion, dosis, frecuencia, duracion}]
            recomendaciones_dieteticas TEXT,
            estado_dispensario TEXT DEFAULT 'emitida', -- 'emitida', 'surtida_parcial', 'surtida_total'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
        """)

        # Pharmacy Stock & Dispensary
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pharmacy_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            sustancia_activa TEXT,
            presentacion TEXT NOT NULL,
            stock_actual INTEGER NOT NULL,
            stock_minimo INTEGER DEFAULT 5,
            precio_unitario REAL NOT NULL,
            lote TEXT,
            fecha_caducidad TEXT
        );
        """)

        # CIE-10 Catalog
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS cie10_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE NOT NULL,
            descripcion TEXT NOT NULL
        );
        """)

        # Access Audit Logs (NOM-024-SSA3 & NOM-004-SSA3 Compliance)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            role TEXT NOT NULL,
            action TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_id TEXT,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Clinic Settings & Configuration (Precios y Tarifas Configurables)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS clinic_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            description TEXT
        );
        """)

        # System Error Logs (Solo visible para superadmin)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_error_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL DEFAULT 'backend',
            level TEXT NOT NULL DEFAULT 'ERROR',
            method TEXT,
            path TEXT,
            status_code INTEGER DEFAULT 500,
            message TEXT NOT NULL,
            stack_trace TEXT,
            user_username TEXT,
            user_role TEXT,
            user_agent TEXT,
            resolved INTEGER DEFAULT 0,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
