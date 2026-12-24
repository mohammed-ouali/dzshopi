from fastapi import status

from app.core.exceptions import DomainException


class UserNotFoundException(DomainException):
    status_code = status.HTTP_404_NOT_FOUND
    title = "User Not Found"
    default_message = "User not found."


class EmailAlreadyExistsException(DomainException):
    status_code = status.HTTP_409_CONFLICT
    title = "Email Already Exists"
    default_message = "A user with this email already exists."


class UserInactiveException(DomainException):
    status_code = status.HTTP_403_FORBIDDEN
    title = "User Inactive"
    default_message = "User account is inactive or disabled."
