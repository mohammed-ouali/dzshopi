from fastapi import status

from app.core.exceptions import DomainException


class InvalidCredentialsException(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Invalid Credentials"
    default_message = "Invalid email or password."


class InvalidTokenException(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Invalid Token"
    default_message = "Invalid or expired token."
