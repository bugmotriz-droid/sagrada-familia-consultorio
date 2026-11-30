# Sagrada Familia • Centro Médico Integral
## Sistema Clínico Inteligente y Expediente Electrónico

Proyecto Fullstack desarrollado con **Ionic / Angular** en el Frontend y **Python FastAPI** en el Backend, basado fielmente en la propuesta técnica y diseño de interfaces UI/UX (*Propuesta_Sistema_Clinico_Sagrada_Familia.pdf*).

---

### 🏥 Datos de la Institución Médica
* **Institución:** Sagrada Familia • Centro Médico Integral
* **Ubicación:** Calle Juan de Dios Peza #531, Col: Manantiales, Coatepec, Veracruz (C.P. 91570)
* **Teléfonos / WhatsApp:** 2281294511 y 2281503007
* **Médicos Responsables:**
  * **Dr. Ricardo Ramírez García:** Médico General y Naturista (Céd. Prof. 8492011 / SF-RP-2022)
  * **Dra. Norma Angelina Cortina García:** Psicóloga Clínica (Céd. Prof. 9572023 / SF-057-2023)
* **Normativas Sanitarias Integradas:** Cumplimiento con **NOM-004-SSA3-2012** (Expediente Clínico) y **NOM-024-SSA3-2012** (Sistemas de Información para la Salud).

---

### 🚀 Instalación y Uso 100% Local (Windows, Tablets y Celulares)

El sistema está preparado para funcionar **sin necesidad de internet ni servidores en la nube**:

* **Instalador para Windows (1 Solo Clic):**
  Ejecute `instalar_windows.bat`. Instala Python si falta, configura el entorno, inicializa la base de datos y crea un acceso directo en el Escritorio.
* **Arranque del Sistema:**
  Doble clic en el acceso directo del Escritorio o `iniciar_sistema.bat`. Abre el navegador en `http://localhost:8000` y expone el sistema en la red Wi-Fi del consultorio.
* **Tablets y Celulares (Android / iPad):**
  Conecte la tablet al Wi-Fi de la clínica y abra la IP mostrada (ej. `http://192.168.1.50:8000`). Presione **"Instalar aplicación"** / **"Agregar a pantalla de inicio"** para usarla en pantalla completa como App nativa.
* 📖 Consulte la **[Guía Completa de Instalación Local](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/INSTALACION_LOCAL.md)** para más detalles.

---

### 📂 Estructura del Proyecto

```
consultorio/
├── backend/                       # Backend Python FastAPI
│   ├── app/
│   │   ├── main.py                # Endpoints REST, CORS, Generador Receta Sagrada Familia
│   │   ├── database.py            # Esquema SQLite, tablas de pacientes, citas, signos, recetas
│   │   ├── auth.py                # Autenticación JWT y control de roles (RBAC)
│   │   └── seed.py                # Datos de prueba de la clínica (CIE-10, catálogo fármacos, pacientes)
│   ├── requirements.txt           # Dependencias de Python
│   ├── sagrada_familia.db         # Base de datos SQLite
│   └── venv/                      # Entorno virtual de Python
│
├── frontend/                      # Frontend Ionic / Angular (Web, iOS, Android)
│   ├── src/
│   │   ├── app/
│   │   │   ├── login/             # Login institucional con selector rápido de roles (Página 3)
│   │   │   ├── dashboard/         # Dashboard, KPIs y Monitor de Sala de Espera en vivo (Página 4)
│   │   │   ├── expediente/        # Expediente clínico digital, alertas de alergias, signos (Página 5)
│   │   │   ├── consulta/          # Nueva Consulta + Live Preview Receta Vectorial Oficial (Págs 6 y 9)
│   │   │   ├── recepcion/         # Alta de Pacientes (<1 min) + Agenda Multimédico (Página 7)
│   │   │   ├── portal/            # Portal Web de Pacientes en 3 pasos con confirmación WhatsApp (Página 8)
│   │   │   ├── farmacia/          # Dispensario, surtido de recetas e inventario de stock
│   │   │   └── services/          # Clientes HTTP y autenticación centralizada
│   │   ├── theme/variables.scss   # Paleta institucional oficial (Verde Teal #008080, #0e7490, etc.)
│   │   └── global.scss            # Estilos globales y diseño médico
│   ├── capacitor.config.ts        # Configuración móvil Capacitor
│   └── package.json               # Dependencias de Angular & Ionic
│
├── start_backend.sh               # Script de arranque rápido para Backend (FastAPI :8000)
├── start_frontend.sh              # Script de arranque rápido para Frontend (Ionic :8100)
├── start_all.sh                   # Script para arrancar todo el sistema con un solo comando
└── README.md
```

