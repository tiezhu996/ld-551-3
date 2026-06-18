from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.user import UserResponse


class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(default="", max_length=1000)

    @field_validator("rating")
    @classmethod
    def check_rating_range(cls, v: int) -> int:
        if v < 1 or v > 5:
            raise ValueError("评分必须在 1 到 5 之间")
        return v


class ReviewUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)


class ReviewResponse(BaseModel):
    id: int
    user_id: int
    course_id: int
    rating: int
    comment: str
    created_at: datetime
    updated_at: datetime
    user: UserResponse | None = None

    model_config = {"from_attributes": True}


class ReviewSummary(BaseModel):
    average_rating: float
    total_count: int
