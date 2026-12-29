from fastapi import status


class DomainException(Exception):
    status_code = status.HTTP_400_BAD_REQUEST
    title = "Domain Error"
    default_message = "A domain error occurred."
    headers: dict[str, str] | None = None

    def __init__(
        self,
        message: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.message = message if message is not None else self.default_message
        self.headers = headers
        super().__init__(self.message)


class StorageErrorException(DomainException):
    status_code = status.HTTP_502_BAD_GATEWAY
    title = "Storage Service Error"
    default_message = "An error occurred while communicating with the storage provider."


class TokenExpiredException(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Token Expired"
    default_message = "Token has expired."


class InvalidTokenException(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Invalid Token"
    default_message = "Invalid token."


class AuthenticationRequiredException(DomainException):
    status_code = status.HTTP_401_UNAUTHORIZED
    title = "Authentication Required"
    default_message = "You must be registered and signed in to perform this action."


class AdminRequiredException(DomainException):
    status_code = status.HTTP_403_FORBIDDEN
    title = "Forbidden"
    default_message = "Admin privileges are required to perform this action."


class RateLimitExceededException(DomainException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    title = "Too Many Requests"
    default_message = "Too many requests. Please try again later."
