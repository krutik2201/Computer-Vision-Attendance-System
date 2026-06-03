"""User CRUD schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2, max_length=200)
    roll_number: Optional[str] = None
    phone: Optional[str] = None
    role: str = "student"
    department_code: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=200)
    phone: Optional[str] = None
    department_code: Optional[str] = None
    is_active: Optional[bool] = None


class RoleOut(BaseModel):
    id: uuid.UUID
    name: str
    display_name: str
    model_config = {"from_attributes": True}


class DepartmentOut(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    roll_number: Optional[str]
    phone: Optional[str]
    profile_image: Optional[str]
    is_active: bool
    is_verified: bool
    is_face_registered: bool
    last_login_at: Optional[datetime]
    created_at: datetime
    role: RoleOut
    department: Optional[DepartmentOut] = None
    model_config = {"from_attributes": True}


class UserListItem(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    roll_number: Optional[str]
    is_active: bool
    is_face_registered: bool
    role: RoleOut
    department: Optional[DepartmentOut] = None
    model_config = {"from_attributes": True}
