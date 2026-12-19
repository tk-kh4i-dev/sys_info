# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.

import os
import platform

if platform.system() == "Windows":
    import winreg

if platform.system() == "Darwin":
    import plistlib

# local modules
from config.config import UKNOWN_ERR
from src.internal.debug._debug_logger import r_logger # debug framework

# find and return os information
def os_inf():
    """Finds and displays OS information such as OS name, build number, architecture, etc..."""
    system = platform.system()
    machine = platform.machine()
    release = platform.release()

    if system == "Windows":
        try:
            import sys

            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
        
            product_name, _ = winreg.QueryValueEx(key, "ProductName")

            if sys.getwindowsversion().major < 10:
                display_ver = ""
                nt_str, _ = winreg.QueryValueEx(key, "CurrentVersion") 
            elif sys.getwindowsversion().major >= 10:
                try:
                    display_ver, _ = winreg.QueryValueEx(key, "DisplayVersion")
                except FileNotFoundError:
                    try:
                        display_ver, _ = winreg.QueryValueEx(key, "ReleaseId")
                    except FileNotFoundError:
                        display_ver = ""

                nt_major, _ = winreg.QueryValueEx(key, "CurrentMajorVersionNumber")
                nt_minor, _ = winreg.QueryValueEx(key, "CurrentMinorVersionNumber")
                nt_str = f"{nt_major}.{nt_minor}"
            
            build_str, _ = winreg.QueryValueEx(key, "CurrentBuildNumber")
            build_clean = "".join(filter(str.isdigit, str(build_str))) # only accept the string if the string is all digits, which make up the build number, e.g. '26100'.
            build_num = int(build_clean) if build_clean else 0

            if build_num == 10240 and sys.getwindowsversion().build == 10240:
                display_ver = "1507"
            
            try:
                ubr_val, _ = winreg.QueryValueEx(key, "UBR")
                ubr_str = f".{ubr_val}"
            except FileNotFoundError:
                ubr_str = ""

            # display the service pack rev. on older Windows versions.
            sp_str = ""
            try:
                csd_val, _ = winreg.QueryValueEx(key, "CSDVersion")
                if csd_val:
                    sp_clean = "".join(filter(str.isdigit, str(csd_val))) # also only accept string if string is all digits.
                    if sp_clean:
                        sp_str = f" SP{sp_clean}"
            except FileNotFoundError:
                pass

            winreg.CloseKey(key)

            # Fix Windows 10 -> 11 label
            if build_num >= 22000 and "10" in product_name:
                product_name = product_name.replace("10", "11")

            if display_ver == "":
                return f"{product_name}{sp_str} ({nt_str}.{build_num}{ubr_str} — {machine})"
            else:
                return f"{product_name}{sp_str} ({display_ver} — {nt_str}.{build_num}{ubr_str} — {machine})"
        except Exception as e:
            r_logger.error("Failed to read registry values: %s", e)
            return f"Windows {release} — {machine}"
    
    elif system == "Darwin":
        try:
            from src._utils import versions
            
            plist_path = "/System/Library/CoreServices/SystemVersion.plist"
            version, build, rel_ver = "", "", ""

            if os.path.exists(plist_path):
                with open(plist_path, "rb") as f:
                    info = plistlib.load(f)
                    version = info.get("ProductVersion", "")       # e.g., "15.7.5"
                    build = info.get("ProductBuildVersion", "")    # e.g., "24G624"
                    rel_ver = info.get("ReleaseVersion", "")

            if version:
                cleanver = version.split(".")

                if cleanver[0] == "10" and len(cleanver) > 1:
                    major_ver = f"{cleanver[0]}.{cleanver[1]}"
                else:
                    major_ver = cleanver[0]

                if major_ver in versions:
                    name = versions[major_ver]
                else:
                    if rel_ver and rel_ver != "UNKNOWN":
                        name = rel_ver
                    else:
                        name = "UNKNOWN"

                build_str = f" ({build})" if build else ""

                if name == "UNKNOWN":
                    return f"macOS {version} ({build}) (UNKNOWN) — {machine}"
                elif name.startswith("macOS"):
                    return f"{name} {version}{build_str} — {machine}"
                else:
                    return f"macOS {name} {version}{build_str} — {machine}"
            else:
                # Fallback if above fails
                return f"macOS {platform.mac_ver()[0]} ({release} — {machine})"
        except Exception as e:
            r_logger.error("Failed to get macOS version: %s", e)
            return f"macOS {release} — {machine}"
        
    elif system == "Linux":
        try:
            import shlex

            with open("/etc/os-release") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        distro = shlex.split(line)[0].split("=", 1)[1]
                        return f"{distro} — {machine}"
        except Exception as e:
            r_logger.error("Failed to read /etc/os-release: %s", e)
            return f"Linux {release} — {machine}"
    
    # in case anything else fail
    uname = platform.uname()
    return f"{uname.system} {uname.release}"

