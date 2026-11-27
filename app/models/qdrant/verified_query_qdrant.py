from typing import TypedDict


class VerifiedQueryQdrant(TypedDict):
    id: str
    query: str
    normalized_query: str
    sql: str
    description: str
