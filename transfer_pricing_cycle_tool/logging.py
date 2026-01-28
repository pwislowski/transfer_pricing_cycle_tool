import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import structlog


def configure_logging(level: int = logging.INFO) -> None:
    """Configure structlog with sane defaults for console output."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=False,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processor=structlog.processors.JSONRenderer(),
        foreign_pre_chain=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.add_log_level,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    logs_dir = Path.cwd() / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"run-{datetime.now().strftime('%Y%m%d-%H%M%S')}.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler, file_handler]
    root_logger.setLevel(level)

    for noisy_logger in ("inquirer", "pandas", "openpyxl"):
        logging.getLogger(noisy_logger).setLevel(level)


def get_logger(
    name: str | None = None, **context: Dict[str, Any]
) -> structlog.BoundLogger:
    """Get a structlog logger optionally bound with context."""
    logger = structlog.get_logger(name)
    return logger.bind(**context)
