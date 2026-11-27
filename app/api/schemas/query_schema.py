from typing import Optional

from pydantic import BaseModel, Field


class QuerySchema(BaseModel):
    query: str
    thread_id: Optional[str] = None
    user_role: str = "admin"
    allowed_regions: list[str] = Field(default_factory=list)


class ResumeSchema(BaseModel):
    thread_id: str
    user_choice: str


class FeedbackSchema(BaseModel):
    query: str
    sql: str
    is_positive: bool = True
    corrected_sql: Optional[str] = None
    description: str = ""
