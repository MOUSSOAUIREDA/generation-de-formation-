import logging
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_organization_role
from app.generative_ai.course_pipeline import generate_and_save_course
from app.generative_ai.lesson_generator import generate_lesson_content
from app.generative_ai.quiz_pipeline import generate_and_save_quiz
from app.generative_ai.rag import (
    answer_question_with_rag,
    build_rag_context,
    delete_document,
    get_document,
    get_organization_documents,
    ingest_document,
    retrieve_relevant_chunks,
)
from app.generative_ai.schemas import (
    CourseGenerationRequest,
    DocumentAskRequest,
    DocumentAskResponse,
    DocumentDetailResponse,
    DocumentResponse,
)
from app.generative_ai.visual_generator import generate_lesson_visual_svg
from app.models.document_chunk import DocumentChunk
from app.models.lesson import Lesson
from app.models.module import Module
from app.models.quiz import Quiz
from app.models.user import User
from app.schemas.lesson import LessonResponse
from app.schemas.quiz import QuizResponse
from app.services.course_service import get_course
from app.services.lesson_service import get_lesson
from app.services.module_service import get_module

logger = logging.getLogger(__name__)

router = APIRouter(tags=["IA Générative & RAG"])


# ==========================================
# 1. DOCUMENTS RAG
# ==========================================


@router.post(
    "/organizations/{organization_id}/documents/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    organization_id: UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    membership=Depends(require_organization_role("company_admin")),
    db: Session = Depends(get_db),
):
    try:
        file_bytes = await file.read()
        return ingest_document(
            db=db,
            organization_id=organization_id,
            uploaded_by_user_id=current_user.id,
            filename=file.filename or "document.txt",
            file_bytes=file_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        db.rollback()
        logger.exception("Erreur lors de l'importation du document RAG.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors du traitement du document.",
        ) from exc


@router.get(
    "/organizations/{organization_id}/documents/",
    response_model=list[DocumentResponse],
)
def list_documents(
    organization_id: UUID,
    membership=Depends(require_organization_role("company_admin")),
    db: Session = Depends(get_db),
):
    return get_organization_documents(db=db, organization_id=organization_id)


@router.get(
    "/organizations/{organization_id}/documents/{document_id}",
    response_model=DocumentDetailResponse,
)
def retrieve_document(
    organization_id: UUID,
    document_id: UUID,
    membership=Depends(require_organization_role("company_admin")),
    db: Session = Depends(get_db),
):
    document = get_document(db=db, document_id=document_id, organization_id=organization_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable.")

    first_chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.chunk_index)
        .limit(2)
        .all()
    )
    preview = "\n\n".join(c.content for c in first_chunks)[:1500]

    return DocumentDetailResponse(
        id=document.id,
        organization_id=document.organization_id,
        uploaded_by_user_id=document.uploaded_by_user_id,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        char_count=document.char_count,
        chunk_count=document.chunk_count,
        status=document.status,
        error_message=document.error_message,
        created_at=document.created_at,
        preview=preview,
    )


