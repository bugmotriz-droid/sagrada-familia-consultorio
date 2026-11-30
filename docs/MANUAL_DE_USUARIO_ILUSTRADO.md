# 🏥 Manual de Usuario Ilustrado con Pantallas
## Centro Médico Integral Sagrada Familia • Coatepec, Veracruz
### Sistema Clínico Inteligente y Expediente Electrónico (NOM-004-SSA3 / NOM-024-SSA3)

---

## 📑 Índice de Módulos
1. [Acceso al Sistema y Selector de Roles (`/login`)](#1-acceso-al-sistema-y-selector-de-roles)
2. [Dashboard y Monitor de Sala de Espera (`/dashboard`)](#2-dashboard-y-monitor-de-sala-de-espera)
3. [Expediente Clínico Digital e Historial (`/expediente`)](#3-expediente-clínico-digital-e-historial)
4. [Nueva Consulta y Diagnóstico CIE-10 (`/consulta`)](#4-nueva-consulta-y-diagnóstico-cie-10)
5. [Receta Médica Oficial Sagrada Familia (300 DPI)](#5-receta-médica-oficial-sagrada-familia)
6. [Recepción, Agenda Multimédico y Citas (`/recepcion`)](#6-recepción-agenda-multimédico-y-citas)
7. [Farmacia, Inventario y Surtido de Recetas (`/farmacia`)](#7-farmacia-inventario-y-surtido-de-recetas)
8. [Portal de Pacientes y Autoservicio (`/portal-pacientes`)](#8-portal-de-pacientes-y-autoservicio)

---

### 1. Acceso al Sistema y Selector de Roles
![Pantalla de Login](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/01_login.png)

* **Objetivo:** Garantizar la autenticación individual y confidencialidad médica (NOM-024-SSA3).
* **Selector Rápido de Perfiles:** En la barra inferior puedes presionar con un clic el rol deseado:
  * 👨‍⚕️ **Dr. Ricardo:** Médico General y Naturista (`dr.ricardo` / `clinica2024`)
  * 🧠 **Dra. Norma:** Psicología Clínica (`dra.norma` / `clinica2024`)
  * 📋 **Recepción:** Agenda, turnos y altas de pacientes (`recepcion` / `recepcion2024`)
  * 💊 **Farmacia:** Dispensario y control de stock (`farmacia` / `farmacia2024`)
* **Primer Acceso Obligatorio:** En el primer inicio de sesión con una clave provisional, se despliega una ventana obligatoria para definir una contraseña personal y segura antes de ingresar.
* **Bloqueo por Inactividad:** Tras 15 minutos sin uso, el sistema bloquea automáticamente la interfaz para proteger el secreto médico.

---

### 2. Dashboard y Monitor de Sala de Espera
![Dashboard y Monitor](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/02_dashboard.png)

* **Tarjetas de KPIs:** Monitorea en vivo consultas del día, pacientes activos, recetas emitidas y recetas surtidas en farmacia.
* **Monitor de Sala de Espera:** Lista dinámica con el turno de cada paciente.
* **Badges de Turno:**
  * 🟡 **[En Espera]:** Paciente registrado en recepción que aguarda su turno.
  * 🔵 **[En Consulta]:** Paciente actualmente dentro del consultorio.
  * 🟢 **[Atendido]:** Consulta completada.
* **Llamador de Turnos por Voz:** El botón *"Llamar a Consulta"* anuncia por voz audible el nombre del paciente y consultorio al que debe pasar.

---

### 3. Expediente Clínico Digital e Historial
![Expediente Clínico](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/03_expediente.png)

* **Búsqueda Instantánea:** Búsqueda en tiempo real por nombre, apellidos o folio (ej. `SF-10491`).
* **Cintillo Crítico de Alergias (Alerta Roja):** Franja roja prominente en el encabezado (*ALERTA MÉDICA: ALÉRGICO A PENICILINA*) para máxima seguridad.
* **5 Tarjetas de Signos Vitales Evolutivos:**
  * Tensión Arterial (mmHg), Glucosa (mg/dL), Peso (kg), Saturación SpO2 (%).
  * **Cálculo Automático de IMC:** Calcula el índice corporal y clasifica automáticamente el estado nutricional.
* **Línea de Tiempo (Timeline):** Historial ordenado con todas las notas médicas anteriores.

---

### 4. Nueva Consulta y Diagnóstico CIE-10
![Nueva Consulta](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/04_consulta.png)

* **Pantalla Dual Inteligente:** Formulario médico a la izquierda y **Live Preview en Vivo** de la receta oficial a la derecha.
* **Catálogo CIE-10 Oficial:** Al escribir un síntoma o código (ej. *infección*, `J06.9`), el sistema sugiere diagnósticos estándar.
* **Prescripción de Medicamentos:** Selector conectado al catálogo de farmacia con campos para Dosis, Frecuencia y Duración del tratamiento.

---

### 5. Receta Médica Oficial Sagrada Familia (300 DPI)
![Receta Médica Oficial](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/05_receta_oficial.png)

* **Diseño Institucional Fiel:** Formato idéntico al talonario físico con logotipo `SA+RADA FAMILIA`, cruz teal, cédulas profesionales y dirección de Coatepec.
* **Cuadro Dietético en Azul:** Sección destacada de alimentos prohibidos durante el tratamiento.
* **Canales de Entrega:**
  * 🖨️ **Impresión directa:** 1 clic optimizado para impresoras de consultorio.
  * 📄 **Descarga PDF vectorial:** Generado con ReportLab.
  * 💬 **Envío por WhatsApp:** Abre conversación con el paciente con la receta y ubicación de Google Maps de la clínica.

---

### 6. Recepción, Agenda Multimédico y Citas
![Recepción y Agenda](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/06_recepcion.png)

* **Alta Rápida de Paciente (<1 min):** Registro exprés con folio automático consecutivo (`SF-XXXXX`) y selector de alergias.
* **Agenda Multimédico:** Selección entre Dr. Ricardo Ramírez (Medicina General) y Dra. Norma Cortina (Psicología).
* **Configuración de Tarifas:** Botón `⚙️ Configurar Tarifas` para definir los precios de consulta libremente y elegir si se exhiben u ocultan en el portal.
* **Confirmación WhatsApp:** Mensaje preformateado con fecha, hora y ubicación en Coatepec.
* **Privacidad (RBAC):** La recepcionista no tiene acceso a notas clínicas ni diagnósticos confidenciales.

---

### 7. Farmacia, Inventario y Surtido de Recetas
![Farmacia y Stock](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/07_farmacia.png)

* **Control de Existencias:** Catálogo con stock en tiempo real y buscador por principio activo o marca comercial.
* **Surtido de Recetas:** Búsqueda por folio de receta emitida y descuento automático de inventario al surtir.
* **Alerta de Mínimos:** Alertas en productos con stock inferior a 5 piezas.

---

### 8. Portal de Pacientes y Autoservicio
![Portal de Pacientes](file:///Volumes/Albert1TB/MAC/Documents/ProyectosAHD/Desarollos/Front-End/consultorio/docs/screenshots/08_portal.png)

* **Flujo en 3 Sencillos Pasos:**
  1. Selección de especialista y tarifa.
  2. Selección de fecha y horario disponible sin empalmes.
  3. Ingreso de WhatsApp y confirmación instantánea.
