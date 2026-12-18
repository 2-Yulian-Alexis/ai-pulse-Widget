import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

RSS_FEEDS = [
    ("Google AI Blog", "https://blog.google/innovation-and-ai/technology/ai/rss/"),
    ("MIT Technology Review", "https://www.technologyreview.com/feed/"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("Hugging Face Blog", "https://huggingface.co/blog/feed.xml"),
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("NVIDIA Blog", "https://blogs.nvidia.com/feed/"),
]

def fetch_rss_items(limit_per_feed=5):
    items = []
    headers = {"User-Agent": "AI-Pulse-Bot/1.0"}
    for source_name, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for entry in root.findall(".//item")[:limit_per_feed]:
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                pub = (entry.findtext("pubDate") or "").strip()
                if title and link:
                    items.append({"source": source_name, "title": title, "url": link, "date": pub})
            for entry in root.findall(".//{http://www.w3.org/2005/Atom}entry")[:limit_per_feed]:
                title = (entry.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
                link_el = entry.find("{http://www.w3.org/2005/Atom}link")
                link = link_el.attrib.get("href", "") if link_el is not None else ""
                if title and link:
                    items.append({"source": source_name, "title": title, "url": link, "date": "Hoy"})
        except Exception:
            continue
    return items[:25]

def call_gemini(prompt):
    models = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-flash-lite"]
    last_error = None
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            print(f"Modelo {model} devolvió HTTP {e.code}: {err_body}")
            last_error = e
            if e.code == 404:
                continue
            raise
    raise last_error

def main():
    raw_news = fetch_rss_items()
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    prompt = f"""
Hoy es {today_str}. Con base en estos titulares recientes de fuentes confiables:
{json.dumps(raw_news, ensure_ascii=False)}

Devuelve EXCLUSIVAMENTE un JSON válido con esta estructura exacta:
{{
  "updatedAt": "{today_str}",
  "news": [
    {{
      "id": "n1",
      "title": "Titular claro en español",
      "source": "Nombre del medio",
      "domain": "dominio.com",
      "date": "fecha corta en español",
      "category": "Una de: Modelos | Agentes & MCP | Seguridad | Hardware & Ciencia",
      "summary": "Resumen completo en español de 2 a 3 oraciones explicando qué pasó y por qué importa.",
      "url": "URL original exacta de la lista"
    }}
  ],
  "projects": [
    {{
      "id": "p1",
      "title": "Título del proyecto en español",
      "stack": "Una de: Hardware & IoT | Visión & Audio | Ciberseguridad | Agentes & Dev | Automatización",
      "difficulty": "Accesible o Intermedio",
      "duration": "Ej: 3 horas o 1 fin de semana",
      "summary": "Descripción breve en 1 oración.",
      "howTo": "Resumen claro de cómo funciona de principio a fin.",
      "needs": ["recurso 1", "recurso 2", "recurso 3"],
      "skills": ["conocimiento 1", "conocimiento 2", "conocimiento 3"],
      "tags": ["tag1", "tag2", "tag3"],
      "steps": ["Paso 1", "Paso 2", "Paso 3"]
    }}
  ],
  "tools": [
    {{
      "id": "t1",
      "title": "Combinación brillante de herramientas con IA",
      "category": "Una de: Automatización | IA Local | Productividad | Dev & Código | Hardware & IoT",
      "badge": "Etiqueta corta",
      "whatItDoes": "Explicación práctica de qué logra en el día a día o en proyectos.",
      "stackFlow": "Herramienta A → Herramienta B → Resultado",
      "tip": "Consejo práctico corto."
    }}
  ]
}}

Reglas:
- Incluye exactamente 10 noticias en "news" (si hay menos titulares, completa con los más relevantes de la lista sin inventar URLs).
- Incluye 5 proyectos diversos en "projects" (uno de cada categoría) inspirados en las noticias de hoy.
- Incluye 5 ideas prácticas en "tools" (una de cada categoría).
- Todo el texto visible debe estar en español natural.
"""
    result = call_gemini(prompt)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("data.json actualizado correctamente.")

if __name__ == "__main__":
    main()
