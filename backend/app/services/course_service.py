
from sqlalchemy.orm import Session

from app.models.course import Course


def create_course(
    db: Session,
    organization_id,
    title: str,
    description: str | None = None,
):
    course = Course(
        organization_id=organization_id,
        title=title,
        description=description,
        status="draft",
    )

    try:
        db.add(course)
        db.commit()
        db.refresh(course)
        return course

    except Exception:
        db.rollback()
        raise


def get_organization_courses(
    db: Session,
    organization_id,
):
    return (
        db.query(Course)
        .filter(Course.organization_id == organization_id)
        .order_by(Course.created_at.desc())
        .all()
    )


def get_course(
    db: Session,
    course_id,
    organization_id,
):
    return db.query(Course).filter(
        Course.id == course_id,
        Course.organization_id == organization_id,
    ).first()


def update_course(
    db: Session,
    course: Course,
    title: str | None = None,
    description: str | None = None,
):
    if title is not None:
        course.title = title

    if description is not None:
        course.description = description

    try:
        db.commit()
        db.refresh(course)
        return course

    except Exception:
        db.rollback()
        raise


def delete_course(
    db: Session,
    course: Course,
):
    try:
        db.delete(course)
        db.commit()

    except Exception:
        db.rollback()
        raise

def get_employee_courses(
    db: Session,
    organization_id,
    membership_id,
):
    from app.models.course_assignment import CourseAssignment

    return (
        db.query(Course)
        .join(
            CourseAssignment,
            CourseAssignment.course_id == Course.id,
        )
        .filter(
            Course.organization_id == organization_id,
            CourseAssignment.membership_id == membership_id,
            CourseAssignment.status == "assigned",
        )
        .order_by(Course.created_at.desc())
        .all()
    )
