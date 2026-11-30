#!/usr/bin/env bash
# ==============================================================================
# Script de Respaldo Automatizado de Expediente Clínico - Sagrada Familia
# Cumplimiento con la NOM-004-SSA3-2012 (Conservación de expedientes por 5 años)
# ==============================================================================

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKUP_DIR="${PROJECT_DIR}/backups"
DB_SRC="${PROJECT_DIR}/backend/sagrada_familia.db"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/sagrada_familia_${TIMESTAMP}.db"

mkdir -p "${BACKUP_DIR}"

if [ ! -f "${DB_SRC}" ]; then
    echo "⚠️ Error: Base de datos no encontrada en ${DB_SRC}"
    exit 1
fi

echo "🏥 Creando respaldo de expediente clínico Sagrada Familia..."
# Respaldo seguro mediante SQLite (copia consistente)
sqlite3 "${DB_SRC}" ".backup '${BACKUP_FILE}'"

if [ -f "${BACKUP_FILE}" ]; then
    # Comprimir respaldo para optimizar almacenamiento
    gzip -f "${BACKUP_FILE}"
    echo "✅ Respaldo exitoso: ${BACKUP_FILE}.gz"
    echo "📦 Tamaño: $(ls -lh "${BACKUP_FILE}.gz" | awk '{print $5}')"
else
    echo "❌ Error al crear el respaldo."
    exit 1
fi

# Mantener los últimos 30 respaldos automáticos
echo "🧹 Purgando respaldos antiguos (conservando los últimos 30)..."
ls -t "${BACKUP_DIR}"/*.gz 2>/dev/null | tail -n +31 | xargs rm -f 2>/dev/null

echo "✅ Proceso de respaldo completado."