@router.delete("/organizations/{organization_id}/documents/{document_id}")
def remove_document(
    organization_id: UUID,
    document_id: UUID,
    membership=Depends(require_organization_role("company_admin")),
    db: Session = Depends(get_db),
):
    document = get_document(db=db, document_id=document_id, organization_id=organization_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable.")

    delete_document(db=db, document=document)
    return {"message": "Document supprimé avec succès."}


@router.post(
    "/organizations/{organization_id}/documents/{document_id}/ask",
    response_model=DocumentAskResponse,
)
def ask_document(
    organization_id: UUID,
    document_id: UUID,
    payload: DocumentAskRequest,
    membership=Depends(require_organization_role("company_admin")),
    db: Session = Depends(get_db),
):
    document = get_document(db=db, document_id=document_id, organization_id=organization_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document introuvable.")

    try:
        return answer_question_with_rag(
            db=db,
            document=document,
            question=payload.question,
            top_k=payload.top_k,
        )
    except Exception as exc:
        logger.exception("Erreur lors de la requête RAG sur le document.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de l'analyse du document.",
        ) from exc


# ==========================================
# 2. GÉNÉRATION DE FORMATION COMPLÈTE
# ==========================================


@router.post(
    "/organizations/{organization_id}/courses/generate",
    status_code=status.HTTP_201_CREATED,
)
def generate_course_with_ai(
    organization_id: UUID,
    generation_data: CourseGenerationRequest,
    membership=Depends(require_organization_role("company_admin")),
    db: Session = Depends(get_db),
):
    try:
        result = generate_and_save_course(
            db=db,
            organization_id=organization_id,
            topic=generation_data.topic,
            level=generation_data.level,
            objectives=generation_data.objectives,
            source_document_id=generation_data.source_document_id,
            generate_quizzes=generation_data.generate_quizzes,
            questions_per_quiz=generation_data.questions_per_quiz,
            generate_visuals=generation_data.generate_visuals,
        )
        course = result["course"]
        return {
            "message": "Formation générée avec succès.",
            "course_id": str(course.id),
            "title": course.title,
            "modules_count": result["modules_count"],
            "lessons_count": result["lessons_count"],
            "visuals_count": result["visuals_count"],
            "quizzes_count": result["quizzes_count"],
            "quizzes_failed_count": result["quizzes_failed_count"],
            "source_document_id": result["source_document_id"],
            "source_document_name": result["source_document_name"],
        }
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        logger.exception("ERREUR DETAILLEE GENERATION FORMATION")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur lors de la génération de la formation.",
        ) from exc


# ==========================================
# 3. GÉNÉRATION DE LEÇON & SCHÉMA VISUEL SVG
# ==========================================


def _resolve_lesson_context(db: Session, organization_id: UUID, course_id: UUID, module_id: UUID, lesson_id: UUID):
    course = get_course(db, course_id, organization_id)
    if not course:
        raise HTTPException(status_code=404, detail="Formation introuvable.")
    module = get_module(db, module_id, course.id)
    if not module:
        raise HTTPException(status_code=404, detail="Module introuvable.")
    lesson = get_lesson(db, lesson_id, module.id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Leçon introuvable.")
    return course, module, lesson


@router.post(
    "/organizations/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/generate",
    response_model=LessonResponse,
)
def generate_lesson_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(require_organization_role("company_admin")),
):
    course, module, lesson = _resolve_lesson_context(db, organization_id, course_id, module_id, lesson_id)

    if lesson.content and lesson.content.strip():
        raise HTTPException(status_code=409, detail="Cette leçon possède déjà un contenu.")

    description = course.description or ""
    level = "Débutant"
    objectives = description
    for line in description.splitlines():
        if line.startswith("Niveau :"):
            level = line.replace("Niveau :", "", 1).strip()
        elif line.startswith("Objectifs :"):
            objectives = line.replace("Objectifs :", "", 1).strip()

    try:
        lesson_rag_context = None
        if course.source_document_id:
            scored_chunks = retrieve_relevant_chunks(
                db=db,
                document_id=course.source_document_id,
                query=f"{module.title} {lesson.title}",
                top_k=6,
            )
            lesson_rag_context = build_rag_context(scored_chunks, max_chars=12000)

        content = generate_lesson_content(
            lesson_title=lesson.title,
            module_title=module.title,
            course_title=course.title,
            level=level,
            objectives=objectives,
            rag_context=lesson_rag_context,
        )
        if not content or not content.strip():
            raise ValueError("Le contenu généré est vide.")

        lesson.content = content
        db.commit()
        db.refresh(lesson)
        return lesson
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Erreur lors de la génération du contenu.") from exc


@router.post(
    "/organizations/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/generate-visual",
    response_model=LessonResponse,
)
def generate_lesson_visual_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    regenerate: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(require_organization_role("company_admin")),
):
    course, module, lesson = _resolve_lesson_context(db, organization_id, course_id, module_id, lesson_id)

    if not lesson.content or not lesson.content.strip():
        raise HTTPException(
            status_code=400,
            detail="La leçon doit avoir un contenu avant de générer un schéma.",
        )

    if lesson.visual_svg and not regenerate:
        return lesson

    lesson_rag_context = None
    if course.source_document_id:
        scored_chunks = retrieve_relevant_chunks(
            db=db,
            document_id=course.source_document_id,
            query=f"{module.title} {lesson.title}",
            top_k=5,
        )
        lesson_rag_context = build_rag_context(scored_chunks, max_chars=6000)

    try:
        lesson.visual_svg = generate_lesson_visual_svg(
            lesson_title=lesson.title,
            lesson_content=lesson.content,
            rag_context=lesson_rag_context,
        )
        db.commit()
        db.refresh(lesson)
        return lesson
    except Exception as exc:
        db.rollback()
        logger.exception("Erreur lors de la génération du schéma visuel.")
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la génération du schéma visuel : {exc}",
        ) from exc


