"""Pydantic v2 schemas for Student authentication."""

from __future__ import annotations

from pydantic import BaseModel, Field


class StudentSignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    roll_no: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=6, max_length=128)


class StudentLoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class StudentOut(BaseModel):
    id: int
    name: str
    email: str
    roll_no: str


class StudentAuthResponse(BaseModel):
    student: StudentOut
    token: str
