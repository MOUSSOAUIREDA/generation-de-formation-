
from datetime import datetime

from pydantic import BaseModel, Field


class OrganizationMemberResponse(BaseModel):
    membership_id: str
    user_id: str
    first_name: str
    last_name: str
    email: str
    role: str
    status: str
    joined_at: datetime


class JoinOrganizationRequest(BaseModel):
    company_code: str = Field(
        min_length=11,
        max_length=11,
        pattern=r"^FG-[A-Z0-9]{8}$"
    )


class JoinRequestResponse(BaseModel):
    message: str
    organization_name: str
    status: str


class PendingRequestResponse(BaseModel):
    membership_id: str
    user_id: str
    first_name: str
    last_name: str
    email: str
    role: str
    status: str
