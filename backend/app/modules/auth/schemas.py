from datetime import datetime
from typing import List

from pydantic import BaseModel, EmailStr, Field


# ── Authentification ────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class ActivativateAccountRequest(BaseModel):
    token: str
    password: str = Field(min_length=8)


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Utilisateurs ─────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    cin: str | None = None
    phone_number: str | None = None
    role_id: int


class UserUpdate(BaseModel):
    full_name: str | None = None
    role_id: int | None = None
    cin: str | None = None
    phone_number: str | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    cin: str | None = None
    phone_number: str | None = None
    role_id: int
    forest_id: int | None = None
    forest_ids: list[int] = []
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class RoleInUser(BaseModel):
    id: int
    name: str
    permissions: list[str]

    class Config:
        from_attributes = True


class UserWithRoleResponse(UserResponse):
    role: RoleInUser


# ── Rôles ────────────────────────────────────────────────────────────────────

class RoleCreate(BaseModel):
    name: str
    permissions: List[str] = []
    description: str | None = None


class RoleUpdate(BaseModel):
    name: str | None = None
    permissions: List[str] | None = None
    description: str | None = None


class RoleResponse(BaseModel):
    id: int
    name: str
    permissions: List[str]
    description: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Affectations ─────────────────────────────────────────────────────────────

class AssignRequest(BaseModel):
    forest_id: int


class SupervisorAssignRequest(BaseModel):
    forest_id: int


class AssignmentResponse(BaseModel):
    user_id: int
    forest_id: int | None

    class Config:
        from_attributes = True


class SupervisorAssignmentResponse(BaseModel):
    user_id: int
    forest_ids: list[int]

    class Config:
        from_attributes = True
