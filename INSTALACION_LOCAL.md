# 🏥 Manual de Instalación Local - Centro Médico Sagrada Familia

Este documento detalla la instalación, puesta en marcha y conexión de dispositivos (Windows, Tablets Android, iPads y Celulares) para operar el **Sistema Clínico Inteligente y Expediente Electrónico** en modalidad **100% Local / Offline**, sin depender de internet para la consulta diaria y la emisión de recetas oficiales.

---

## 🏗️ Arquitectura de Funcionamiento Local

El sistema está diseñado bajo una arquitectura **Servidor Local Autónomo**:
1. **Computadora Central del Consultorio (Windows o Mac/Linux):**
   - Aloja la base de datos local SQLite (`consultorio.db`), los catálogos CIE-10, las firmas y la lógica médica.
   - Ejecuta el motor FastAPI que sirve tanto la API como la interfaz gráfica (Ionic / Angular pre-compilada) en el puerto `8000`.
   - **No requiere Node.js ni npm en la computadora del consultorio**, únicamente Python.
2. **Tablets y Celulares en la Clínica (Wi-Fi Local):**
   - Se conectan directamente a la computadora central a través de la red Wi-Fi del consultorio.
   - Funcionan como terminales portátiles para que los médicos pasen consulta en el consultorio, la recepción agende citas y la farmacia surta recetas.

---

## 💻 1. Instalación y Uso en Windows (PC Principal)

Tiene **tres modalidades** para instalar y ejecutar el sistema en Windows según su preferencia:

### Modalidad A: Instalador Ejecutable `.EXE` (Recomendado para Usuarios Finales)
1. **Asistente Oficial con Inno Setup (`.exe`):**
   - El script `windows/instalador_sagrada_familia.iss` está listo para compilarse con Inno Setup Compiler (herramienta gratuita estándar de la industria).
   - Genera el instalador **`Setup_Sagrada_Familia_v2.1.exe`** con interfaz gráfica guiada (*Bienvenida -> Selección de Directorio -> Casilla de Acceso Directo -> Instalar -> Finalizar*).
   - Incluye desinstalador limpio registrado en el Panel de Control de Windows.

2. **Compilación Nativa en 1 Clic con IExpress (Sin descargar nada):**
   - En cualquier equipo Windows, haga doble clic en `windows\compilar_instalador_exe.bat`.
   - Utiliza la herramienta interna de Windows `iexpress.exe` para empaquetar todo el sistema en un solo archivo binario: **`Instalador_Sagrada_Familia.exe`**.

### Modalidad B: Instalación Inmediata con Script Automatizado
1. Copie o descomprima la carpeta del proyecto en la computadora principal del consultorio.
2. Haga **doble clic** sobre el archivo:
   ```text
   instalar_windows.bat
   ```
3. El instalador realizará todo de manera automática:
   - Detecta si Python está instalado; si no lo tiene, lo descarga e instala silenciosamente.
   - Crea el entorno virtual (`venv`) e instala las dependencias médicas (FastAPI, ReportLab, Pillow, etc.).
   - Inicializa la base de datos clínica con médicos, farmacia, configuración de tarifas y catálogo de diagnósticos CIE-10.
   - Crea un **Acceso Directo en su Escritorio** con el icono oficial de la clínica titulado: **`Sagrada Familia - Clinica`**.

### Modalidad C: Lanzador Nativo `SagradaFamilia.exe` (Sin Consola Negra)
- Ejecute `windows\compilar_lanzador_exe.bat` para generar el archivo ejecutable **`SagradaFamilia.exe`**.
- Al hacer doble clic en `SagradaFamilia.exe`, el servidor clínico arranca de manera completamente invisible en segundo plano y abre su navegador en `http://localhost:8000` con el icono oficial de la clínica.

### Paso 2: Iniciar el Sistema Día a Día
Para iniciar la clínica cada mañana:
1. Haga doble clic en el acceso directo del Escritorio **`Sagrada Familia - Clinica`** (o en `iniciar_sistema.bat`).
2. Se abrirá automáticamente su navegador en:
   ```text
   http://localhost:8000
   ```
