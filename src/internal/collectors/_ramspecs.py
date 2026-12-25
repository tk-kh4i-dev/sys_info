# Copyright (c) 2025-2026 tk-kh4i-dev.

import json
import platform
import re
import struct
import subprocess

import ctypes
from ctypes import wintypes

from config.config import USE_MT, USE_GIB, UKNOWN_ERR
from src.internal.debug._debug_logger import r_logger # debug framework

_SMBIOS_PROVIDER = 0x52534D42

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

dram_gens = {
    20: "DDR",
    21: "DDR2",
    22: "DDR2 FB-DIMM",
    24: "DDR3",
    26: "DDR4",
    34: "DDR5"
}

def _smb_ram_win(dram_gens):
    kernel32 = ctypes.windll.kernel32

    kernel32.GetSystemFirmwareTable.argtypes = [
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD
    ]
    kernel32.GetSystemFirmwareTable.restype = wintypes.UINT

    req_sz = kernel32.GetSystemFirmwareTable(_SMBIOS_PROVIDER, 0, None, 0)
    if req_sz <= 0:
        return []

    tb_buf = ctypes.create_string_buffer(req_sz)
    b_wt = kernel32.GetSystemFirmwareTable(_SMBIOS_PROVIDER, 0, tb_buf, req_sz) # bytes written
    if b_wt <= 0:
        return []

    rbytes = tb_buf.raw[:b_wt]
    tb_l = struct.unpack_from("<I", rbytes, 4)[0] # length of table
    tb_e = min(8 + tb_l, len(rbytes)) # end of table

    installed_mods = []
    offset = 8

    while offset + 4 <= tb_e:
        struct_t = rbytes[offset]
        struct_l = rbytes[offset + 1]

        if struct_l < 4 or offset + struct_l > tb_e:
            break

        strs_start = offset + struct_l
        strs_end = strs_start

        while strs_end + 1 < tb_e:
            if rbytes[strs_end] == 0 and rbytes[strs_end + 1] == 0:
                break
            strs_end += 1

        if struct_t == 17 and struct_l >= 0x15:
            sz_fd = struct.unpack_from("<H", rbytes, offset + 0x0C)[0]
            if sz_fd not in (0, 0xFFFF):
                if sz_fd == 0x7FFF and struct_l >= 0x20:
                    ext_mb = struct.unpack_from("<I", rbytes, offset + 0x1C)[0] & 0x7FFFFFFF
                    cbytes = ext_mb * (1024 ** 2)
                else:
                    r_value = sz_fd & 0x7FFF
                    if sz_fd & 0x8000:
                        cbytes = r_value * 1024
                    else: cbytes = r_value * (1024 ** 2)

                memory_t = rbytes[offset + 0x12]
                dram_type = dram_gens.get(memory_t, UKNOWN_ERR)

                conf_speed = 0
                if struct_l >= 0x22:
                    conf_speed = struct.unpack_from("<H", rbytes, offset + 0x20)[0]

                if conf_speed == 0xFFFF and struct_l >= 0x58:
                    conf_speed = struct.unpack_from("<I", rbytes, offset + 0x54)[0]

                if conf_speed == 0 and struct_l >= 0x17:
                    conf_speed = struct.unpack_from("<H", rbytes, offset + 0x15)[0]

                if struct_l >= 0x1B:
                    pn_idx = rbytes[offset + 0x1A]
                else: pn_idx = 0

                r_strs = rbytes[strs_start:strs_end].split(b"\x00")
                part1 = ""

                if 1 <= pn_idx <= len(r_strs):
                    part1 = r_strs[pn_idx - 1].decode("ascii", errors="ignore")

                installed_mods.append({
                    "type": dram_type,
                    "speed": _fmt_speed(conf_speed, dram_type),
                    "part": _clean_part_number(part1),
                    "capacity": _fmt_capacity(cbytes),
                })

        offset = strs_end + 2

        if struct_t == 127:
            break

    return installed_mods


def _ram_specs():
    """Get physical RAM specifications, by the DIMM slot/module."""

    installed = []

    try:
        if system == "Windows":
            try:
                smbios_mods = _smb_ram_win(dram_gens)
                if smbios_mods:
                    return smbios_mods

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