
import json
import re

from app.generative_ai.client import generate_text
from app.generative_ai.schemas import CoursePlan


def _clean_json_response(response: str) -> str:
    cleaned = response.strip()
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return cleaned


def generate_course_plan(
    topic: str,
    level: str,
    objectives: str,
    rag_context: str | None = None,
) -> CoursePlan:

    rag_block = ""
    if rag_context and rag_context.strip():
        rag_block = f"""
DOCUMENT SOURCE DE RÉFÉRENCE (RAG) :
{rag_context.strip()}

IMPÉRATIF RAG :
- Base le titre, les 4 modules, leurs descriptions et les 12 leçons sur le contenu réel du document source ci-dessus.
- Reprends la terminologie, les concepts et la progression logique présents dans le document.
- Ne crée pas de modules hors sujet par rapport au document source.
"""

    prompt = f"""
Tu es un expert en ingénierie pédagogique.

Génère un plan de formation en respectant ces informations :

Sujet : {topic}
Niveau : {level}
Objectifs : {objectives}
{rag_block}
Contraintes :
- Exactement 4 modules.
- Exactement 3 leçons par module.
- Progression pédagogique logique.
- Titres clairs et descriptions détaillées.
- Contenu adapté au niveau demandé.

Retourne uniquement un JSON valide.
N'ajoute aucun texte avant ou après le JSON.
N'utilise pas de bloc Markdown.

Respecte exactement cette structure :

{{
    "title": "Titre de la formation",
    "level": "{level}",
    "objectives": "Objectifs de la formation",
    "modules": [
        {{
            "title": "Titre du module",
            "description": "Description du module",
            "lessons": [
                {{"title": "Titre de la leçon 1"}},
                {{"title": "Titre de la leçon 2"}},
                {{"title": "Titre de la leçon 3"}}
            ]
        }}
    ]
}}
"""

    response = generate_text(prompt)

    cleaned_response = _clean_json_response(response)

    try:
        data = json.loads(cleaned_response)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "La réponse de Gemini n'est pas un JSON valide."
        ) from exc

    course_plan = CoursePlan.model_validate(data)

    return course_plan
