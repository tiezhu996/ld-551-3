from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.exceptions.course import CourseNotFoundException, CoursePermissionException
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.review import Review
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewUpdate
from app.services.audit_service import AuditService


class ReviewService:
    @staticmethod
    def _recalculate_course_rating(db: Session, course_id: int) -> None:
        result = db.query(
            func.avg(Review.rating).label("avg_rating"),
            func.count(Review.id).label("count")
        ).filter(Review.course_id == course_id).first()

        course = db.get(Course, course_id)
        if course:
            avg_rating = float(result.avg_rating) if result.avg_rating else 0.0
            course.rating = round(avg_rating, 1)

    @staticmethod
    def get_reviews_by_course(
        db: Session,
        course_id: int,
        page: int = 1,
        size: int = 10
    ) -> tuple[int, list[Review]]:
        course = db.get(Course, course_id)
        if not course:
            raise CourseNotFoundException()

        query = db.query(Review).options(joinedload(Review.user)).filter(
            Review.course_id == course_id
        ).order_by(Review.created_at.desc())

        total = query.count()
        reviews = query.offset((page - 1) * size).limit(size).all()
        return total, reviews

    @staticmethod
    def get_review_summary(db: Session, course_id: int) -> tuple[float, int]:
        result = db.query(
            func.avg(Review.rating).label("avg_rating"),
            func.count(Review.id).label("count")
        ).filter(Review.course_id == course_id).first()

        avg_rating = float(result.avg_rating) if result.avg_rating else 0.0
        count = int(result.count) if result.count else 0
        return round(avg_rating, 1), count

    @staticmethod
    def create_review(
        db: Session,
        user: User,
        course_id: int,
        payload: ReviewCreate,
        ip_address: str | None = None
    ) -> Review:
        course = db.get(Course, course_id)
        if not course:
            raise CourseNotFoundException()

        enrollment = db.query(Enrollment).filter_by(
            user_id=user.id, course_id=course_id
        ).first()
        if not enrollment:
            raise CoursePermissionException("只有已购买课程的学员才能发表评价")

        existing = db.query(Review).filter_by(
            user_id=user.id, course_id=course_id
        ).first()
        if existing:
            raise CoursePermissionException("您已经评价过该课程")

        review = Review(
            user_id=user.id,
            course_id=course_id,
            rating=payload.rating,
            comment=payload.comment
        )
        db.add(review)
        db.flush()

        ReviewService._recalculate_course_rating(db, course_id)

        AuditService.record(
            db,
            user_id=user.id,
            action="CREATE",
            entity="Review",
            entity_id=str(review.id),
            after_data={"course_id": course_id, "rating": payload.rating},
            ip_address=ip_address
        )

        db.commit()
        db.refresh(review)
        return review

    @staticmethod
    def update_review(
        db: Session,
        user: User,
        review_id: int,
        payload: ReviewUpdate,
        ip_address: str | None = None
    ) -> Review:
        review = db.get(Review, review_id)
        if not review:
            raise CourseNotFoundException("评价不存在")

        if review.user_id != user.id:
            raise CoursePermissionException("只能修改自己的评价")

        before = {"rating": review.rating, "comment": review.comment}
        update_data = payload.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(review, key, value)

        ReviewService._recalculate_course_rating(db, review.course_id)

        AuditService.record(
            db,
            user_id=user.id,
            action="UPDATE",
            entity="Review",
            entity_id=str(review.id),
            before_data=before,
            after_data=update_data,
            ip_address=ip_address
        )

        db.commit()
        db.refresh(review)
        return review

    @staticmethod
    def delete_review(
        db: Session,
        user: User,
        review_id: int,
        ip_address: str | None = None
    ) -> None:
        review = db.get(Review, review_id)
        if not review:
            raise CourseNotFoundException("评价不存在")

        if review.user_id != user.id:
            raise CoursePermissionException("只能删除自己的评价")

        course_id = review.course_id
        db.delete(review)
        db.flush()

        ReviewService._recalculate_course_rating(db, course_id)

        AuditService.record(
            db,
            user_id=user.id,
            action="DELETE",
            entity="Review",
            entity_id=str(review_id),
            before_data={"course_id": course_id, "rating": review.rating},
            ip_address=ip_address
        )

        db.commit()

    @staticmethod
    def get_user_review_for_course(
        db: Session,
        user_id: int,
        course_id: int
    ) -> Review | None:
        return db.query(Review).filter_by(
            user_id=user_id, course_id=course_id
        ).first()
