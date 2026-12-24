import contextvars
import logging
import sys

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s - request_id=%(request_id)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Context variable to store the current request ID
request_id_var = contextvars.ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


def setup_logging(level: int = logging.INFO) -> None:

    if level < logging.INFO:
        level = logging.INFO  # Ensure minimum log level is INFO
    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(RequestIdFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()  # Clear existing handlers
    root_logger.addHandler(handler)

    # Silence built-in access log (handled by RequestLoggingMiddleware)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    # Keep SQLAlchemy engine quiet unless explicitly enabled
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    # Suppress verbose outbound HTTP client logs
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    # Keep Uvicorn startup, shutdown, and bind error logs
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