3. En la pantalla negra se mostrará la **dirección IP local** para que las tablets y celulares de los doctores puedan conectarse (por ejemplo: `http://192.168.1.50:8000`).
4. **Deje esa ventana minimizada mientras la clínica esté operando.**

### Paso 3: Detener el Sistema
Al finalizar la jornada laboral:
- Presione cualquier tecla en la ventana del servidor o haga doble clic en `detener_sistema.bat`.

---

## 📱 2. Instalación en Tablets y Celulares (Android e iPad/iOS)

Tiene **dos métodos** para usar el sistema en dispositivos móviles:

### Método A: Instalación Inmediata PWA (Recomendado - Sin Cables ni Tiendas)
Este método aprovecha la tecnología **Progressive Web App (PWA)** pre-configurada en el sistema:

1. Asegúrese de que la Tablet o Celular esté conectado al **mismo Wi-Fi** de la clínica.
2. Abra el navegador (**Google Chrome** en Android o **Safari** en iPad/iPhone).
3. Ingrese la dirección IP que muestra la computadora principal, por ejemplo:
   ```text
   http://192.168.1.50:8000
   ```
4. **Instalar en la pantalla de inicio:**
   - **En Android (Samsung Galaxy Tab, Lenovo, Xiaomi, etc.):** Aparecerá una barra inferior con el mensaje *"Agregar Sagrada Familia a la pantalla principal"* o presione los tres puntos `⋮` y elija **"Instalar aplicación"**.
   - **En iPad / iPhone (Safari):** Presione el botón **Compartir** (icono de cuadrado con flecha hacia arriba) y seleccione **"Agregar a pantalla de inicio"**.
5. **¡Listo!** En la pantalla de su Tablet aparecerá el icono oficial de Sagrada Familia. Al abrirlo, se ejecuta a pantalla completa como una **App Nativa**, sin barra de direcciones y optimizada para el tacto.

---

### Método B: Aplicación Nativa Android (APK Instalable)
Si la clínica prefiere instalar un archivo `.apk` directamente en sus tablets Android:

1. El proyecto cuenta con el entorno nativo de **Capacitor** pre-configurado en `frontend/android`.
2. Para compilar el archivo APK:
   - En una máquina con Android Studio o Android SDK instalado, ejecute:
     ```bash
     ./mobile/construir_apk.sh
     ```
   - O bien abra el proyecto en Android Studio con:
     ```bash
     cd frontend && npx cap open android
     ```
   - En Android Studio presione: **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
3. El archivo resultante estará en:
   ```text
   frontend/android/app/build/outputs/apk/debug/app-debug.apk
   ```
4. Transfiera el archivo `app-debug.apk` a la Tablet por cable USB, Bluetooth o WhatsApp e instálelo habilitando "Permitir orígenes desconocidos".

---

## 🔐 3. Credenciales y Perfiles de Acceso

| Perfil | Usuario | Contraseña | Permisos y Funciones |
| :--- | :--- | :--- | :--- |
| **Médico General** | `dr.ricardo` | `clinica2024` | Expediente completo, emisión de recetas oficiales, diagnóstico CIE-10, notas SOAP. |
| **Psicología** | `dra.norma` | `clinica2024` | Expediente psicológico, notas confidenciales de evolución, agenda. |
| **Recepción** | `recepcion` | `recepcion2024` | Monitor de sala de espera, llamado de pacientes, agenda multimédico, alta de pacientes. *(Notas médicas protegidas por privacidad)* |
| **Farmacia** | `farmacia` | `farmacia2024` | Catálogo de existencias, control de inventario, surtido de recetas. |

---

## 💾 4. Respaldo y Protección de Datos (NOM-004-SSA3)

Toda la información médica se almacena en el archivo local:
```text
backend/consultorio.db
```

### Para hacer un respaldo manual:
Basta con copiar el archivo `backend/consultorio.db` a una memoria USB externa.

### Para respaldo automatizado:
En Linux/Mac o Windows con Git Bash, ejecute:
```bash
./backup_database.sh
```
Esto creará una copia comprimida en la carpeta `backups/` con fecha y hora para cumplimiento de auditoría sanitaria.
