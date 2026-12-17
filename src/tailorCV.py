import json
import os
from google import genai
from google.genai import types


def _candidate_models() -> list[str]:
    """
    Devuelve una lista ordenada de modelos candidatos.
    Permite override por variable de entorno GEMINI_MODEL.
    """
    env_model = os.environ.get("GEMINI_MODEL")
    candidates = []
    if env_model:
        candidates.append(env_model)

    # Fallbacks estables/compatibles; evitamos depender solo de previews.
    candidates.extend([
        "gemini-3-flash-preview",
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
        "gemini-1.5-flash",
    ])

    # Elimina duplicados preservando orden.
    return list(dict.fromkeys(candidates))


def _extract_json_payload(raw_text: str) -> dict:
    """
    Intenta parsear JSON aunque el modelo lo devuelva envuelto en bloques markdown.
    """
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("La respuesta del modelo llegó vacía.")

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Caso común: ```json ... ```
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        fenced = "\n".join(lines).strip()
        try:
            return json.loads(fenced)
        except json.JSONDecodeError:
            text = fenced

    # Fallback: toma el objeto JSON más externo encontrado.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(text[start:end + 1])

    raise ValueError("No se pudo extraer un JSON válido desde la respuesta del modelo.")


def _as_string_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if value in (None, ""):
        return []
    return [str(value).strip()]


def _normalize_cv_payload(data: dict) -> dict:
    """
    Asegura que el diccionario final respete el shape esperado por Jinja.
    """
    if not isinstance(data, dict):
        data = {}

    experiencia = data.get("experiencia")
    if experiencia is None and isinstance(data.get("experience"), list):
        experiencia = data.get("experience")
    if not isinstance(experiencia, list):
        experiencia = []

    proyectos = data.get("proyectos")
    if proyectos is None and isinstance(data.get("projects"), list):
        proyectos = data.get("projects")
    if not isinstance(proyectos, list):
        proyectos = []

    educacion = data.get("educacion")
    if educacion is None and isinstance(data.get("education"), list):
        educacion = data.get("education")
    if not isinstance(educacion, list):
        educacion = []

    habilidades = data.get("habilidades")
    if habilidades is None and isinstance(data.get("skills"), dict):
        habilidades = data.get("skills")
    if not isinstance(habilidades, dict):
        habilidades = {"general": str(habilidades or "")}

    normalized_skills = {}
    for key, value in habilidades.items():
        if isinstance(value, list):
            normalized_skills[str(key)] = ", ".join(_as_string_list(value))
        else:
            normalized_skills[str(key)] = str(value)

    normalized_experiencia = []
    for item in experiencia:
        if not isinstance(item, dict):
            continue
        normalized_experiencia.append({
            "puesto": item.get("puesto") or item.get("role") or "",
            "empresa": item.get("empresa") or item.get("company") or "",
            "fecha": item.get("fecha") or item.get("period") or "",
            "logros": _as_string_list(item.get("logros") or item.get("highlights")),
        })

    normalized_proyectos = []
    for item in proyectos:
        if not isinstance(item, dict):
            continue
        normalized_proyectos.append({
            "nombre": item.get("nombre") or item.get("name") or "",
            "tecnologias": item.get("tecnologias") or item.get("technologies") or "",
            "fecha": item.get("fecha") or item.get("year") or "",
            "detalles": _as_string_list(item.get("detalles") or item.get("highlights")),
        })

    normalized_educacion = []
    for item in educacion:
        if not isinstance(item, dict):
            continue
        normalized_educacion.append({
            "titulo": item.get("titulo") or item.get("degree") or "",
            "institucion": item.get("institucion") or item.get("institution") or "",
            "fecha": item.get("fecha") or item.get("status") or item.get("estimated_graduation") or "",
        })

    return {
        "nombre": data.get("nombre") or data.get("name") or "",
        "resumen": data.get("resumen") or data.get("summary") or "",
        "ubicacion": data.get("ubicacion") or data.get("location") or "",
        "email": data.get("email") or "",
        "linkedin": data.get("linkedin") or "",
        "habilidades": normalized_skills,
        "experiencia": normalized_experiencia,
        "proyectos": normalized_proyectos,
        "educacion": normalized_educacion,
    }

def optimize_cv(base_cv_path: str, target_structure_path: str, job_description: str) -> dict:
    """
    Usa Gemini para filtrar la experiencia base y adaptarla a la oferta,
    devolviendo un diccionario compatible con la estructura del HTML.
    """
    # 1. Cargar los datos locales
    with open(base_cv_path, 'r', encoding='utf-8') as f:
        base_cv = json.load(f)
    
    with open(target_structure_path, 'r', encoding='utf-8') as f:
        target_structure = json.load(f)

    # 2. Inicializar cliente con variable de entorno (¡Seguridad primero!)
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

    # 3. Armar el Prompt
    prompt = f"""
    Actúa como un reclutador técnico experto en sistemas ATS.
    Tengo mi base de datos profesional en este JSON:
    {json.dumps(base_cv)}

    Y esta es la descripción de la oferta a la que quiero aplicar:
    {job_description}

    Tu tarea: Selecciona y reescribe mi experiencia, proyectos y habilidades para que hagan el mejor match posible con la oferta. 
    NO inventes experiencia que no tengo, solo resalta lo relevante.
    
    Devuelve la respuesta ESTRICTAMENTE en formato JSON, usando esta estructura exacta (llena los valores):
    {json.dumps(target_structure)}
    """

    # 4. Llamada a la API forzando salida JSON, con fallback de modelos
    response = None
    last_error = None
    for model_name in _candidate_models():
        try:
            print(f"Intentando optimizar CV con el modelo: {model_name}...")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3  # Baja temperatura para que sea analítico y no creativo
                ),
            )
            break
        except Exception as exc:
            error_text = str(exc).lower()
            retryable_or_switchable = (
                "not_found" in error_text
                or "not found" in error_text
                or "not supported" in error_text
                or "unavailable" in error_text
                or "high demand" in error_text
                or "resource_exhausted" in error_text
                or "too many requests" in error_text
                or "503" in error_text
                or "500" in error_text
                or "429" in error_text
            )
            if retryable_or_switchable:
                last_error = exc
                continue
            raise

    if response is None:
        raise RuntimeError(
            "No se encontró un modelo Gemini compatible para generate_content. "
            "Configurá GEMINI_MODEL con un nombre válido para tu cuenta/API. "
            f"Último error: {last_error}"
        )

    # Parseo tolerante + normalización al esquema que espera el template.
    parsed = _extract_json_payload(response.text)
    return _normalize_cv_payload(parsed)