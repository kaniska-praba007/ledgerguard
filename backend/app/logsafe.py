"""Keeping secrets, GSTINs and file contents out of the logs (tests/test_pr11_logs.py).

- An unexpected error is logged as its type and where it was raised, never its message: a message
  can quote the bill, the model's answer or a URL.
- The HTTP library logs each URL it calls, and one GSTIN provider takes the GSTIN in the path.
- The server's access log prints request paths, and supplier links and bill image
  links carry their token there.
"""

import logging
import re
import sys
import traceback

GSTIN = re.compile(r"(?<![0-9A-Z])\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}(?![0-9A-Z])", re.I)
LINK_TOKEN = re.compile(r"(/(?:supplier-responses|bill-images)/)[^/?\s\"]+")


def redact(text: str) -> str:
    return LINK_TOKEN.sub(r"\1<redacted>", GSTIN.sub("<gstin>", text))


class _Redact(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.name == "uvicorn.access" and isinstance(record.args, tuple):
            # keep the arguments: uvicorn's formatter unpacks them
            record.args = tuple(redact(a) if isinstance(a, str) else a for a in record.args)
            return True
        message = record.getMessage()
        if (clean := redact(message)) != message:
            record.msg, record.args = clean, ()
        return True


_FILTER = _Redact()


def install() -> None:
    for name in ("httpx", "uvicorn.access"):
        logging.getLogger(name).addFilter(_FILTER)  # adding it twice does nothing


def failure(log: logging.Logger, message: str, *args: object) -> None:
    """In place of `log.exception`, inside an `except` block."""
    exc = sys.exception()
    frames = "".join(traceback.format_tb(exc.__traceback__))
    log.error(f"{message}: %s\n%s", *args, type(exc).__name__, frames)