---

### 🔐 Perfiles, Credenciales y Seguridad Implementada (RBAC / NOM-024 / NOM-004)

El sistema cuenta con una arquitectura de seguridad integral multicapa:
1. **Autenticación JWT:** Tokens cifrados con algoritmo `HS256` y expiración automática.
2. **Guards de Rutas en Angular (`AuthGuard` y `RoleGuard`):** Bloqueo de URLs directas si no se cuenta con sesión activa o si el rol no tiene privilegios suficientes.
3. **Interceptor HTTP (`AuthInterceptor`):** Inyección automática de cabeceras `Authorization: Bearer <token>` y captura de sesiones expiradas (401).
4. **Bloqueo por Inactividad (`InactivityService`):** Temporizador de 15 minutos sin uso que suspende la interfaz y solicita reautenticación por contraseña para proteger datos sensibles de salud.
5. **Cabeceras de Seguridad HTTP:** Protección contra Clickjacking y Sniffing (`X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, `X-XSS-Protection`).
6. **Bitácora de Auditoría Médica (`access_logs`):** Registro de quién, cuándo y qué expediente o consulta fue accedido.

El sistema cuenta con un selector rápido de perfiles en la pantalla de inicio de sesión (`/login`):

| Rol del Sistema | Usuario | Contraseña | Permisos Clave | Confidencialidad |
| :--- | :--- | :--- | :--- | :--- |
| **Médico General** | `dr.ricardo` | `medico123` | Consultas, signos vitales, diagnóstico CIE-10, emisión de receta | Acceso Médico Total |
| **Psicología Clínica** | `dra.norma` | `psico123` | Notas psicoterapéuticas, citas privadas de salud mental | Privado Salud Mental |
| **Recepción** | `recepcion` | `recep123` | Alta rápida de pacientes, agenda de citas, monitor de turnos | Sin acceso a notas clínicas |
| **Farmacia** | `farmacia` | `farma123` | Lectura de recetas emitidas, surtido en dispensario, control de stock | Solo Dispensario |
| **Portal Pacientes** | *Público* | *Sin clave* | Autoservicio en línea en 3 pasos con WhatsApp | Autoservicio Seguro |

---

### 🚀 Instrucciones de Ejecución y Despliegue en Producción

#### Opción 1: Despliegue con Docker (Recomendado para Producción en Servidor / Clínica)
Con un solo comando compila y levanta la aplicación completa detrás de Nginx y FastAPI en contenedores aislados:
```bash
docker compose up -d
```
* **Aplicación Web en Producción:** `http://localhost` (o la IP local del servidor de la clínica)
* **API FastAPI:** `http://localhost:8000`

#### Opción 2: Iniciar desarrollo local con un solo comando
```bash
./start_all.sh
```

#### Opción 3: Iniciar servicios por separado

1. **Backend (Python FastAPI):**
```bash
./start_backend.sh
```
* Servidor API: `http://localhost:8000`
* Documentación interactiva Swagger: `http://localhost:8000/docs`

2. **Frontend (Ionic / Angular):**
```bash
./start_frontend.sh
```
* Aplicación Web / Consultorio: `http://localhost:8100`
* Portal Web de Autoservicio para Pacientes: `http://localhost:8100/portal`

---

### 💾 Respaldos de Seguridad del Expediente Clínico (NOM-004-SSA3)

Para dar cumplimiento legal a la norma de conservación de expedientes por 5 años, se incluye el script de respaldo automático:
```bash
./backup_database.sh
```
Crea una copia comprimida consistente `.db.gz` en la carpeta `backups/` y mantiene automáticamente los últimos 30 días de historial. Para programarlo diariamente a las 11:59 PM en cron:
```bash
(crontab -l 2>/dev/null; echo "59 23 * * * $(pwd)/backup_database.sh") | crontab -
```

---

### 🌐 Conexión Multidispositivo en Red Local (WiFi de la Clínica)

El Frontend incluye **detección dinámica de IP**. Para usar el sistema desde las computadoras de Recepción, Consultorio 1, Consultorio 2 y Farmacia:
1. Conecta los equipos a la misma red WiFi o cable Ethernet del consultorio.
2. Abre el navegador en cualquier equipo ingresando la IP de la máquina principal, por ejemplo:
   `http://192.168.1.50:8100` (o `http://192.168.1.50` si usas Docker).
3. El frontend detectará automáticamente la dirección del backend sin necesidad de editar código.

---

### 📋 Módulos Implementados

1. **Acceso y Logueo Seguro (`/login`)**: Panel institucional izquierdo, selector rápido de perfiles y sello de certificación NOM-004-SSA3 / NOM-024-SSA3.
2. **Dashboard y Sala de Espera (`/dashboard`)**: KPIs en tiempo real (14 consultas, 842 pacientes activos, 28 recetas, 1 nuevo ingreso), tabla activa de sala de espera con badges interactivos (*"En Espera"*, *"En Consulta"*, *"Atendido"*) y llamado a consulta en 1 clic.
3. **Expediente Clínico Digital (`/expediente`)**: Búsqueda por folio o nombre, tarjeta de paciente con **ALERTA CRÍTICA: PENICILINA** en rojo brillante, 5 tarjetas de signos vitales (T/A, Glucosa, Peso, SpO2, IMC) con micro-gráficas evolutivas y línea de tiempo (timeline) de consultas previas.
4. **Nueva Consulta y Receta Digital (`/consulta`)**:
   * Formulario con autocompletado del catálogo **CIE-10** (ej. `J06.9`), captura de signos vitales y prescripción dinámica de fármacos.
   * **Previsualización en vivo (Live Preview)** de la receta médica oficial de Sagrada Familia idéntica al diseño vectorial de 300 DPI (Página 9): con insignias de especialidad, símbolo ℞, advertencia de alimentos prohibidos, cédula profesional, botón de **impresión 1-clic**, **generación y descarga directa en PDF nativo (ReportLab)** y **envío directo por WhatsApp**.
   * Disponibilidad de **plantilla oficial en blanco** tanto en HTML interactivo como en PDF vectorial para impresión de talonarios físicos de consultorio (`/api/prescriptions/template/blank-pdf` y `/api/prescriptions/template/blank-html`).
   * **Llamador por voz con síntesis de habla** en Sala de Espera para anunciar los turnos de los pacientes en el consultorio.
   * **Separación estricta de notas médicas y psicológicas** (RBAC) y **bitácora de auditoría de accesos** conforme a **NOM-004-SSA3** y **NOM-024-SSA3**.
5. **Alta de Pacientes y Agenda (`/recepcion`)**: Formulario ágil en menos de 1 minuto con editor de chips de alergias, selector multimédico (Dr. Ricardo Ramírez / Dra. Norma Cortina), panel de configuración de tarifas de consulta (`⚙️ Configurar Tarifas`) y generador de mensajes automáticos de confirmación para WhatsApp.
6. **Portal de Pacientes Autoservicio (`/portal`)**: Flujo de reserva en 3 pasos (*1. Selecciona Médico -> 2. Elige Horario en tiempo real -> 3. Tus Datos*), desglose de tarifa configurable y confirmación con enlace directo a Google Maps en Coatepec.
7. **Farmacia y Dispensario (`/farmacia`)**: Cola de recetas emitidas en consultorio para surtido inmediato y catálogo de existencias.
