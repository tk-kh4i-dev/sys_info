# Copyright (c) 2025-2026 tk-kh4i-dev.
# Get GPU helper classes, and recently macOS dicts.

import ctypes
import platform
import uuid

system = platform.system()

if system == "Windows":
    from ctypes import wintypes

class GUID(ctypes.Structure):
    """Defines how to get a GPU's GUID."""
    if system == "Windows":
        _fields_ = [
            ("_Data1", wintypes.DWORD),
            ("_Data2", wintypes.WORD),
            ("_Data3", wintypes.WORD),
            ("_Data4", wintypes.BYTE * 8)
        ]

        def __init__(self, guid_str=None):
            super().__init__()

            if guid_str:
                u = uuid.UUID(guid_str)
                
                self._Data1 = u.time_low
                self._Data2 = u.time_mid
                self._Data3 = u.time_hi_version
                self._Data4 = (wintypes.BYTE * 8).from_buffer_copy(u.bytes[8:])

# This class is not exposed.
class _LUID(ctypes.Structure):
    """Defines how to get a GPU's LUID."""
    if system == "Windows":
        _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]

class DXGI_Adapter_Desc1(ctypes.Structure):
    """Get the description of the GPU adapter using DXGI."""
    if system == "Windows":
        _fields_ = [
            ("Description", wintypes.WCHAR * 128), 
            ("VendorId", wintypes.UINT), 
            ("DeviceId", wintypes.UINT),
            ("SubSysId", wintypes.UINT), 
            ("Revision", wintypes.UINT), 
            ("DedicatedVideoMemory", ctypes.c_size_t),
            ("DedicatedSystemMemory", ctypes.c_size_t), 
            ("SharedSystemMemory", ctypes.c_size_t),
            ("AdapterLuid", _LUID), 
            ("Flags", wintypes.UINT)
        ]

class DXGI_QUERY_VMEM_INF(ctypes.Structure):
    """Query memory (VRAM) info."""
    if system == "Windows":
        _fields_ = [
            ("Budget", ctypes.c_uint64),
            ("CurrentUsage", ctypes.c_uint64),
            ("AvailableForReservation", ctypes.c_uint64),
            ("CurrentReservation", ctypes.c_uint64)
        ]

class pdh_fmt_counter(ctypes.Structure):
    """PDH Format Counter helper."""
    if system == "Windows":
        _fields_ = [("c_status", wintypes.DWORD), ("double_value", wintypes.DOUBLE)]
        
class pdh_fmt_item_w(ctypes.Structure):
    if system == "Windows":
        _fields_ = [("instance_name", wintypes.LPWSTR), ("formatted_value", pdh_fmt_counter)]

## ---- APPLE ---- ##

# Mapping table for macOS names based on major versions
versions = {
    "10.9": "Mavericks", # minimum supported version
    "10.10": "Yosemite",
    "10.11": "El Capitan",
    "10.12": "Sierra",
    "10.13": "High Sierra",
    "10.14": "Mojave",
    "10.15": "Catalina",
    "11": "Big Sur",
    "12": "Monterey",
    "13": "Ventura",
    "14": "Sonoma",
    "15": "Sequoia",
    "26": "Tahoe",
    "27": "Golden Gate"
}

