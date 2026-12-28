from sqlalchemy.orm import Session

from app.models.module import Module


def create_module(
    db: Session,
    course_id,
    title: str,
    description: str | None = None,
    position: int = 1,
):
    module = Module(
        course_id=course_id,
        title=title,
        description=description,
        position=position,
    )

    try:
        db.add(module)
        db.commit()
        db.refresh(module)
        return module
    except Exception:
        db.rollback()
        raise


def get_course_modules(db: Session, course_id):
    return (
        db.query(Module)
        .filter(Module.course_id == course_id)
        .order_by(Module.position)
        .all()
    )


def get_module(db: Session, module_id, course_id):
    return db.query(Module).filter(
        Module.id == module_id,
        Module.course_id == course_id,
    ).first()


def update_module(
    db: Session,
    module: Module,
    title: str | None = None,
    description: str | None = None,
    position: int | None = None,
):
    if title is not None:
        module.title = title

    if description is not None:
        module.description = description

    if position is not None:
        module.position = position

    try:
        db.commit()
        db.refresh(module)
        return module
    except Exception:
        db.rollback()
        raise


def delete_module(db: Session, module: Module):
    try:
        db.delete(module)
        db.commit()
    except Exception:
        db.rollback()
        raise
