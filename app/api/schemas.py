from uuid import UUID
from pydantic import BaseModel, Field


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_id: str | None = None
    session_id: UUID | None = None


class Balance(BaseModel):
    assets: str
    liabilities: str
    equity: str
    tolerance: str = "0.01"


class FactQuery(BaseModel):
    document_id: str
    metric: str = Field(max_length=100)
    fiscal_year: int = Field(ge=1900, le=2200)
    scope: str
    currency: str
    unit: str
