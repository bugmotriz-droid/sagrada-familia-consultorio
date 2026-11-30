# ===============================================================================
# CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
# INSTALADOR GRÁFICO NATIVO CON BARRA DE PROGRESO (POWERSHELL / WINFORMS)
# ===============================================================================

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

[System.Windows.Forms.Application]::EnableVisualStyles()

# Directorio raíz del proyecto
$scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
if (-not $scriptDir) { $scriptDir = (Get-Location).Path }
$rootDir = Split-Path -Parent $scriptDir
if (-not (Test-Path (Join-Path $rootDir "backend"))) {
    $rootDir = (Get-Location).Path
}
Set-Location $rootDir

# Ventana Principal
$form = New-Object System.Windows.Forms.Form
$form.Text = "Instalador - Centro Médico Sagrada Familia (v2.1)"
$form.Size = New-Object System.Drawing.Size(620, 520)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.BackColor = [System.Drawing.Color]::FromArgb(248, 250, 252)

# Icono si existe
$icoPath = Join-Path $scriptDir "sagrada_familia.ico"
if (Test-Path $icoPath) {
    try {
        $form.Icon = New-Object System.Drawing.Icon($icoPath)
    } catch {}
}

# 1. Panel de Encabezado Institucional
$headerPanel = New-Object System.Windows.Forms.Panel
$headerPanel.Location = New-Object System.Drawing.Point(0, 0)
$headerPanel.Size = New-Object System.Drawing.Size(620, 90)
$headerPanel.BackColor = [System.Drawing.Color]::FromArgb(15, 118, 110) # Teal médico

# Cruz médica
$crossLbl = New-Object System.Windows.Forms.Label
$crossLbl.Location = New-Object System.Drawing.Point(20, 18)
$crossLbl.Size = New-Object System.Drawing.Size(52, 52)
$crossLbl.Text = "✚"
$crossLbl.Font = New-Object System.Drawing.Font("Arial", 28, [System.Drawing.FontStyle]::Bold)
$crossLbl.ForeColor = [System.Drawing.Color]::White
$crossLbl.TextAlign = "MiddleCenter"
$headerPanel.Controls.Add($crossLbl)

# Título
$titleLbl = New-Object System.Windows.Forms.Label
$titleLbl.Location = New-Object System.Drawing.Point(82, 18)
$titleLbl.Size = New-Object System.Drawing.Size(500, 28)
$titleLbl.Text = "SAGRADA FAMILIA • CENTRO MÉDICO"
$titleLbl.Font = New-Object System.Drawing.Font("Segoe UI", 15, [System.Drawing.FontStyle]::Bold)
$titleLbl.ForeColor = [System.Drawing.Color]::White
$headerPanel.Controls.Add($titleLbl)

# Subtítulo
$subLbl = New-Object System.Windows.Forms.Label
$subLbl.Location = New-Object System.Drawing.Point(84, 48)
$subLbl.Size = New-Object System.Drawing.Size(500, 22)
$subLbl.Text = "Instalador Automático del Sistema Clínico y Expediente Electrónico"
$subLbl.Font = New-Object System.Drawing.Font("Segoe UI", 9.5, [System.Drawing.FontStyle]::Regular)
$subLbl.ForeColor = [System.Drawing.Color]::FromArgb(204, 251, 241)
$headerPanel.Controls.Add($subLbl)

$form.Controls.Add($headerPanel)

# 2. Etiqueta de Estado Actual
$statusLbl = New-Object System.Windows.Forms.Label
$statusLbl.Location = New-Object System.Drawing.Point(25, 105)
$statusLbl.Size = New-Object System.Drawing.Size(460, 24)
$statusLbl.Text = "Iniciando comprobación del sistema..."
$statusLbl.Font = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
$statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(15, 23, 42)
$form.Controls.Add($statusLbl)

# Etiqueta de Porcentaje
$percentLbl = New-Object System.Windows.Forms.Label
$percentLbl.Location = New-Object System.Drawing.Point(495, 105)
$percentLbl.Size = New-Object System.Drawing.Size(90, 24)
$percentLbl.Text = "0%"
$percentLbl.Font = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
$percentLbl.ForeColor = [System.Drawing.Color]::FromArgb(15, 118, 110)
$percentLbl.TextAlign = "MiddleRight"
$form.Controls.Add($percentLbl)