def pc_model():
    """Finds and displays System Model (e.g. Dell Latitude 5540, HP ProBook 440 G10, ...)"""
    system = platform.system()
    bad_values = {
        "",
        "to be filled by o.e.m.",
        "system product name",
        "system manufacturer",
        "default string",
        "not specified",
        "none",
        "unknown"
    }

    if system == "Windows":
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS")

            try:
                vendor, _ = winreg.QueryValueEx(key, "SystemManufacturer")
            except FileNotFoundError:
                vendor = ""

            try:
                product, _ = winreg.QueryValueEx(key, "SystemProductName")
            except FileNotFoundError:
                product = ""

            vendor = str(vendor).strip()
            product = str(product).strip()

            if vendor.lower() in bad_values:
                vendor = ""

            if product.lower() in bad_values:
                product = ""

            # Fallback to motherboard model for custom-built desktops
            if not vendor and not product:
                try:
                    vendor, _ = winreg.QueryValueEx(key, "BaseBoardManufacturer")
                except FileNotFoundError:
                    vendor = ""

                try:
                    product, _ = winreg.QueryValueEx(key, "BaseBoardProduct")
                except FileNotFoundError:
                    product = ""

                vendor = str(vendor).strip()
                product = str(product).strip()

                if vendor.lower() in bad_values:
                    vendor = ""
                if product.lower() in bad_values:
                    product = ""

            winreg.CloseKey(key)

            if vendor and product:
                if product.lower().startswith(vendor.lower()):
                    return product
                return f"{vendor} {product}"

            return product or vendor or UKNOWN_ERR
        except Exception as e:
            r_logger.error("Failed to read BIOS's registry values: %s", e)
            return UKNOWN_ERR

    elif system == "Darwin":
        try:
            import subprocess

            from src._utils import mac_models

            cmd = ["sysctl", "-n", "hw.model"]
            output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL).strip()

            if not output:
                return f"Apple Mac - ({output})"
            
            if output in mac_models:
                return mac_models[output]
            else:
                # Fallback for Macs not yet added into mac_models
                try:
                    cmd = ["ioreg", "-a", "-d2", "-c", "IOPlatformExpertDevice"]
                    output = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
                    entries = plistlib.loads(output).get("IORegistryEntryChildren", [])

                    for entry in entries:
                        if "product-name" in entry:
                            entr_value = entry["product-name"]
                            if isinstance(entr_value, bytes):
                                return entr_value.decode("utf-8").rstrip("\x00")
                            else:
                                return entr_value
                except Exception as e:
                    # r_logger.error("Fallback to get Apple Mac model failed: %s", e)
                    pass

            return output
        except Exception as e:
            r_logger.error("Failed to get macOS hardware model: %s", e)
            return UKNOWN_ERR

    elif system == "Linux":
        try:
            vendor, product = "", ""
            dmi_path = "/sys/devices/virtual/dmi/id"

            if os.path.exists(f"{dmi_path}/sys_vendor"):
                with open(f"{dmi_path}/sys_vendor") as f:
                    vendor = f.read().strip()

            if os.path.exists(f"{dmi_path}/product_name"):
                with open(f"{dmi_path}/product_name") as f:
                    product = f.read().strip()

            if vendor.lower() in bad_values:
                vendor = ""

            if product.lower() in bad_values:
                product = ""

            # Fallback to motherboard model for custom-built desktops
            if not vendor and not product:
                if os.path.exists(f"{dmi_path}/board_vendor"):
                    with open(f"{dmi_path}/board_vendor") as f:
                        vendor = f.read().strip()

                if os.path.exists(f"{dmi_path}/board_name"):
                    with open(f"{dmi_path}/board_name") as f:
                        product = f.read().strip()

                if vendor.lower() in bad_values:
                    vendor = ""

                if product.lower() in bad_values:
                    product = ""

            if vendor and product:
                if product.lower().startswith(vendor.lower()):
                    return product
                return f"{vendor} {product}"

            return product or vendor or UKNOWN_ERR
        except Exception as e:
            r_logger.error("Failed to read Linux DMI model info: %s", e)
            return UKNOWN_ERR

    return UKNOWN_ERR

PC_MODEL = pc_model()