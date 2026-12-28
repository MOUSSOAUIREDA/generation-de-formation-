
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import engine

from app.api.auth import router as auth_router
from app.api.organizations import router as organizations_router
from app.api.memberships import router as memberships_router
from app.api.courses import router as courses_router
from app.api.modules import router as modules_router
from app.api.lessons import router as lessons_router
from app.api.quizzes import router as quizzes_router
from app.generative_ai.router import router as generative_ai_router


app = FastAPI(
    title="FormaGen AI API",
    description="Plateforme intelligente de gestion et de génération de formations",
    version="1.0.0",
)


# Enregistrement des routes
app.include_router(auth_router)
app.include_router(organizations_router)
app.include_router(memberships_router)
app.include_router(courses_router)
app.include_router(modules_router)
app.include_router(lessons_router)
app.include_router(quizzes_router)
app.include_router(generative_ai_router)


@app.get("/")
def root():
    return {
        "message": "Bienvenue sur FormaGen AI API",
        "status": "running",
    }


@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "api": "healthy",
            "database": "connected",
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail={
                "api": "running",
                "database": "disconnected",
            },
        )
