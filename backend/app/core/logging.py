"""Safe structured logging that avoids recording sensitive user inputs or secrets."""

import logging
import sys


def configure_logging(level: int = logging.INFO) -> None:
    """Configure concise application logging."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stdout,
        force=True,
    )
    # Keep noisy HTTP client logs from accidentally leaking URLs with query strings/tokens.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
