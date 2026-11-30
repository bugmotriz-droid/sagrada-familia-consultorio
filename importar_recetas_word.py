#!/usr/bin/env python3
"""
MIGRACIÓN MASIVA DE RECETAS EN WORD (.docx)
Sagrada Familia • Centro Médico Integral • Coatepec, Veracruz

Este script lee todos los archivos .docx colocados en la carpeta 'recetas_word/'
y los importa automáticamente a la base de datos clínica SQLite, creando los
expedientes de pacientes y recetas oficiales Sagrada Familia correspondientes.
"""

import os
import sys
import glob

# Agregar directorio backend al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.word_importer import (
    extract_text_from_docx_bytes,
    parse_prescription_text,
    save_imported_prescription_to_db,
)

CARPETA_WORD = os.path.join(os.path.dirname(__file__), "recetas_word")

def main():
    print("=" * 75)
    print("   🏥 SAGRADA FAMILIA • CENTRO MÉDICO INTEGRAL")
    print("      IMPORTADOR MASIVO DE RECETAS EN WORD (.docx)")
    print("=" * 75)
    print()

    if not os.path.exists(CARPETA_WORD):
        os.makedirs(CARPETA_WORD, exist_ok=True)
        print(f"[*] Se ha creado la carpeta: {CARPETA_WORD}")
        print("    👉 Coloque ahí sus archivos de recetas en formato .docx y vuelva a ejecutar este comando.")
        print()
        return

    archivos_docx = glob.glob(os.path.join(CARPETA_WORD, "*.docx"))
    
    # Excluir archivos temporales de Word que empiezan con ~$
    archivos_docx = [f for f in archivos_docx if not os.path.basename(f).startswith("~$")]

    if not archivos_docx:
        print(f"[!] No se encontraron archivos .docx en la carpeta: {CARPETA_WORD}")
        print("    Por favor copie sus recetas de Word a esa carpeta para importarlas.")
        print()
        return

    print(f"[*] Se encontraron {len(archivos_docx)} archivo(s) de Word para importar.")
    print("-" * 75)

    exitosos = 0
    errores = 0

    for i, ruta in enumerate(archivos_docx, 1):
        nombre_archivo = os.path.basename(ruta)
        print(f"[{i}/{len(archivos_docx)}] Procesando: {nombre_archivo}...", end=" ")
        
        try:
            with open(ruta, "rb") as f:
                content = f.read()

            raw_text = extract_text_from_docx_bytes(content)
            if not raw_text.strip():
                print("❌ [ERROR: Archivo vacío o ilegible]")
                errores += 1
                continue

            parsed = parse_prescription_text(raw_text)
            resultado = save_imported_prescription_to_db(parsed, origen=f"migracion_{nombre_archivo}")
            
            print(f"✅ OK")
            print(f"     • Paciente:    {resultado['paciente_nombre']}")
            print(f"     • Folio Receta:{resultado['folio_receta']}")
            print(f"     • Fármacos:    {resultado['total_medicamentos']} medicamento(s)")
            exitosos += 1

        except Exception as e:
            print(f"❌ Error: {str(e)}")
            errores += 1

    print("=" * 75)
    print(f"📊 RESUMEN DE LA MIGRACIÓN:")
    print(f"   Total de archivos procesados: {len(archivos_docx)}")
    print(f"   Recetas importadas con éxito: {exitosos}")
    print(f"   Archivos con error:          {errores}")
    print("=" * 75)
    print("Todas las recetas ya están disponibles en el sistema clínico,")
    print("listas para consultar, reimprimir o enviar por WhatsApp.")
    print()


if __name__ == "__main__":
    main()
