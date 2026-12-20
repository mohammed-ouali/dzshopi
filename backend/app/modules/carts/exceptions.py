from app.core.exceptions import DomainException


class CartNotFound(DomainException):
    status_code = 404
    title = "Cart Not Found"
    default_message = "The requested cart could not be found."


class CartAlreadyExists(DomainException):
    status_code = 409
    title = "Cart Conflict"
    default_message = "A cart for this user already exists."


class CartItemNotFound(DomainException):
    status_code = 404
    title = "Cart Item Not Found"
    default_message = "The requested cart item could not be found."


class CartItemAlreadyExists(DomainException):
    status_code = 409
    title = "Cart Item Conflict"
    default_message = "This product variant is already in the cart."


class InsufficientStockError(DomainException):
    status_code = 400
    title = "Insufficient Stock"
    default_message = "Requested quantity exceeds available product variant stock."
