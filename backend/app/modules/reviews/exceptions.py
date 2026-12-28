from app.core.exceptions import DomainException


class ReviewNotFoundException(DomainException):
    status_code = 404
    title = "Review Not Found"
    default_message = "The requested review could not be found."


class ReviewAlreadyExistsException(DomainException):
    status_code = 409
    title = "Review Conflict"
    default_message = "You have already reviewed this product."


class ReviewNotAllowedException(DomainException):
    status_code = 403
    title = "Review Not Allowed"
    default_message = "You can only review products you have ordered."


class ReviewForbiddenException(DomainException):
    status_code = 403
    title = "Forbidden"
    default_message = "You do not have permission to perform this action on this review."
