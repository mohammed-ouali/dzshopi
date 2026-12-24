from app.core.exceptions import DomainException


class OrderNotFoundException(DomainException):
    status_code = 404
    title = "Order Not Found"
    default_message = "The requested order could not be found."


class StockInsufficientException(DomainException):
    status_code = 409
    title = "Insufficient Stock"
    default_message = "One or more requested product variants do not have enough stock."


class InvalidOrderStatusTransitionException(DomainException):
    status_code = 409
    title = "Invalid Order Status Transition"
    default_message = "The requested order status transition is not allowed."


class EmptyOrderItemsException(DomainException):
    status_code = 422
    title = "Empty Order Items"
    default_message = "An order must contain at least one item."


class OrderCancellationNotAllowedException(DomainException):
    status_code = 403
    title = "Order Cancellation Not Allowed"
    default_message = (
        "Only registered users can cancel orders online. "
        "Please contact the support team or cancel at the delivery desk."
    )


class MissingCustomerInfoException(DomainException):
    status_code = 422
    title = "Missing Customer Information"
    default_message = "First name and last name are required for guest orders."