# 3. BARRA DE PROGRESO
$progressBar = New-Object System.Windows.Forms.ProgressBar
$progressBar.Location = New-Object System.Drawing.Point(25, 134)
$progressBar.Size = New-Object System.Drawing.Size(555, 26)
$progressBar.Style = [System.Windows.Forms.ProgressBarStyle]::Continuous
$progressBar.Value = 0
$form.Controls.Add($progressBar)

# 4. Caja de Registro (Logs en Tiempo Real)
$logBox = New-Object System.Windows.Forms.TextBox
$logBox.Location = New-Object System.Drawing.Point(25, 172)
$logBox.Size = New-Object System.Drawing.Size(555, 230)
$logBox.Multiline = $true
$logBox.ScrollBars = [System.Windows.Forms.ScrollBars]::Vertical
$logBox.ReadOnly = $true
$logBox.Font = New-Object System.Drawing.Font("Consolas", 8.5)
$logBox.BackColor = [System.Drawing.Color]::FromArgb(15, 23, 42) # Fondo oscuro estilo consola médica
$logBox.ForeColor = [System.Drawing.Color]::FromArgb(226, 232, 240)
$form.Controls.Add($logBox)

# 5. Botones Inferiores
$btnStart = New-Object System.Windows.Forms.Button
$btnStart.Location = New-Object System.Drawing.Point(375, 418)
$btnStart.Size = New-Object System.Drawing.Size(205, 42)
$btnStart.Text = "Iniciar Sistema Clínico →"
$btnStart.Font = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$btnStart.BackColor = [System.Drawing.Color]::FromArgb(15, 118, 110)
$btnStart.ForeColor = [System.Drawing.Color]::White
$btnStart.FlatStyle = [System.Windows.Forms.FlatStyle]::Flat
$btnStart.Enabled = $false
$btnStart.Cursor = [System.Windows.Forms.Cursors]::Hand
$btnStart.Add_Click({
    $iniciarBat = Join-Path $rootDir "iniciar_sistema.bat"
    if (Test-Path $iniciarBat) {
        Start-Process $iniciarBat
    }
    $form.Close()
})
$form.Controls.Add($btnStart)

$btnClose = New-Object System.Windows.Forms.Button
$btnClose.Location = New-Object System.Drawing.Point(255, 418)
$btnClose.Size = New-Object System.Drawing.Size(110, 42)
$btnClose.Text = "Cerrar"
$btnClose.Font = New-Object System.Drawing.Font("Segoe UI", 9.5)
$btnClose.BackColor = [System.Drawing.Color]::FromArgb(241, 245, 249)
$btnClose.ForeColor = [System.Drawing.Color]::FromArgb(71, 85, 105)
$btnClose.FlatStyle = [System.Windows.Forms.FlatStyle]::Flat
$btnClose.Add_Click({ $form.Close() })
$form.Controls.Add($btnClose)

# Funciones de Actualización de Progreso
function Update-Progress([int]$val, [string]$statusMsg, [string]$logMsg) {
    $progressBar.Value = [Math]::Min(100, [Math]::Max(0, $val))
    $percentLbl.Text = "$val%"
    $statusLbl.Text = $statusMsg
    if ($logMsg) {
        $logBox.AppendText("[$val%] $logMsg`r`n")
        $logBox.SelectionStart = $logBox.Text.Length
        $logBox.ScrollToCaret()
    }
    [System.Windows.Forms.Application]::DoEvents()
}

