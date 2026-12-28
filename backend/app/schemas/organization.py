
from pydantic import BaseModel, Field


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    industry: str | None = None
    description: str | None = None


class OrganizationResponse(BaseModel):
    id: str
    name: str
    industry: str | None
    description: str | None
    company_code: str
