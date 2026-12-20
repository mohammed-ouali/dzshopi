from fastapi import status

from app.core.exceptions import DomainException


class InvalidCredentials(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Invalid Credentials"
    default_message = "Invalid email or password."


class InvalidToken(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Invalid Token"
    default_message = "Invalid or expired token."