@router.post("/organizations/{organization_id}/courses/{course_id}/visuals/generate-missing")
def generate_missing_course_visuals_route(
    organization_id: UUID,
    course_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(require_organization_role("company_admin")),
):
    course = get_course(db, course_id, organization_id)
    if not course:
        raise HTTPException(status_code=404, detail="Formation introuvable.")

    modules = (
        db.query(Module)
        .filter(Module.course_id == course_id)
        .order_by(Module.position)
        .all()
    )

    created, already_existing, failed = [], [], []

    for module in modules:
        lessons = (
            db.query(Lesson)
            .filter(Lesson.module_id == module.id)
            .order_by(Lesson.position)
            .all()
        )
        for lesson in lessons:
            if lesson.visual_svg and lesson.visual_svg.strip():
                already_existing.append(str(lesson.id))
                continue
            if not lesson.content or not lesson.content.strip():
                failed.append({"lesson_id": str(lesson.id), "lesson_title": lesson.title, "error": "Leçon vide."})
                continue
            try:
                lesson_rag_context = None
                if course.source_document_id:
                    scored_chunks = retrieve_relevant_chunks(
                        db=db,
                        document_id=course.source_document_id,
                        query=f"{module.title} {lesson.title}",
                        top_k=5,
                    )
                    lesson_rag_context = build_rag_context(scored_chunks, max_chars=6000)

                lesson.visual_svg = generate_lesson_visual_svg(
                    lesson_title=lesson.title,
                    lesson_content=lesson.content,
                    rag_context=lesson_rag_context,
                )
                db.commit()
                created.append({"lesson_id": str(lesson.id), "lesson_title": lesson.title})
            except Exception as exc:
                db.rollback()
                failed.append({"lesson_id": str(lesson.id), "lesson_title": lesson.title, "error": str(exc)})

    return {
        "course_id": str(course.id),
        "course_title": course.title,
        "created_count": len(created),
        "existing_count": len(already_existing),
        "failed_count": len(failed),
        "failed": failed,
    }


# ==========================================
# 4. GÉNÉRATION DE QUIZ IA
# ==========================================


@router.post("/organizations/{organization_id}/courses/{course_id}/quizzes/generate-missing")
def generate_missing_course_quizzes_route(
    organization_id: UUID,
    course_id: UUID,
    number_of_questions: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(require_organization_role("company_admin")),
):
    if not 1 <= number_of_questions <= 30:
        raise HTTPException(
            status_code=400,
            detail="Le nombre de questions doit être entre 1 et 30.",
        )

    course = get_course(db, course_id, organization_id)
    if not course:
        raise HTTPException(status_code=404, detail="Formation introuvable.")

    modules = (
        db.query(Module)
        .filter(Module.course_id == course_id)
        .order_by(Module.position)
        .all()
    )

    created, already_existing, failed = [], [], []

    for module in modules:
        lessons = (
            db.query(Lesson)
            .filter(Lesson.module_id == module.id)
            .order_by(Lesson.position)
            .all()
        )
        for lesson in lessons:
            existing_quiz = db.query(Quiz).filter(Quiz.lesson_id == lesson.id).first()
            if existing_quiz:
                already_existing.append({
                    "lesson_id": str(lesson.id),
                    "lesson_title": lesson.title,
                    "quiz_id": str(existing_quiz.id),
                })
                continue
            try:
                lesson_rag_context = None
                if course.source_document_id:
                    scored_chunks = retrieve_relevant_chunks(
                        db=db,
                        document_id=course.source_document_id,
                        query=f"{module.title} {lesson.title}",
                        top_k=6,
                    )
                    lesson_rag_context = build_rag_context(scored_chunks, max_chars=12000)

                quiz = generate_and_save_quiz(
                    db=db,
                    lesson_id=lesson.id,
                    number_of_questions=number_of_questions,
                    rag_context=lesson_rag_context,
                )
                created.append({
                    "lesson_id": str(lesson.id),
                    "lesson_title": lesson.title,
                    "quiz_id": str(quiz.id),
                    "questions_count": len(quiz.questions),
                })
            except Exception as exc:
                db.rollback()
                failed.append({
                    "lesson_id": str(lesson.id),
                    "lesson_title": lesson.title,
                    "error": str(exc),
                })

    return {
        "course_id": str(course.id),
        "course_title": course.title,
        "questions_per_quiz": number_of_questions,
        "total_lessons": len(created) + len(already_existing) + len(failed),
        "created_count": len(created),
        "existing_count": len(already_existing),
        "failed_count": len(failed),
        "created": created,
        "already_existing": already_existing,
        "failed": failed,
    }


@router.post(
    "/organizations/{organization_id}/courses/{course_id}/modules/{module_id}/lessons/{lesson_id}/quizzes/generate",
    response_model=QuizResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_quiz_route(
    organization_id: UUID,
    course_id: UUID,
    module_id: UUID,
    lesson_id: UUID,
    number_of_questions: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    membership=Depends(require_organization_role("company_admin")),
):
    if not 1 <= number_of_questions <= 30:
        raise HTTPException(
            status_code=400,
            detail="Le nombre de questions doit être entre 1 et 30.",
        )

    course, module, lesson = _resolve_lesson_context(
        db, organization_id, course_id, module_id, lesson_id
    )

    try:
        lesson_rag_context = None
        if course.source_document_id:
            scored_chunks = retrieve_relevant_chunks(
                db=db,
                document_id=course.source_document_id,
                query=f"{module.title} {lesson.title}",
                top_k=6,
            )
            lesson_rag_context = build_rag_context(scored_chunks, max_chars=12000)

        return generate_and_save_quiz(
            db=db,
            lesson_id=lesson.id,
            number_of_questions=number_of_questions,
            rag_context=lesson_rag_context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Erreur lors de la génération du quiz.") from exc
