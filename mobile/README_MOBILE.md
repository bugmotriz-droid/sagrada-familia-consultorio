# 📱 Soporte Móvil y Tablets - Sagrada Familia

Este directorio contiene las herramientas y configuraciones para ejecutar el sistema clínico en Tablets (Android / iPad) y teléfonos celulares dentro de la red local del consultorio.

## 🚀 Opciones de Uso

### 1. Modo PWA (Recomendado)
- **Cero instalación manual de binarios:** Simplemente conecte la tablet a la red Wi-Fi del consultorio y navegue a `http://<IP-DEL-SERVIDOR>:8000`.
- Cuenta con `manifest.webmanifest`, soporte para pantalla completa (`standalone`), y almacenamiento de caché.
- En Chrome (Android) o Safari (iOS/iPadOS), presione **"Instalar aplicación"** o **"Agregar a pantalla de inicio"** para tener el acceso directo con icono institucional.

### 2. Modo Nativo Android (APK con Capacitor)
- El proyecto nativo de Android se encuentra en `frontend/android`.
- Se ha configurado con soporte para tráfico HTTP en red local (`android:usesCleartextTraffic="true"`).
- Para compilar el APK debug:
  - En Windows: doble clic en `mobile\construir_apk.bat`
  - En Linux/Mac: `./mobile/construir_apk.sh`
- Salida generada:
  `frontend/android/app/build/outputs/apk/debug/app-debug.apk`
