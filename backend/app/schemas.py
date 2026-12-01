"""Schemas shared across modules."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Body of every HTTPException response: FastAPI's default {"detail": ...} shape."""

    detail: str
