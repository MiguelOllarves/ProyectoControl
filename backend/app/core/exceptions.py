from __future__ import annotations

from fastapi import HTTPException, status


class AppError(HTTPException):
    def __init__(self, status_code: int, message: str, code: str = "APP_ERROR", details: dict | None = None):
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message, "details": details or {}},
        )


def bad_request(message: str, code: str = "VALIDATION_ERROR", details: dict | None = None) -> AppError:
    return AppError(status.HTTP_400_BAD_REQUEST, message, code, details)


def unauthorized(message: str = "No autenticado o sesión expirada") -> AppError:
    return AppError(status.HTTP_401_UNAUTHORIZED, message, "UNAUTHORIZED")


def forbidden(message: str = "No tienes permisos para acceder a este recurso o dependencia") -> AppError:
    return AppError(status.HTTP_403_FORBIDDEN, message, "FORBIDDEN")


def not_found(message: str = "Recurso no encontrado") -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, message, "NOT_FOUND")


def conflict(message: str, code: str = "CONFLICT") -> AppError:
    return AppError(status.HTTP_409_CONFLICT, message, code)
