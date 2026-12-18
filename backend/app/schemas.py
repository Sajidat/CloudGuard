from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator
from .models import Role, Priority, Status

class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            value = value.strip().lower()
            import re
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
                raise ValueError("Adresse email invalide")
        return value
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    email: str
    role: Role

class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: str

class IncidentCreate(BaseModel):
    title: str = Field(min_length=4, max_length=180)
    description: str = Field(min_length=5, max_length=5000)
    priority: Priority = Priority.MEDIUM
    service_id: str
    assigned_to: str | None = None

class IncidentUpdate(BaseModel):
    status: Status | None = None
    priority: Priority | None = None
    assigned_to: str | None = None

class IncidentOut(BaseModel):
    id: str
    title: str
    description: str
    priority: Priority
    status: Status
    service_id: str
    service_name: str
    created_by: str
    creator_name: str
    assigned_to: str | None
    assignee_name: str | None
    created_at: datetime
    updated_at: datetime

class HistoryOut(BaseModel):
    id: str
    action: str
    before_value: str | None
    after_value: str | None
    created_at: datetime
    actor_name: str
