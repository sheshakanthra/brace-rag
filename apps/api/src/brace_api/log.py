"""structlog JSON logging.

Privacy policy (docs/09-SECURITY-PRIVACY.md): log metadata only (route template, status, timings,
reason codes, hashes). Never log question text, facts, query strings or any personal data.
"""

import logging
import sys

import structlog


def configure_logging(level: str = "INFO", *, cache: bool = False) -> None:
    """Configure structlog to emit one JSON object per line on stdout."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level)),
        logger_factory=structlog.WriteLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=cache,
    )
