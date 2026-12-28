from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.membership import Membership
from app.models.course_assignment import CourseAssignment


def assign_course_to_employee(
    db: Session,
    organization_id,
    course_id,
    membership_id,
):
    # Vérifier que la formation appartient à l'entreprise
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.organization_id == organization_id,
    ).first()

    if not course:
        raise ValueError("Formation introuvable dans cette entreprise.")

    # Vérifier que l'employé est membre actif de l'entreprise
    membership = db.query(Membership).filter(
        Membership.id == membership_id,
        Membership.organization_id == organization_id,
        Membership.role == "learner",
        Membership.status == "active",
    ).first()

    if not membership:
        raise ValueError(
            "Employé introuvable, inactif ou non autorisé."
        )

    # Vérifier que la formation n'est pas déjà affectée
    existing_assignment = db.query(CourseAssignment).filter(
        CourseAssignment.course_id == course_id,
        CourseAssignment.membership_id == membership_id,
    ).first()

    if existing_assignment:
        raise ValueError(
            "Cette formation est déjà affectée à cet employé."
        )

    assignment = CourseAssignment(
        course_id=course_id,
        membership_id=membership_id,
        status="assigned",
    )

    try:
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        return assignment

    except Exception:
        db.rollback()
        raise


def get_employee_assignments(
    db: Session,
    membership_id,
):
    return (
        db.query(CourseAssignment)
        .filter(
            CourseAssignment.membership_id == membership_id
        )
        .order_by(CourseAssignment.assigned_at.desc())
        .all()
    )


def get_course_assignments(
    db: Session,
    course_id,
):
    return (
        db.query(CourseAssignment)
        .filter(
            CourseAssignment.course_id == course_id
        )
        .order_by(CourseAssignment.assigned_at.desc())
        .all()
    )
