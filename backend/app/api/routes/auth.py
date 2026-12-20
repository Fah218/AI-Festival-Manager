"""Student signup and login endpoints backed by SQLite."""

from __future__ import annotations

import hashlib
import hmac
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.student import Student
from app.schemas.auth import (
    StudentAuthResponse,
    StudentLoginRequest,
    StudentOut,
    StudentSignupRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, hex_hash = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), hex_hash)


@router.post("/signup", response_model=StudentAuthResponse, status_code=status.HTTP_201_CREATED)
def student_signup(payload: StudentSignupRequest, db: Session = Depends(get_db)) -> StudentAuthResponse:
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(Student).where(Student.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    student = Student(
        name=payload.name.strip(),
        email=normalized_email,
        roll_no=payload.roll_no.strip(),
        password_hash=_hash_password(payload.password),
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    return StudentAuthResponse(
        student=StudentOut(
            id=student.id,
            name=student.name,
            email=student.email,
            roll_no=student.roll_no,
        ),
        token=secrets.token_urlsafe(32),
    )


@router.post("/login", response_model=StudentAuthResponse)
def student_login(payload: StudentLoginRequest, db: Session = Depends(get_db)) -> StudentAuthResponse:
    normalized_email = payload.email.strip().lower()
    student = db.scalar(select(Student).where(Student.email == normalized_email))
    if student is None or not _verify_password(payload.password, student.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    return StudentAuthResponse(
        student=StudentOut(
            id=student.id,
            name=student.name,
            email=student.email,
            roll_no=student.roll_no,
        ),
        token=secrets.token_urlsafe(32),
    )
