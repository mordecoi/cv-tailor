from google import genai
import os

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3-flash-preview", contents="Explain how AI works in a few words"
)
print(response.text)

# Asegúrate de tener tu variable de entorno configurada
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

print("Modelos disponibles para generateContent:")
print("-" * 40)

# Iteramos sobre los modelos y filtramos los que soportan generación de contenido
for model in client.models.list():
    methods = getattr(model, "supported_generation_methods", None) or []
    if "generateContent" in methods:
        print(model.name)
