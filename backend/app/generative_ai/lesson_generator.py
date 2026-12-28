
from app.generative_ai.client import generate_text


def generate_lesson_content(
    lesson_title: str,
    module_title: str,
    course_title: str,
    level: str,
    objectives: str,
    rag_context: str | None = None,
) -> str:

    rag_block = ""
    if rag_context and rag_context.strip():
        rag_block = f"""
EXTRAITS DU DOCUMENT SOURCE DE RÉFÉRENCE (RAG) :
{rag_context.strip()}

IMPÉRATIF RAG :
- Appuie-toi prioritairement sur les extraits ci-dessus pour rédiger la leçon (définitions, concepts, méthodes, exemples, chiffres, règles).
- Reste fidèle au document source : n'invente aucune information qui contredirait le document.
- Si un point pédagogique classique complète la compréhension, indique-le clairement sans dénaturer la source.
"""

    prompt = f"""
Tu es un ingénieur pédagogique senior.

Crée une leçon complète, professionnelle et pédagogique.

FORMATION : {course_title}
MODULE : {module_title}
LEÇON : {lesson_title}
NIVEAU : {level}
OBJECTIFS : {objectives}
{rag_block}
Rédige la leçon en français avec exactement cette structure :

# {lesson_title}

## 1. Introduction
Présente le sujet, son importance et ses applications.

## 2. Objectifs pédagogiques
Présente les compétences à acquérir.

## 3. Prérequis
Explique les connaissances nécessaires.

## 4. Explication détaillée
Développe les concepts fondamentaux.
Pour chaque concept, donne :
- Une définition claire.
- Une explication progressive.
- Son fonctionnement.
- Un exemple concret.
- Les notions techniques importantes.

Utilise des sous-sections et des tableaux si nécessaire.

## 5. Exemple pratique
Présente un exemple professionnel détaillé.
Explique les étapes de réalisation.
Ajoute du code si le sujet est technique.

## 6. Erreurs fréquentes
Présente les erreurs, leurs causes et leurs conséquences.

## 7. Bonnes pratiques
Présente les méthodes recommandées et explique leur intérêt.

## 8. Étude de cas et exercice guidé
Propose un cas professionnel réaliste.
Ajoute un exercice et ses étapes de résolution.

## 9. Résumé
Résume les notions essentielles.

## 10. Points clés à retenir
Présente les connaissances importantes sous forme de liste.

CONSIGNES :
- Adapte les explications au niveau {level}.
- Utilise un français naturel et correct.
- Donne des explications suffisamment détaillées.
- Évite les répétitions.
- N'invente pas de faits techniques.
- Retourne uniquement le contenu de la leçon en Markdown.
- Termine toutes les sections.
"""

    content = generate_text(prompt)

    if not content or not content.strip():
        raise ValueError(
            f"Échec de génération de la leçon : {lesson_title}"
        )

    return content.strip()
