"""
Structured logging for the AI system.
"""
from __future__ import annotations

import logging
import sys
from typing import Optional

from core.config import get_ai_config


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """Get a configured logger instance."""
    config = get_ai_config()
    logger = logging.getLogger(f"ai_system.{name}")

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(fmt)
        logger.addHandler(handler)

    logger.setLevel(getattr(logging, level or config.log_level, logging.INFO))
    return logger
