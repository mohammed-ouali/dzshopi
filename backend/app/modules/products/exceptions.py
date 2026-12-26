from app.core.exceptions import DomainException


class ProductNotFoundException(DomainException):
    status_code = 404
    title = "Product Not Found"
    default_message = "The requested product could not be found."


class ProductVariantNotFoundException(DomainException):
    status_code = 404
    title = "Product Variant Not Found"
    default_message = "The requested product variant could not be found."


class ProductImageNotFoundException(DomainException):
    status_code = 404
    title = "Product Image Not Found"
    default_message = "The requested product image could not be found."


class ProductVariantSKUAlreadyExistsException(DomainException):
    status_code = 409
    title = "Product Variant SKU Conflict"
    default_message = "A product variant with this SKU already exists."


class ProductInactiveException(DomainException):
    status_code = 409
    title = "Product Inactive"
    default_message = "The parent product is inactive."


class InvalidProductImageException(DomainException):
    status_code = 400
    title = "Invalid Product Image"
    default_message = "The uploaded file is not a supported or valid image."


class ProductImageTooLargeException(DomainException):
    status_code = 413
    title = "Product Image Too Large"
    default_message = "The uploaded image exceeds the maximum allowed size."
