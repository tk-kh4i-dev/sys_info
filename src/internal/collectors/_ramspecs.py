# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.

import json
import platform
import re
import subprocess

from config.config import USE_MT, USE_GIB, UKNOWN_ERR
from src.internal.debug._debug_logger import r_logger # debug framework

system = platform.system()

def _fmt_speed(clock_sp, dram_type):
    """Determines format, Clock speed or Effective clock speed."""
    if not clock_sp:
        return UKNOWN_ERR

    clocksp_str = str(clock_sp).strip()
    match = re.search(r"(\d+)", clocksp_str)

    if not match:
        return clocksp_str

    clock_value = int(match.group(1))

    if clock_value <= 0:
        return UKNOWN_ERR

    if not dram_type.upper().startswith("DDR"):
        return f"{clock_value}"

    if "MT/s" in clocksp_str or system == "Windows":
        MTs = clock_value
        MHz = clock_value // 2
    else:
        MTs = clock_value * 2
        MHz = clock_value

    if USE_MT:
        return f"{MTs} MT/s"
    else:
        return f"{MHz} MHz"

def _clean_part_number(raw_part):
    if not raw_part:
        return ""

    part = str(raw_part).strip()
    bad_values = {
        "unknown",
        "not specified",
        "none",
        "to be filled by o.e.m.",
        "default string",
        "0000",
        "n/a",
        "-"
    }

    if part.lower() in bad_values:
        return ""

    return part

def _fmt_capacity(raw_capacity):
    """Formats RAM stick capacity to 'XX.XX GiB' or 'XX.XX GB'."""
    if not raw_capacity:
        return UKNOWN_ERR

    divisor = (1024 ** 3) if USE_GIB else (1000 ** 3)
    unit_label = "GiB" if USE_GIB else "GB"

    if isinstance(raw_capacity, (int, float)):
        if raw_capacity <= 0:
            return UKNOWN_ERR
        return f"{raw_capacity / divisor:.2f} {unit_label}"

    cap_str = str(raw_capacity).strip()
    match = re.search(r"([\d.]+)\s*(B|KB|KiB|MB|MiB|GB|GiB|TB|TiB)?", cap_str, re.IGNORECASE)

    if not match:
        return UKNOWN_ERR

    value = float(match.group(1))
    unit = (match.group(2) or "B").upper()

    if value <= 0:
        return UKNOWN_ERR

    unit_to_bytes = {
        "B": 1,
        "KB": 1000,
        "KIB": 1024,
        "MB": 1000 ** 2,
        "MIB": 1024 ** 2,
        "GB": 1000 ** 3,
        "GIB": 1024 ** 3,
        "TB": 1000 ** 4,
        "TIB": 1024 ** 4,
    }

    total_bytes = value * unit_to_bytes.get(unit, 1)
    return f"{total_bytes / divisor:.2f} {unit_label}"

def _ram_specs():
    """Get physical RAM specifications, by the DIMM slot/module."""
    dram_gens = {
        20: "DDR",
        21: "DDR2",
        22: "DDR2 FB-DIMM",
        24: "DDR3",
        26: "DDR4",
        34: "DDR5"
    }

    installed = []

    try:
        if system == "Windows":
            try:
                ps_cmd = (
                    "Get-CimInstance Win32_PhysicalMemory | "
                    "Select-Object SMBIOSMemoryType, ConfiguredClockSpeed, PartNumber, Capacity | "
                    "ConvertTo-Json"
                )
                cmd = ["powershell", "-NoProfile", "-Command", ps_cmd]
                output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
                jsonoutput = json.loads(output)

                if isinstance(jsonoutput, dict):
                    jsonoutput = [jsonoutput]

                for entry_win in jsonoutput:
                    dram_type = dram_gens.get(entry_win.get("SMBIOSMemoryType"), UKNOWN_ERR)
                    clock_sp = entry_win.get("ConfiguredClockSpeed")
                    part_number_win = _clean_part_number(entry_win.get("PartNumber"))
                    capacity_win = _fmt_capacity(entry_win.get("Capacity"))

                    installed.append({
                        "type": dram_type,
                        "speed": _fmt_speed(clock_sp, dram_type),
                        "part": part_number_win,
                        "capacity": capacity_win
                    })
            except Exception as e:
                r_logger.error("Failed to retrieve RAM data: %s", e)
                return

        elif system == "Darwin":
            cmd = ["system_profiler", "SPMemoryDataType", "-json"]
            output = subprocess.check_output(cmd, shell=False, universal_newlines=True, stderr=subprocess.DEVNULL)
            jsonoutput = json.loads(output)

            for dimmspec in jsonoutput.get("SPMemoryDataType", []):
                if "dimm_type" in dimmspec:
                    installed.append({
                        "type": dimmspec.get("dimm_type", "Unified"),
                        "speed": "Unified",
                        "part": "",
                        "capacity": _fmt_capacity(dimmspec.get("SPMemoryDataType")),
                    })
                    break

                for ramstick in dimmspec.get("_items", []):
                    valueof_type = ramstick.get("dimm_type", UKNOWN_ERR)
                    clocksp = ramstick.get("dimm_speed", "")
                    part_number_mac = _clean_part_number(ramstick.get("dimm_part_number"))
                    
                    installed.append({
                        "type": valueof_type,
                        "speed": _fmt_speed(clocksp, valueof_type),
                        "part": part_number_mac,
                        "capacity": _fmt_capacity(ramstick.get("dimm_size"))
                    })

        elif system == "Linux":
            cmd = ["dmidecode", "-t", "memory"]
            output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
            devices = output.split("Memory Device")[1:]

            for device in devices:
                ram_size = re.search(r"Size:\s*(.+)", device)

                if ram_size and "No Module Installed" not in ram_size.group(1):
                    dram_type = re.search(r"Type:\s*(.+)", device)
                    confd_sp = re.search(r"Configured Memory Speed:\s*(.+)", device)
                    partnum_search = re.search(r"Part Number:\s*(.+)", device)

                    valueof_type = dram_type.group(1).strip() if dram_type else UKNOWN_ERR
                    clock_sp = confd_sp.group(1).strip() if confd_sp else ""
                    part_number_linux = _clean_part_number(partnum_search.group(1)) if partnum_search else ""
                    capacity_linux = _fmt_capacity(ram_size.group(1))

                    installed.append({
                        "type": valueof_type,
                        "speed": _fmt_speed(clock_sp, valueof_type),
                        "part": part_number_linux,
                        "capacity": capacity_linux
                    })
    except Exception as e:
        r_logger.error("Couldn't retrieve physical DRAM specs: %s", e)
        return

    return installed

RAM_MODULES = _ram_specs()