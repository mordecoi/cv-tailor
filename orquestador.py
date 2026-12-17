import argparse
import os
from pathlib import Path

# Importamos tus módulos modulares
from src.tailorCV import optimize_cv
from src.renderHTML import json_to_html
from src.creadorPDF import html_to_pdf # Tu script original intacto

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
TEMPLATES_DIR = PROJECT_ROOT / "templates"

def main():
    # 1. Manejo de argumentos por terminal
    parser = argparse.ArgumentParser(description="Generador automático de CVs ATS-friendly")
    parser.add_argument("oferta", help="Texto de la oferta laboral o ruta a un archivo .txt")
    parser.add_argument("nombre_salida", nargs='?', default="CV_Facundo_Tailored", help="Nombre del archivo PDF de salida (opcional)")
    args = parser.parse_args()

    # Chequeo rápido de seguridad
    if not os.environ.get("GEMINI_API_KEY"):
        print("ERROR: La variable de entorno GEMINI_API_KEY no está configurada.")
        print("PowerShell (Windows): $env:GEMINI_API_KEY='tu_clave_nueva'")
        print("Bash/Zsh (Linux/Mac): export GEMINI_API_KEY='tu_clave_nueva'")
        return 1

    # Si pasaste la ruta de un archivo, lee el contenido; si no, asume que pegaste el texto
    if Path(args.oferta).is_file():
        with open(args.oferta, 'r', encoding='utf-8') as f:
            job_desc_text = f.read()
    else:
        job_desc_text = args.oferta

    # 2. Configuración de rutas (relativas a la carpeta del proyecto, no al cwd)
    base_cv_file = DATA_DIR / "job_data.json"
    if not base_cv_file.is_file():
        print(f"ERROR: No existe {base_cv_file}.")
        print("Copiá data/job_data.example.json a data/job_data.json y completalo con tus datos.")
        return 1
    structure_file = DATA_DIR / "cv_template_structure.json"
    template_dir = TEMPLATES_DIR
    template_name = "cv_template_base.html"

    html_temporal = Path("cv_generado_temp.html")
    nombre_salida = args.nombre_salida.strip()
    pdf_final = Path(f"{nombre_salida}.pdf") if not nombre_salida.lower().endswith(".pdf") else Path(nombre_salida)

    try:
        print("🧠 1/3 Consultando a Gemini para adaptar el perfil...")
        tailored_data = optimize_cv(base_cv_file, structure_file, job_desc_text)

        print("📝 2/3 Generando estructura HTML...")
        json_to_html(tailored_data, template_dir, template_name, html_temporal)

        print("🖨️  3/3 Convirtiendo a PDF (Playwright)...")
        html_to_pdf(html_temporal, pdf_final, one_page=True)

        # Limpieza del archivo temporal
        if html_temporal.exists():
            html_temporal.unlink()

        print(f"✅ ¡Éxito! Tu CV a medida fue guardado como: {pdf_final}")

    except Exception as e:
        print(f"❌ Ocurrió un error en el pipeline: {e}")
        if html_temporal.exists():
            html_temporal.unlink()
        return 1

    return 0

if __name__ == "__main__":
    raise SystemExit(main())