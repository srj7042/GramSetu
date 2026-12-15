import uuid
from pydantic import BaseModel, Field, model_validator


class RegisterRequest(BaseModel):
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    email: str | None = Field(default=None, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    preferred_language: str = Field(default="hi", pattern="^(en|hi|mr)$")

    @model_validator(mode="after")
    def validate_contact(self) -> "RegisterRequest":
        if not self.phone and not self.email:
            raise ValueError("Either phone or email is required.")
        return self


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class AuthUserResponse(BaseModel):
    id: uuid.UUID
    phone: str | None
    email: str | None
    role: str
    is_demo: bool
    farmer_profile_id: uuid.UUID | None = None
    preferred_language: str | None = None
    full_name: str | None = None
    onboarding_completed: bool = False
