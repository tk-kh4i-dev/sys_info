# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.

import cpuinfo
import ctypes
import platform
import psutil
import re
import subprocess

from src.internal.debug._debug_logger import r_logger # debug framework

system = platform.system()

if system == "Windows":
    from ctypes import wintypes

INFO = cpuinfo.get_cpu_info()

def get_mac_cpu_name():
    if system == "Darwin":
        try:
            cmd = ["sysctl", "-n", "machdep.cpu.brand_string"]
            output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL).strip()
            return output
        except (subprocess.SubprocessError, OSError) as e:
            r_logger.error("Failed to get CPU name: %s", e)
            return "Unknown CPU"

if system == "Darwin":
    CPU_NAME = get_mac_cpu_name()
else:
    CPU_NAME = INFO.get("brand_raw", "Unknown CPU")

class _pdh_fmt_counter(ctypes.Structure):
    """PDH Format Counter helper for CpuState."""
    if system == "Windows":
        _fields_ = [
            ("c_status", wintypes.DWORD),
            ("double_value", wintypes.DOUBLE)
        ]

class CpuState():
    """Foundation block for active CPU speed. Windows-only."""
    if system == "Windows":
        _pdh = ctypes.windll.pdh
        
        _open_query_w = _pdh.PdhOpenQueryW
        _open_query_w.argtypes = [
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.POINTER(wintypes.HANDLE)
        ]
        _open_query_w.restype = wintypes.LONG

        _add_counter_w = _pdh.PdhAddEnglishCounterW
        _add_counter_w.argtypes = [
            wintypes.HANDLE,
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.POINTER(wintypes.HANDLE)
        ]
        _add_counter_w.restype = wintypes.LONG

        _collect_data = _pdh.PdhCollectQueryData
        _collect_data.argtypes = [wintypes.HANDLE]
        _collect_data.restype = wintypes.LONG

        _get_fmt_value = _pdh.PdhGetFormattedCounterValue
        _get_fmt_value.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.POINTER(_pdh_fmt_counter)
        ]
        _get_fmt_value.restype = wintypes.LONG

        def __init__(self):
            self.query = wintypes.HANDLE()
            self.counter = wintypes.HANDLE()

            self.ready = False

            freq = psutil.cpu_freq()
            if freq and freq.max > 0:
                self._placeholder = (freq.max / 1000.0)
            else:
                self._placeholder = 0.0

            try:
                if self._open_query_w(None, 0, ctypes.byref(self.query)) != 0:
                    return

                querypath = r"\Processor Information(_Total)\% Processor Performance"

                if (self._add_counter_w(self.query, querypath, 0, ctypes.byref(self.counter)) != 0):
                    return

                self._collect_data(self.query)

                self.ready = True
            except Exception as e:
                r_logger.error("Failed to query CPU active clock data using PDH: %s", e)

        def active_clock(self):
            if not self.ready or self._placeholder <= 0:
                return self._placeholder

            if self._collect_data(self.query) != 0:
                return self._placeholder

            counter_value = _pdh_fmt_counter()

            status = self._get_fmt_value(self.counter, 0x00000200, None, ctypes.byref(counter_value))

            if status == 0 and counter_value.c_status == 0:
                return self._placeholder * (counter_value.double_value / 100.0)

            return self._placeholder

def _cpu_clock():
    """Internal CPU active clock speed - querying function."""

    if system == "Windows":
        try:
            if not hasattr(_cpu_clock, "_state"):
                _cpu_clock._state = CpuState()

            return _cpu_clock._state.active_clock()
        except Exception as e:
            r_logger.error("Failed to query CPU active clock on Windows: %s", e)

        return 0.0

    elif system == "Darwin":
        try:
            freq = psutil.cpu_freq()
            if freq and freq.current > 0:
                return freq.current / 1000.0
        except Exception:
            pass

        try:
            cmd = ["sysctl", "-n", "hw.cpufrequency"]
            output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
            match = re.search(r"(\d+)", output)

            if match:
                return int(match.group(1)) / 1_000_000_000.0
        except Exception as e:
            r_logger.error("Failed to query CPU active clock via sysctl: %s", e)

        return 0.0

    elif system == "Linux":
        try:
            freqs = psutil.cpu_freq(percpu=True)
            if freqs:
                avg_clock_mhz = sum(f.current for f in freqs) / len(freqs)
                return avg_clock_mhz / 1000.0
        except Exception as e:
            r_logger.error("Failed to query CPU active clock for Linux system: %s", e)

        return 0.0

    else:
        r_logger.error("Unsupported OS")
        return 0.0