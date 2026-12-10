from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)


class Citation(BaseModel):
    title: str
    section: str
    doc_id: str | None = None
    section_id: str | None = None
    label: str | None = None  # e.g. "Leave Policy v2, Annual Leave" (answer-key style)


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation] = []