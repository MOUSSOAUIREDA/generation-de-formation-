from sqlalchemy.orm import Session

from app.models.lesson import Lesson


def create_lesson(
    db: Session,
    module_id,
    data
):
    lesson = Lesson(
        module_id=module_id,
        title=data.title,
        content=data.content,
        position=data.position,
    )

    db.add(lesson)
    db.commit()
    db.refresh(lesson)

    return lesson


def get_module_lessons(db: Session, module_id):
    return db.query(Lesson).filter(
        Lesson.module_id == module_id
    ).order_by(Lesson.position).all()


def get_lesson(db: Session, lesson_id, module_id):
    return db.query(Lesson).filter(
        Lesson.id == lesson_id,
        Lesson.module_id == module_id,
    ).first()


def update_lesson(db: Session, lesson, data):
    update_data = data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(lesson, key, value)

    db.commit()
    db.refresh(lesson)

    return lesson


def delete_lesson(db: Session, lesson):
    db.delete(lesson)
    db.commit()