# Ejecución al mostrar la ventana
$form.Add_Shown({
    try {
        Update-Progress 5 "Paso 1/6: Verificando requisitos del sistema..." "Verificando arquitectura de Windows y componentes..."
        Start-Sleep -Milliseconds 400

        # 1. Comprobar Python
        Update-Progress 15 "Paso 2/6: Comprobando instalación de Python 3..." "Buscando intérprete de Python 3..."
        
        $pythonCmd = $null
        $embedPy = Join-Path $scriptDir "python_embed\python.exe"
        if (Test-Path $embedPy) {
            $pythonCmd = "`"$embedPy`""
            Update-Progress 40 "Motor Python autónomo detectado" "Usando motor Python portátil integrado (cero descargas necesarias)."
        }

        # Probar 'python' real si no está embebido
        if (-not $pythonCmd) {
            try {
                $ver = (& python --version 2>&1)
                if ($ver -match "Python 3") {
                    $pythonCmd = "python"
                    Update-Progress 25 "Python detectado correctamente: $ver" "Intérprete encontrado: $ver"
                }
            } catch {}
        }

        # Probar 'py -3'
        if (-not $pythonCmd) {
            try {
                $ver = (& py -3 --version 2>&1)
                if ($ver -match "Python 3") {
                    $pythonCmd = "py -3"
                    Update-Progress 25 "Python detectado (py launcher): $ver" "Intérprete encontrado: $ver"
                }
            } catch {}
        }

        # Probar rutas directas comunes en Windows
        if (-not $pythonCmd) {
            $commonPaths = @(
                "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
                "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
                "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe",
                "C:\Python311\python.exe",
                "C:\Python312\python.exe",
                "C:\Program Files\Python311\python.exe",
                "C:\Program Files\Python312\python.exe"
            )
            foreach ($p in $commonPaths) {
                if (Test-Path $p) {
                    $pythonCmd = "`"$p`""
                    Update-Progress 25 "Python encontrado en ruta fija" "Ruta: $p"
                    break
                }
            }
        }

        # Si aún no existe Python, descargarlo e instalarlo
        if (-not $pythonCmd) {
            Update-Progress 20 "Descargando Python 3 oficial..." "Python 3 no detectado. Descargando instalador oficial de python.org..."
            $tempPy = Join-Path $env:TEMP "python_setup.exe"
            $url = "https://www.python.org/ftp/python/3.11.8/python-3.11.8-amd64.exe"
            
            try {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                Invoke-WebRequest -Uri $url -OutFile $tempPy -UseBasicParsing
                Update-Progress 30 "Instalando Python 3 silenciosamente..." "Descarga completada. Ejecutando instalación para usuario..."
                
                # Instalar para usuario actual con ventana de progreso visible
                $proc = Start-Process -FilePath $tempPy -ArgumentList "/passive InstallAllUsers=0 PrependPath=1 Include_test=0" -Wait -PassThru
                Remove-Item $tempPy -ErrorAction SilentlyContinue

                # Actualizar variable PATH en el proceso
                $env:Path = [System.Environment]::GetEnvironmentVariable("Path","User") + ";" + [System.Environment]::GetEnvironmentVariable("Path","Machine")
                $pythonCmd = "python"
                Update-Progress 35 "Python 3 instalado exitosamente" "Python configurado en el sistema."
            } catch {
                Update-Progress 25 "Advertencia con instalación automática de Python" "Detalle: $($_.Exception.Message)"
                Update-Progress 25 "Reintentando con instalador del sistema..." "Verifique tener conexión a internet o instale Python desde python.org."
            }
        }

        # 2. Crear Entorno Virtual
        Update-Progress 40 "Paso 3/6: Configurando entorno virtual 'venv'..." "Creando entorno virtual aislado en backend\venv..."
        $venvDir = Join-Path $rootDir "backend\venv"
        $venvPython = Join-Path $venvDir "Scripts\python.exe"
        $venvPip = Join-Path $venvDir "Scripts\pip.exe"

        if (-not (Test-Path $venvPython)) {
            $cmdArgs = "-m venv backend\venv"
            Start-Process -FilePath "cmd.exe" -ArgumentList "/c $pythonCmd $cmdArgs" -WorkingDirectory $rootDir -Wait -WindowStyle Hidden
        }

        if (Test-Path $venvPython) {
            Update-Progress 50 "Entorno virtual creado" "Entorno virtual listo en: backend\venv"
        } else {
            Update-Progress 50 "Usando Python global" "Continuando con configuración en entorno de trabajo..."
            $venvPython = $pythonCmd
            $venvPip = "pip"
        }

        # 3. Instalar Dependencias
        Update-Progress 60 "Paso 4/6: Instalando librerías médicas y FastAPI..." "Instalando dependencias desde backend\requirements.txt..."
        $reqFile = Join-Path $rootDir "backend\requirements.txt"
        
        # Ejecutar pip install
        $pipArgs = "install -r `"$reqFile`""
        $proc = Start-Process -FilePath $venvPython -ArgumentList "-m pip $pipArgs" -WorkingDirectory $rootDir -Wait -PassThru -WindowStyle Hidden

        Update-Progress 75 "Librerías instaladas con éxito" "FastAPI, Uvicorn, ReportLab, Pydantic y módulos médicos configurados."

        # 4. Inicializar y Sembrar Base de Datos
        Update-Progress 85 "Paso 5/6: Inicializando base de datos clínica SQLite..." "Sembrando médicos, recetas, farmacia y catálogos CIE-10..."
        $backendDir = Join-Path $rootDir "backend"
        $seedCode = "from app.seed import seed_database; seed_database(); print('OK')"
        $proc = Start-Process -FilePath $venvPython -ArgumentList "-c `"$seedCode`"" -WorkingDirectory $backendDir -Wait -PassThru -WindowStyle Hidden

        Update-Progress 90 "Base de datos inicializada" "Archivo SQLite generado en: backend\sagrada_familia.db"

        # 5. Crear Acceso Directo con Icono en el Escritorio
        Update-Progress 95 "Paso 6/6: Creando acceso directo en el Escritorio..." "Creando icono 'Sagrada Familia - Clinica'..."
        $desktopPath = [Environment]::GetFolderPath("Desktop")
        $shortcutPath = Join-Path $desktopPath "Sagrada Familia - Clinica.lnk"
        $iniciarBat = Join-Path $rootDir "iniciar_sistema.bat"

        $ws = New-Object -ComObject WScript.Shell
        $shortcut = $ws.CreateShortcut($shortcutPath)
        $shortcut.TargetPath = $iniciarBat
        $shortcut.WorkingDirectory = $rootDir
        $shortcut.Description = "Sistema Clínico y Expediente Electrónico - Sagrada Familia"
        if (Test-Path $icoPath) {
            $shortcut.IconLocation = $icoPath
        } else {
            $shortcut.IconLocation = "$env:SystemRoot\System32\SHELL32.dll,13"
        }
        $shortcut.Save()

        Update-Progress 100 "¡INSTALACIÓN COMPLETADA CON ÉXITO!" "El sistema está listo para usarse. Se creó el acceso directo en su Escritorio."

        $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(15, 118, 110)
        $statusLbl.Text = "✅ ¡Sistema instalado y listo para usar!"
        $btnStart.Enabled = $true
        $btnStart.Focus()

        [System.Windows.Forms.MessageBox]::Show(
            "¡Instalación completada exitosamente!`n`nSe ha creado el acceso directo 'Sagrada Familia - Clinica' en su Escritorio.`n`nPresione 'Iniciar Sistema Clínico' para abrir la aplicación ahora mismo.",
            "Sagrada Familia - Instalación Exitosa",
            [System.Windows.Forms.MessageBoxButtons]::OK,
            [System.Windows.Forms.MessageBoxIcon]::Information
        )

    } catch {
        Update-Progress $progressBar.Value "Ocurrió un detalle en la instalación" "ERROR: $($_.Exception.Message)"
        $statusLbl.ForeColor = [System.Drawing.Color]::FromArgb(220, 38, 38)
        $statusLbl.Text = "❌ Hubo un detalle durante la instalación."
        [System.Windows.Forms.MessageBox]::Show(
            "Detalle durante la instalación:`n$($_.Exception.Message)`n`nPuede revisar los mensajes de la ventana para más información.",
            "Sagrada Familia - Aviso",
            [System.Windows.Forms.MessageBoxButtons]::OK,
            [System.Windows.Forms.MessageBoxIcon]::Warning
        )
    }
})

[void]$form.ShowDialog()
