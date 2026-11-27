from typing import Optional

from pydantic import BaseModel, Field


class QuerySchema(BaseModel):
    query: str
    thread_id: Optional[str] = None
    user_role: str = "admin"
    allowed_regions: list[str] = Field(default_factory=list)