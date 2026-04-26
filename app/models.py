from typing import Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    locality: Optional[str] = Field(
        default=None,
        description="Optional area hint like HSR, Indiranagar, Silk Board.",
    )


class SourceSnippet(BaseModel):
    title: str
    source_type: str
    content: str


class AskResponse(BaseModel):
    answer: str
    used_cache: bool = False
    sources: list[SourceSnippet] = Field(default_factory=list)
    locality_matched: bool = False
    llm_attempted: bool = False
    llm_model: Optional[str] = None
    generation_ms: Optional[int] = None
