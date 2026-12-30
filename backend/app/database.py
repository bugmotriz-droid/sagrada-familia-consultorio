import sqlite3
import os
import re
from contextlib import contextmanager

DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip()
USE_POSTGRES = DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://")

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sagrada_familia.db")
DB_PATH = os.getenv("DB_PATH", DEFAULT_DB)
if not os.path.isabs(DB_PATH):
    DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), DB_PATH)


def get_db_engine_name() -> str:
    return "postgresql" if USE_POSTGRES else "sqlite"


def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d


class _PgCursorWrapper:
    """Wrapper ligero para que queries SQLite (?, AUTOINCREMENT, INSERT OR IGNORE) funcionen en PostgreSQL."""
    def __init__(self, pg_cursor):
        self._cur = pg_cursor
        self.lastrowid = None

    @property
    def rowcount(self):
        return self._cur.rowcount

    def _translate_sql(self, sql: str) -> str:
        s = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
        s = s.replace("REAL", "DOUBLE PRECISION")
        if re.search(r"INSERT\s+OR\s+IGNORE\s+INTO", s, flags=re.IGNORECASE):
            s = re.sub(r"INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", s, flags=re.IGNORECASE)
            if "ON CONFLICT" not in s.upper():
                s = s.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
        s = s.replace("?", "%s")
        return s

    def execute(self, sql: str, params=None):
        translated = self._translate_sql(sql)
        is_insert = translated.lstrip().upper().startswith("INSERT INTO")
        wants_returning = is_insert and "RETURNING" not in translated.upper() and "ON CONFLICT" not in translated.upper()
        if wants_returning:
            try:
                self._cur.execute("SAVEPOINT sp_returning_id")
                self._cur.execute(translated.rstrip().rstrip(";") + " RETURNING id", params)
                row = self._cur.fetchone()
                self._cur.execute("RELEASE SAVEPOINT sp_returning_id")
                if row and "id" in row:
                    self.lastrowid = row["id"]
                return self
            except Exception:
                self._cur.execute("ROLLBACK TO SAVEPOINT sp_returning_id")
                self._cur.execute("RELEASE SAVEPOINT sp_returning_id")
        self._cur.execute(translated, params)
        return self

    def executemany(self, sql: str, seq_of_params):
        translated = self._translate_sql(sql)
        self._cur.executemany(translated, seq_of_params)
        return self

    def fetchone(self):
        row = self._cur.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(r) for r in self._cur.fetchall()]


class _PgConnectionWrapper:
    def __init__(self, pg_conn):
        self._conn = pg_conn

    def cursor(self):
        import psycopg2.extras
        return _PgCursorWrapper(self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor))

    def execute(self, sql: str, params=None):
        cur = self.cursor()
        cur.execute(sql, params)
        return cur

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


@contextmanager
def get_db():
    if USE_POSTGRES:
        import psycopg2
        url = DATABASE_URL.replace("postgres://", "postgresql://", 1) if DATABASE_URL.startswith("postgres://") else DATABASE_URL
        raw_conn = psycopg2.connect(url)
        conn = _PgConnectionWrapper(raw_conn)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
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
        if USE_POSTGRES:
            cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password INTEGER DEFAULT 1;")
        else:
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
            costo REAL DEFAULT 0,
            metodo_pago TEXT DEFAULT 'efectivo',
            estado_pago TEXT DEFAULT 'pagado',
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
            codigo_barras TEXT,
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

        if USE_POSTGRES:
            cursor.execute("ALTER TABLE pharmacy_stock ADD COLUMN IF NOT EXISTS codigo_barras TEXT;")
        else:
            try:
                cursor.execute("ALTER TABLE pharmacy_stock ADD COLUMN codigo_barras TEXT;")
            except Exception:
                pass

        # Pharmacy Point of Sale (POS) Sales & Items
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pharmacy_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            folio_venta TEXT UNIQUE NOT NULL,
            patient_id INTEGER,
            cliente_nombre TEXT DEFAULT 'Público en General',
            metodo_pago TEXT DEFAULT 'efectivo',
            subtotal REAL NOT NULL,
            descuento REAL DEFAULT 0,
            total REAL NOT NULL,
            monto_recibido REAL DEFAULT 0,
            cambio REAL DEFAULT 0,
            cajero TEXT,
            fecha TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pharmacy_sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            codigo_barras TEXT,
            nombre TEXT NOT NULL,
            presentacion TEXT,
            cantidad INTEGER NOT NULL,
            precio_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES pharmacy_sales(id)
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pharmacy_purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            folio_compra TEXT UNIQUE NOT NULL,
            proveedor TEXT NOT NULL,
            folio_factura TEXT,
            metodo_pago TEXT DEFAULT 'efectivo',
            total REAL NOT NULL,
            notas TEXT,
            registrado_por TEXT,
            fecha TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pharmacy_purchase_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL,
            product_id INTEGER,
            codigo_barras TEXT,
            nombre TEXT NOT NULL,
            presentacion TEXT,
            cantidad INTEGER NOT NULL,
            costo_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,
            lote TEXT,
            fecha_caducidad TEXT,
            FOREIGN KEY (purchase_id) REFERENCES pharmacy_purchases(id)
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

        # Migraciones seguras para columnas nuevas en bases existentes (SQLite / PostgreSQL)
        migrations = [
            ("consultations", "costo", "REAL DEFAULT 0"),
            ("consultations", "metodo_pago", "TEXT DEFAULT 'efectivo'"),
            ("consultations", "estado_pago", "TEXT DEFAULT 'pagado'"),
            ("pharmacy_sales", "estado", "TEXT DEFAULT 'completada'"),
            ("pharmacy_purchases", "estado", "TEXT DEFAULT 'completada'"),
        ]
        for tbl, col, col_def in migrations:
            try:
                cursor.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {col_def}")
            except Exception:
                pass
