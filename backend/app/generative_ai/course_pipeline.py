import logging
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.module import Module
from app.models.lesson import Lesson
from app.models.document import Document

from app.generative_ai.course_generator import generate_course_plan
from app.generative_ai.lesson_generator import generate_lesson_content
from app.generative_ai.quiz_pipeline import generate_and_save_quiz
from app.generative_ai.visual_generator import generate_lesson_visual_svg
from app.generative_ai.rag import (
    build_rag_context,
    get_document_overview_text,
    retrieve_relevant_chunks,
)

logger = logging.getLogger(__name__)


def generate_and_save_course(
    db: Session,
    organization_id,
    topic: str,
    level: str,
    objectives: str,
    source_document_id: UUID | None = None,
    generate_quizzes: bool = False,
    questions_per_quiz: int = 5,
    generate_visuals: bool = True,
):
    # 0. Vérifier le document source si fourni (RAG)
    source_document: Document | None = None
    overview_context: str | None = None

    if source_document_id:
        source_document = (
            db.query(Document)
            .filter(
                Document.id == source_document_id,
                Document.organization_id == organization_id,
            )
            .first()
        )
        if not source_document:
            raise ValueError("Document source introuvable dans cette organisation.")

        overview_context = get_document_overview_text(
            db=db,
            document_id=source_document.id,
            max_chars=18000,
        )
        if not overview_context:
            raise ValueError("Le document source ne contient aucun texte exploitable.")

    # 1. Générer le plan de formation
    plan = generate_course_plan(
        topic=topic,
        level=level,
        objectives=objectives,
        rag_context=overview_context,
    )

    try:
        # 2. Créer la formation
        description_lines = [
            f"Niveau : {plan.level}",
            f"Objectifs : {plan.objectives}",
        ]
        if source_document:
            description_lines.append(f"Source RAG : {source_document.filename}")

        course = Course(
            organization_id=organization_id,
            title=plan.title,
            description="\n".join(description_lines),
            status="draft",
            source_document_id=source_document.id if source_document else None,
        )

        db.add(course)
        db.flush()

        total_lessons = 0
        visuals_count = 0
        created_lesson_records: list[tuple[UUID, str, str | None]] = []

        # 3. Créer les modules
        for module_position, module_data in enumerate(
            plan.modules,
            start=1,
        ):
            module = Module(
                course_id=course.id,
                title=module_data.title,
                description=module_data.description,
                position=module_position,
            )

            db.add(module)
            db.flush()

            # 4. Générer et enregistrer les leçons
            for lesson_position, lesson_data in enumerate(
                module_data.lessons,
                start=1,
            ):
                lesson_rag_context: str | None = None
                if source_document:
                    query = f"{module_data.title} {lesson_data.title}"
                    scored_chunks = retrieve_relevant_chunks(
                        db=db,
                        document_id=source_document.id,
                        query=query,
                        top_k=6,
                    )
                    lesson_rag_context = build_rag_context(
                        scored_chunks,
                        max_chars=12000,
                    )

                lesson_content = generate_lesson_content(
                    lesson_title=lesson_data.title,
                    module_title=module_data.title,
                    course_title=plan.title,
                    level=plan.level,
                    objectives=plan.objectives,
                    rag_context=lesson_rag_context,
                )

                lesson_visual_svg = None
                if generate_visuals:
                    try:
                        lesson_visual_svg = generate_lesson_visual_svg(
                            lesson_title=lesson_data.title,
                            lesson_content=lesson_content,
                            rag_context=lesson_rag_context,
                        )
                        visuals_count += 1
                    except Exception as exc:
                        logger.warning(
                            "Échec génération schéma visuel pour '%s' : %s",
                            lesson_data.title,
                            exc,
                        )

                lesson = Lesson(
                    module_id=module.id,
                    title=lesson_data.title,
                    content=lesson_content,
                    visual_svg=lesson_visual_svg,
                    position=lesson_position,
                )

                db.add(lesson)
                db.flush()
                created_lesson_records.append(
                    (lesson.id, lesson.title, lesson_rag_context)
                )
                total_lessons += 1

        # 5. Enregistrer la formation complète (modules + leçons)
        db.commit()
        db.refresh(course)

    except Exception:
        db.rollback()
        raise

    # 6. Générer les quiz automatiquement si demandé
    quizzes_count = 0
    quizzes_failed_count = 0

    if generate_quizzes:
        for lesson_id, lesson_title, lesson_rag_context in created_lesson_records:
            try:
                generate_and_save_quiz(
                    db=db,
                    lesson_id=lesson_id,
                    number_of_questions=questions_per_quiz,
                    rag_context=lesson_rag_context,
                )
                quizzes_count += 1
            except Exception as exc:
                db.rollback()
                quizzes_failed_count += 1
                logger.warning(
                    "Échec génération quiz automatique pour '%s' : %s",
                    lesson_title,
                    exc,
                )

    return {
        "course": course,
        "modules_count": len(plan.modules),
        "lessons_count": total_lessons,
        "visuals_count": visuals_count,
        "quizzes_count": quizzes_count,
        "quizzes_failed_count": quizzes_failed_count,
        "source_document_id": str(source_document.id) if source_document else None,
        "source_document_name": source_document.filename if source_document else None,
    }
