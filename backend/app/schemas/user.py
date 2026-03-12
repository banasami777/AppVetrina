import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserMeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    phone: str | None
    avatar_url: str | None
    latitude: float | None
    longitude: float | None
    is_active: bool


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    avatar_url: str | None = Field(default=None, max_length=500)


class UserLocationUpdateRequest(BaseModel):
    latitude: float
    longitude: float
