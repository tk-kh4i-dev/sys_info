# Copyright (c) 2025-2026 tk-kh4i-dev.

# This file is strictly internal.

# The commented out lines are left as an option. 
# By default the debug console is disabled, you can un-comment the lines to enable console mode.
# Caution: Console mode is NOT tested.

import logging
from logging.handlers import RotatingFileHandler
import os
import sys

from config.config import MAXBYTES, BACKUPCOUNT

__version__ = "1.3.1" # not affected by src/main.py

LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL
}

def handle_exceptions(exc_type, exc_value, exc_trcebck):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_trcebck)
        return
    
    r_logger = logging.getLogger()

    r_logger.critical(
        "[!] CRITICAL ERROR OCCURED!",
        exc_info=(exc_type, exc_value, exc_trcebck)
    )

def ini_log(level = "INFO"): # type: (str) -> str
    base_lvl = LEVELS.get(str(level).upper(), logging.INFO)

    f_format = logging.Formatter(
        fmt = "[%(asctime)s.%(msecs)03d] [%(levelname)s] [%(name)s:%(lineno)d] [Thrd:%(threadName)s] -> %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S"
    )

    # c_format = logging.Formatter(
    #     fmt="[%(levelname)s] %(message)s"
    # )

    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    
    log_dir = os.path.join(base_dir, "logs")
    try:
        os.makedirs(log_dir)
    except OSError as e:
        import errno
        if e.errno != errno.EEXIST or not os.path.isdir(log_dir):
            raise

    log_file = str(os.path.join(log_dir, "app_debug.log"))

    f_handler = RotatingFileHandler(log_file, maxBytes=MAXBYTES, backupCount=BACKUPCOUNT)
    f_handler.setLevel(base_lvl)
    f_handler.setFormatter(f_format)

    # c_handler = logging.StreamHandler(sys.stdout)
    # c_handler.setLevel(base_lvl)
    # c_handler.setFormatter(c_format)

    r_logger = logging.getLogger()
    r_logger.setLevel(base_lvl)

    while r_logger.handlers:
        r_logger.removeHandler(r_logger.handlers[0])

    r_logger.addHandler(f_handler)
    # r_logger.addHandler(c_handler)

    sys.excepthook = handle_exceptions
    
    r_logger.log(base_lvl, "Current level: %s. Usage: `python run.py`. To enable debug mode, add `--debug`. If it's distributed as a binary, ignore it.", str(level).upper())

r_logger = logging.getLogger() # Root logger for the entire utility.