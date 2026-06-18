import json
import logging
import sys
from typing import Any


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
        stream=sys.stdout,
    )


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    payload = {
        "event": event,
        **fields,
    }

    logger.info(json.dumps(payload, default=str, ensure_ascii=False))
