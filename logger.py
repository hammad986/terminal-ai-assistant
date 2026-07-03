"""
logger.py

Application logging configuration.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# Logs folder
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# Logger
logger = logging.getLogger("AI_Assistant")
logger.setLevel(logging.INFO)

# Duplicate handlers avoid karo
if not logger.handlers:
    # Log format
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    # app.log
    app_handler = RotatingFileHandler(
        os.path.join(LOG_DIR, "app.log"),
        maxBytes=1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    app_handler.setFormatter(formatter)

    # Console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(app_handler)
    logger.addHandler(console_handler)