from typing import Literal, Optional

from pydantic import BaseModel, Field


class UserContext(BaseModel):
    user_id: str = "anonymous"
    role: Literal["admin", "region_manager", "analyst"] = "admin"
    allowed_regions: list[str] = Field(default_factory=list)


class FeatureFlags(BaseModel):
    enable_verified_cache: bool = True
    enable_nl2dsl: bool = True
    enable_l3_react: bool = True
    enable_rls: bool = True
    enable_clarification: bool = True


class QueryKeywords(BaseModel):
    column_keywords: list[str] = Field(default_factory=list)
    metric_keywords: list[str] = Field(default_factory=list)
    value_keywords: list[str] = Field(default_factory=list)


class PrunedSchema(BaseModel):
    selected_tables: dict[str, list[str]]
    selected_metrics: list[str]
    is_ambiguous: bool = Field(
        default=False,
        description="结合已召回Schema后仍无法消歧的业务口径问题",
    )
    clarification_question: Optional[str] = None
    clarification_options: list[str] = Field(default_factory=list)


class FilterCondition(BaseModel):
    column: str
    op: Literal["=", "!=", ">", ">=", "<", "<=", "IN", "LIKE"]
    value: str | int | float | list[str | int | float]


class SemanticDSL(BaseModel):
    can_compile: bool
    metrics: list[str] = Field(default_factory=list)
    dimensions: list[str] = Field(default_factory=list)
    filters: list[FilterCondition] = Field(default_factory=list)
    order_by: Optional[str] = None
    order_dir: Literal["ASC", "DESC"] = "DESC"
    limit: int = 100
