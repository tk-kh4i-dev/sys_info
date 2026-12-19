# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.
# This configuration file can be modified to your liking. This file is human-generated.

# ---- START OF CONFIG ---- #

UKNOWN_ERR = "Unknown (Error(s) have occured)"

# --- src/main.py --- #
UI_LENGTH = 20
UI_WIDTH = 75

OS_BIN_DEFAULTS = {
    "Windows": True,
    "Darwin": False,
    "Linux": False
}

BIN_AUTO = True
BIN_MANUAL = False

HIDE_IP = False

# --- src/internal/collectors/_netstats.py --- #
# default API URL, you can drop in any URL to your liking
API_URL = "https://api.ipify.org"

# depend on your system and networking settings/capabilities 
# that determines whether you can put an IPv6 addr. in here or not
DEFAULT_HOST = "8.8.8.8"

DEFAULT_PORT = 80
FACTOR = 1000 # factor is 1000.0 by default

# option to either measure and display network speed in bytes or bits per second
USE_BITS_NET_SPEED = True

# --- src/internal/collectors/_ramspecs.py --- #
USE_MT = True
USE_GIB = True

# --- src/internal/collectors/_debug_logger.py --- #
MAXBYTES = 80 * 1024 * 1024
BACKUPCOUNT = 7

# ---- END OF CONFIG ---- #