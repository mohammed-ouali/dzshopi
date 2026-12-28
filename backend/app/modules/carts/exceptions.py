from app.core.exceptions import DomainException


class CartNotFoundException(DomainException):
    status_code = 404
    title = "Cart Not Found"
    default_message = "The requested cart could not be found."


class CartItemNotFoundException(DomainException):
    status_code = 404
    title = "Cart Item Not Found"
    default_message = "The requested cart item could not be found."


