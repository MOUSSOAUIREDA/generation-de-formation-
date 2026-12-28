
import json
import re

from app.generative_ai.client import generate_text


ALLOWED_QUESTION_TYPES = {
    "single_choice",
    "multiple_choice",
    "true_false",
}


def validate_quiz_data(
    quiz_data: dict,
    expected_questions: int,
) -> dict:

    if not isinstance(quiz_data, dict):
        raise ValueError("Le format du quiz est invalide.")

    for field in ("title", "description", "questions"):
        if field not in quiz_data:
            raise ValueError(
                f"Champ obligatoire manquant : {field}"
            )

    if not isinstance(quiz_data["title"], str) or not quiz_data["title"].strip():
        raise ValueError("Le titre du quiz est invalide.")

    questions = quiz_data["questions"]

    if not isinstance(questions, list):
        raise ValueError("Les questions doivent être une liste.")

    if len(questions) != expected_questions:
        raise ValueError(
            f"Le quiz doit contenir exactement "
            f"{expected_questions} questions."
        )

    for index, question in enumerate(questions, start=1):

        if not isinstance(question, dict):
            raise ValueError(f"Question {index} invalide.")

        question_type = question.get("question_type")
        answers = question.get("answers")

        if question_type not in ALLOWED_QUESTION_TYPES:
            raise ValueError(
                f"Type de question invalide : {question_type}"
            )

        if (
            not isinstance(question.get("content"), str)
            or not question["content"].strip()
        ):
            raise ValueError(
                f"Énoncé manquant pour la question {index}."
            )

        if not isinstance(answers, list) or len(answers) < 2:
            raise ValueError(
                f"La question {index} doit avoir au moins deux réponses."
            )

        correct_answers = 0

        for answer in answers:

            if not isinstance(answer, dict):
                raise ValueError(
                    f"Réponse invalide dans la question {index}."
                )

            if (
                not isinstance(answer.get("content"), str)
                or not answer["content"].strip()
            ):
                raise ValueError(
                    "Le contenu d'une réponse est manquant."
                )

            if not isinstance(answer.get("is_correct"), bool):
                raise ValueError(
                    "Le champ is_correct doit être un booléen."
                )

            explanation = answer.get("explanation")

            if (
                not isinstance(explanation, str)
                or not explanation.strip()
            ):
                raise ValueError(
                    "Chaque réponse doit avoir une explication pédagogique."
                )

            if answer["is_correct"]:
                correct_answers += 1

        if correct_answers == 0:
            raise ValueError(
                f"La question {index} ne possède aucune bonne réponse."
            )

        if question_type == "single_choice" and correct_answers != 1:
            raise ValueError(
                f"La question {index} doit avoir une seule bonne réponse."
            )

        if question_type == "multiple_choice" and correct_answers < 2:
            raise ValueError(
                f"La question {index} doit avoir au moins deux bonnes réponses."
            )

        if question_type == "true_false":

            if len(answers) != 2:
                raise ValueError(
                    "Une question vrai/faux doit avoir exactement deux réponses."
                )

            answer_labels = {
                answer["content"].strip().lower()
                for answer in answers
            }

            if answer_labels != {"vrai", "faux"}:
                raise ValueError(
                    "Une question vrai/faux doit proposer Vrai et Faux."
                )

        points = question.get("points")

        if (
            not isinstance(points, int)
            or isinstance(points, bool)
            or points < 1
        ):
            raise ValueError(
                f"Nombre de points invalide pour la question {index}."
            )

        question["position"] = index

    passing_score = quiz_data.get("passing_score", 70)

    if (
        not isinstance(passing_score, int)
        or isinstance(passing_score, bool)
        or not 0 <= passing_score <= 100
    ):
        raise ValueError(
            "Le score de réussite doit être entre 0 et 100."
        )

    quiz_data["passing_score"] = passing_score

    return quiz_data


def generate_quiz_content(
    lesson_title: str,
    lesson_content: str,
    number_of_questions: int = 5,
    rag_context: str | None = None,
) -> dict:

    if not lesson_content or not lesson_content.strip():
        raise ValueError("La leçon ne contient aucun contenu.")

    if (
        not isinstance(number_of_questions, int)
        or isinstance(number_of_questions, bool)
        or number_of_questions < 1
    ):
        raise ValueError(
            "Le nombre de questions doit être positif."
        )

    rag_block = ""
    if rag_context and rag_context.strip():
        rag_block = f"""
EXTRAITS DU DOCUMENT SOURCE (RAG) :
{rag_context.strip()}

"""

    prompt = f"""
Tu es un expert en ingénierie pédagogique et en évaluation.

Crée un quiz professionnel à partir de cette leçon.

TITRE DE LA LEÇON :
{lesson_title}

CONTENU DE LA LEÇON :
{lesson_content}
{rag_block}
NOMBRE EXACT DE QUESTIONS :
{number_of_questions}

CONSIGNES PÉDAGOGIQUES :

- Évalue la compréhension, l'analyse et l'application.
- Utilise les types single_choice, multiple_choice et true_false.
- Chaque question doit être directement liée au contenu de la leçon.
- Les mauvaises réponses doivent être crédibles.
- Chaque réponse doit avoir une explication pédagogique détaillée.
- Explique pourquoi les mauvaises réponses sont incorrectes.
- Ne répète pas les mêmes questions.
- N'invente aucune information absente de la leçon.
- Chaque question vaut au moins un point.
- Varie les types de questions lorsque c'est pertinent.

FORMAT JSON ATTENDU :

{{
    "title": "Évaluation de la leçon",
    "description": "Évaluation des connaissances acquises",
    "passing_score": 70,
    "questions": [
        {{
            "content": "Énoncé de la question",
            "question_type": "single_choice",
            "points": 2,
            "position": 1,
            "answers": [
                {{
                    "content": "Réponse A",
                    "is_correct": true,
                    "explanation": "Explication pédagogique détaillée."
                }},
                {{
                    "content": "Réponse B",
                    "is_correct": false,
                    "explanation": "Explication de cette erreur."
                }}
            ]
        }}
    ]
}}

RÈGLES OBLIGATOIRES :

- Retourne uniquement un JSON valide.
- N'utilise aucun bloc Markdown.
- Respecte exactement le nombre de questions demandé.
- single_choice : exactement une bonne réponse.
- multiple_choice : au moins deux bonnes réponses.
- true_false : exactement deux réponses, Vrai et Faux.
- Fournis une explication pour chaque réponse.
- Le contenu doit être en français.
"""

    response = generate_text(prompt)

    if not response or not response.strip():
        raise ValueError("Gemini n'a retourné aucun contenu.")

    cleaned_response = response.strip()

    fence_match = re.match(
        r"^```(?:json)?\s*(.*?)\s*```$",
        cleaned_response,
        re.DOTALL | re.IGNORECASE,
    )
    if fence_match:
        cleaned_response = fence_match.group(1).strip()

    try:
        quiz_data = json.loads(cleaned_response)

    except json.JSONDecodeError as exc:
        raise ValueError(
            "La réponse de Gemini n'est pas un JSON valide."
        ) from exc

    return validate_quiz_data(
        quiz_data,
        number_of_questions,
    )