# Mapping table for Apple Mac model names based on identifiers. Do not modify. *** Experimental *** Do not assume the list is perfect.
mac_models = {
    # MacBook (Intel) (12-inch)
    "MacBook8,1": "Apple MacBook (Retina, 12-inch, Early 2015)",
    "MacBook9,1": "Apple MacBook (Retina, 12-inch, Early 2016)",
    "MacBook10,1": "Apple MacBook (Retina, 12-inch, 2017)",

    # MacBook Air (Intel) (10.9+ compatible)
    "MacBookAir3,1": "Apple MacBook Air (11-inch, Late 2010)",
    "MacBookAir3,2": "Apple MacBook Air (13-inch, Late 2010)",
    "MacBookAir4,1": "Apple MacBook Air (11-inch, Mid 2011)",
    "MacBookAir4,2": "Apple MacBook Air (13-inch, Mid 2011)",
    "MacBookAir5,1": "Apple MacBook Air (11-inch, Mid 2012)",
    "MacBookAir5,2": "Apple MacBook Air (13-inch, Mid 2012)",
    "MacBookAir6,1": "Apple MacBook Air (11-inch, Mid 2013 / Early 2014)",
    "MacBookAir6,2": "Apple MacBook Air (13-inch, Mid 2013 / Early 2014)",
    "MacBookAir7,1": "Apple MacBook Air (11-inch, Early 2015)",
    "MacBookAir7,2": "Apple MacBook Air (13-inch, Early 2015 / 2017)",
    "MacBookAir8,1": "Apple MacBook Air (13-inch, 2018)",
    "MacBookAir8,2": "Apple MacBook Air (13-inch, 2019)",
    "MacBookAir9,1": "Apple MacBook Air (13-inch, Early 2020)",

    # MacBook Pro (Intel) (10.9+ compatible)
    "MacBookPro5,3": "Apple MacBook Pro (15-inch, Mid 2009)",
    "MacBookPro5,4": "Apple MacBook Pro (15-inch, Mid 2009)",
    "MacBookPro5,5": "Apple MacBook Pro (13-inch, Mid 2009)",
    "MacBookPro6,1": "Apple MacBook Pro (17-inch, Mid 2010)",
    "MacBookPro6,2": "Apple MacBook Pro (15-inch, Mid 2010)",
    "MacBookPro7,1": "Apple MacBook Pro (13-inch, Mid 2010)",
    "MacBookPro8,1": "Apple MacBook Pro (13-inch, Early/Late 2011)",
    "MacBookPro8,2": "Apple MacBook Pro (15-inch, Early/Late 2011)",
    "MacBookPro8,3": "Apple MacBook Pro (17-inch, Early/Late 2011)",
    "MacBookPro9,1": "Apple MacBook Pro (15-inch, Mid 2012)",
    "MacBookPro9,2": "Apple MacBook Pro (13-inch, Mid 2012)",
    "MacBookPro10,1": "Apple MacBook Pro (Retina, 15-inch, Mid 2012 / Early 2013)",
    "MacBookPro10,2": "Apple MacBook Pro (Retina, 13-inch, Late 2012 / Early 2013)",
    "MacBookPro11,1": "Apple MacBook Pro (Retina, 13-inch, Late 2013 / Mid 2014)",
    "MacBookPro11,2": "Apple MacBook Pro (Retina, 15-inch, Late 2013 / Mid 2014)",
    "MacBookPro11,3": "Apple MacBook Pro (Retina, 15-inch, Late 2013 / Mid 2014)",
    "MacBookPro11,4": "Apple MacBook Pro (Retina, 15-inch, Mid 2015)",
    "MacBookPro11,5": "Apple MacBook Pro (Retina, 15-inch, Mid 2015)",
    "MacBookPro12,1": "Apple MacBook Pro (Retina, 13-inch, Early 2015)",
    "MacBookPro13,1": "Apple MacBook Pro (13-inch, 2016, Two Thunderbolt 3 ports)",
    "MacBookPro13,2": "Apple MacBook Pro (13-inch, 2016, Four Thunderbolt 3 ports)",
    "MacBookPro13,3": "Apple MacBook Pro (15-inch, 2016)",
    "MacBookPro14,1": "Apple MacBook Pro (13-inch, 2017, Two Thunderbolt 3 ports)",
    "MacBookPro14,2": "Apple MacBook Pro (13-inch, 2017, Four Thunderbolt 3 ports)",
    "MacBookPro14,3": "Apple MacBook Pro (15-inch, 2017)",
    "MacBookPro15,1": "Apple MacBook Pro (15-inch, 2018 / 2019)",
    "MacBookPro15,2": "Apple MacBook Pro (13-inch, 2018 / 2019, Four Thunderbolt 3 ports)",
    "MacBookPro15,3": "Apple MacBook Pro (15-inch, 2019)",
    "MacBookPro15,4": "Apple MacBook Pro (13-inch, 2019, Two Thunderbolt 3 ports)",
    "MacBookPro16,1": "Apple MacBook Pro (16-inch, 2019)",
    "MacBookPro16,2": "Apple MacBook Pro (13-inch, 2020, Four Thunderbolt 3 ports)",
    "MacBookPro16,3": "Apple MacBook Pro (13-inch, 2020, Two Thunderbolt 3 ports)",
    "MacBookPro16,4": "Apple MacBook Pro (16-inch, 2019)",

    # Mac mini (Intel) (10.9+ compatible)
    "Macmini3,1": "Apple Mac mini (Early/Late 2009)",
    "Macmini4,1": "Apple Mac mini (Mid 2010)",
    "Macmini5,1": "Apple Mac mini (Mid 2011)",
    "Macmini5,2": "Apple Mac mini (Mid 2011)",
    "Macmini5,3": "Apple Mac mini (Mid 2011)",
    "Macmini6,1": "Apple Mac mini (Late 2012)",
    "Macmini6,2": "Apple Mac mini (Late 2012)",
    "Macmini7,1": "Apple Mac mini (Late 2014)",
    "Macmini8,1": "Apple Mac mini (2018)",

    # iMac & iMac Pro (Intel) (10.9+ compatible)
    "iMac10,1": "Apple iMac (21.5-inch / 27-inch, Late 2009)",
    "iMac11,1": "Apple iMac (27-inch, Late 2009)",
    "iMac11,2": "Apple iMac (21.5-inch, Mid 2010)",
    "iMac11,3": "Apple iMac (27-inch, Mid 2010)",
    "iMac12,1": "Apple iMac (21.5-inch, Mid 2011)",
    "iMac12,2": "Apple iMac (27-inch, Mid 2011)",
    "iMac13,1": "Apple iMac (21.5-inch, Late 2012)",
    "iMac13,2": "Apple iMac (27-inch, Late 2012)",
    "iMac14,1": "Apple iMac (21.5-inch, Late 2013)",
    "iMac14,2": "Apple iMac (27-inch, Late 2013)",
    "iMac14,3": "Apple iMac (21.5-inch, Late 2013)",
    "iMac14,4": "Apple iMac (21.5-inch, Mid 2014)",
    "iMac15,1": "Apple iMac (Retina 5K, 27-inch, Late 2014 / Mid 2015)",
    "iMac16,1": "Apple iMac (21.5-inch, Late 2015)",
    "iMac16,2": "Apple iMac (Retina 4K, 21.5-inch, Late 2015)",
    "iMac17,1": "Apple iMac (Retina 5K, 27-inch, Late 2015)",
    "iMac18,1": "Apple iMac (21.5-inch, 2017)",
    "iMac18,2": "Apple iMac (Retina 4K, 21.5-inch, 2017)",
    "iMac18,3": "Apple iMac (Retina 5K, 27-inch, 2017)",
    "iMac19,1": "Apple iMac (Retina 5K, 27-inch, 2019)",
    "iMac19,2": "Apple iMac (Retina 4K, 21.5-inch, 2019)",
    "iMac20,1": "Apple iMac (Retina 5K, 27-inch, 2020)",
    "iMac20,2": "Apple iMac (Retina 5K, 27-inch, 2020)",
    "iMacPro1,1": "Apple iMac Pro (2017)",

    # Mac Pro (Intel) (10.9+ compatible)
    "MacPro4,1": "Apple Mac Pro (Early 2009)",
    "MacPro5,1": "Apple Mac Pro (Mid 2010 / Mid 2012)",
    "MacPro6,1": "Apple Mac Pro (Late 2013)",
    "MacPro7,1": "Apple Mac Pro (2019)",

    # M1 generation
    "MacBookAir10,1": "Apple MacBook Air (13-inch, 2020)",
    "MacBookPro17,1": "Apple MacBook Pro (13-inch, 2020)",
    "MacBookPro18,1": "Apple MacBook Pro (16-inch, 2021)",
    "MacBookPro18,2": "Apple MacBook Pro (16-inch, 2021)",
    "MacBookPro18,3": "Apple MacBook Pro (14-inch, 2021)",
    "MacBookPro18,4": "Apple MacBook Pro (14-inch, 2021)",
    "Macmini9,1": "Apple Mac mini (2020)",
    "iMac21,1": "Apple iMac (24-inch, 2021, Four ports)",
    "iMac21,2": "Apple iMac (24-inch, 2021, Two ports)",
    "Mac13,1": "Apple Mac Studio (2022)",
    "Mac13,2": "Apple Mac Studio (2022)",

    # M2 generation
    "Mac14,2": "Apple MacBook Air (13-inch, 2022)",
    "Mac14,3": "Apple Mac mini (2023)",
    "Mac14,5": "Apple MacBook Pro (14-inch, 2023)",
    "Mac14,6": "Apple MacBook Pro (16-inch, 2023)",
    "Mac14,7": "Apple MacBook Pro (13-inch, 2022)",
    "Mac14,8": "Apple Mac Pro (2023)",
    "Mac14,9": "Apple MacBook Pro (14-inch, 2023)",
    "Mac14,10": "Apple MacBook Pro (16-inch, 2023)",
    "Mac14,12": "Apple Mac mini (2023)",
    "Mac14,13": "Apple Mac Studio (2023)",
    "Mac14,14": "Apple Mac Studio (2023)",
    "Mac14,15": "Apple MacBook Air (15-inch, 2023)",

    # M3 generation
    "Mac15,3": "Apple MacBook Pro (14-inch, Nov 2023)",
    "Mac15,4": "Apple iMac (24-inch, 2023, Two ports)",
    "Mac15,5": "Apple iMac (24-inch, 2023, Four ports)",
    "Mac15,6": "Apple MacBook Pro (14-inch, Nov 2023)",
    "Mac15,7": "Apple MacBook Pro (16-inch, Nov 2023)",
    "Mac15,8": "Apple MacBook Pro (14-inch, Nov 2023)",
    "Mac15,9": "Apple MacBook Pro (16-inch, Nov 2023)",
    "Mac15,10": "Apple MacBook Pro (14-inch, Nov 2023)",
    "Mac15,11": "Apple MacBook Pro (16-inch, Nov 2023)",
    "Mac15,12": "Apple MacBook Air (13-inch, 2024)",
    "Mac15,13": "Apple MacBook Air (15-inch, 2024)",
    "Mac15,14": "Apple Mac Studio (2025)",

    # M4 generation
    "Mac16,1": "Apple MacBook Pro (14-inch, 2024)",
    "Mac16,2": "Apple iMac (24-inch, 2024, Two ports)",
    "Mac16,3": "Apple iMac (24-inch, 2024, Four ports)",
    "Mac16,5": "Apple MacBook Pro (16-inch, 2024)",
    "Mac16,6": "Apple MacBook Pro (14-inch, 2024)",
    "Mac16,7": "Apple MacBook Pro (16-inch, 2024)",
    "Mac16,8": "Apple MacBook Pro (14-inch, 2024)",
    "Mac16,9": "Apple Mac Studio (2025)",
    "Mac16,10": "Apple Mac mini (2024)",
    "Mac16,11": "Apple Mac mini (2024)",
    "Mac16,12": "Apple MacBook Air (13-inch, 2025)",
    "Mac16,13": "Apple MacBook Air (15-inch, 2025)",

    # M5 generation
    "Mac17,2": "Apple MacBook Pro (14-inch, 2025)",
    "Mac17,3": "Apple MacBook Air (13-inch, 2026)",
    "Mac17,4": "Apple MacBook Air (15-inch, 2026)",
    "Mac17,6": "Apple MacBook Pro (16-inch, 2026)",
    "Mac17,7": "Apple MacBook Pro (14-inch, Mar 2026)",
    "Mac17,8": "Apple MacBook Pro (16-inch, 2026)",
    "Mac17,9": "Apple MacBook Pro (14-inch, Mar 2026)",
    "Mac17,10": "Apple MacBook Pro (16-inch PROLED XDR, 2026)",
    "Mac17,11": "Apple MacBook Pro (14-inch PROLED XDR, 2026)",
    "Mac17,12": "Apple MacBook Pro (16-inch PROLED XDR, 2026)",
    "Mac17,13": "Apple MacBook Pro (14-inch PROLED XDR, 2026)",
    "Mac17,14": "Apple Mac Studio (2026)",
    "Mac17,15": "Apple Mac Studio (2026)",
    "Mac17,16": "Apple Mac mini (2026)",

    # MacBook Neo
    "Mac17,5": "Apple MacBook Neo (13-inch, 2026)",

    # M6 generation
    "Mac18,1": "Apple MacBook Pro (14-inch, Nov 2026)",
    "Mac18,2": "Apple iMac (24-inch, 2026, Two ports)",
    "Mac18,3": "Apple iMac (24-inch, 2026, Four ports)",
    "Mac18,4": "Apple iMac (24-inch, 2026, Four ports)",
    "Mac18,5": "Apple Mac mini (2026)"
}