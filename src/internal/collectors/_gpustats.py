# Copyright (c) 2025-2026 tk-kh4i-dev.

import ctypes
import os
import platform
import subprocess
import threading
import time
from typing import Any, Sequence, Union

system = platform.system()

if system == "Windows":
    from ctypes import wintypes

# local modules
from config.config import UKNOWN_ERR
from src._utils import GUID, DXGI_Adapter_Desc1, DXGI_QUERY_VMEM_INF, pdh_fmt_item_w
from src.internal.debug._debug_logger import r_logger # debug framework

DXGI_AFS = 0x2
_PDH_FMT_DOUBLE = 0x00000200
_PDH_MORE_DATA =  0x800007D2

# virtual table - DO NOT MODIFY
def call_vtable(obj: Union[ctypes.c_void_p, int], index: int, argtypes: Sequence[Any], *args: Any):
    v_table = ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0]
    func_ptr = ctypes.cast(v_table, ctypes.POINTER(ctypes.c_void_p))[index]
    proto = ctypes.WINFUNCTYPE(argtypes[0], ctypes.c_void_p, *argtypes[1:])
    return proto(func_ptr)(obj, *args)

def _dxgi_adapter():
    dxgi_adapters = []

    if system != "Windows":
        return dxgi_adapters

    try:
        _dxgi = ctypes.windll.dxgi
        IID_IDXGIFactory1 = GUID("{770aae78-f26f-4dba-a829-253c83d1b387}")
        factory = ctypes.c_void_p()

        if _dxgi.CreateDXGIFactory1(ctypes.byref(IID_IDXGIFactory1), ctypes.byref(factory)) != 0:
            return dxgi_adapters

        try:
            adapter_idx = 0

            while True:
                adapter1 = ctypes.c_void_p()
                hr = call_vtable(factory, 12, [wintypes.HRESULT, wintypes.UINT, ctypes.c_void_p], adapter_idx, ctypes.byref(adapter1))
                if hr != 0:
                    break

                try:
                    desc1 = DXGI_Adapter_Desc1()
                    hr_desc = call_vtable(adapter1, 10, [wintypes.HRESULT, ctypes.c_void_p], ctypes.byref(desc1))
                    is_softw = (desc1.VendorId == 0x1414) or bool(desc1.Flags & DXGI_AFS)

                    if hr_desc == 0 and not is_softw:
                        gpu_name = str(desc1.Description).rstrip("\x00").strip()

                        if gpu_name:
                            Hhigh = desc1.AdapterLuid.HighPart & 0xFFFFFFFF
                            Lhigh = desc1.AdapterLuid.LowPart & 0xFFFFFFFF

                            dedi_gb = float(desc1.DedicatedVideoMemory) / (1024 ** 3)
                            shar_gb = float(desc1.SharedSystemMemory) / (1024 ** 3)
                            total_gb = dedi_gb if dedi_gb >= 1.5 else (dedi_gb + shar_gb)

                            dxgi_adapters.append({
                                "name": gpu_name,
                                "total": total_gb,
                                "phys_id": adapter_idx,
                                "luid_key": f"luid_0x{Hhigh:08x}_0x{Lhigh:08x}",
                            })
                finally:
                    call_vtable(adapter1, 2, [wintypes.ULONG])

                adapter_idx += 1
        finally:
            call_vtable(factory, 2, [wintypes.ULONG])
    except Exception as e:
        r_logger.error("Failed to enumerate DXGI adapter(s): %s", e)

    return dxgi_adapters

_DXGI_ADAPTERS = _dxgi_adapter() if system == "Windows" else []

# define how to get gpu info
def gpu_info():
    """Defines how to get the GPU name."""
    try:
        if system == 'Windows':
            if _DXGI_ADAPTERS:
                return [adapter["name"] for adapter in _DXGI_ADAPTERS]
            else:
                cmd = ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name"]
                output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
                gpu_names_win = []

                for line in output.splitlines():
                    gpu_win_out = line.strip()
                    if gpu_win_out:
                        gpu_names_win.append(gpu_win_out)

                return gpu_names_win if gpu_names_win else [UKNOWN_ERR]
        
        elif system == 'Darwin':
            cmd = ["system_profiler", "SPDisplaysDataType"]
            output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
            gpu_names_macos = []

            for line in output.splitlines():
                if "Chipset Model:" in line:
                    gpu_macos_out = line.split("Chipset Model:")[1].strip()
                    if gpu_macos_out:
                        gpu_names_macos.append(gpu_macos_out)

            return gpu_names_macos if gpu_names_macos else [UKNOWN_ERR]
        
        elif system == 'Linux':
            import re

            cmd = ["lspci"]
            output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
            gpu_names_linux = []

            for line in output.splitlines():
                if ("Display" in line or "VGA" in line or "3D" in line) and "controller:" in line:
                    init_gpu = line.split("controller:")[1].strip()
                    pass1_gpu = re.sub(r'\s*\(rev [0-9-fA-f]+\)$', '', init_gpu)

                    o_brackets = re.findall(r'\[([^\]]+)\]', pass1_gpu)

                    if o_brackets and o_brackets[-1] != "AMD/ATI":
                        vendor = pass1_gpu.split()[0]
                        if vendor == "Advanced":
                            vendor = "AMD"
                        pass2_gpu = f"{vendor} {o_brackets[-1]}"
                    else:
                        vendors = [
                            ("Advanced Micro Devices, Inc. [AMD/ATI] ", "AMD "),
                            ("NVIDIA Corporation ", "NVIDIA "),
                            ("Intel Corporation ", "Intel "),
                            ("Microsoft Corporation ", "Microsoft "), # generic MS adapter
                        ]
                        pass2_gpu = pass1_gpu

                        for oldn, newn in vendors:
                            pass2_gpu = pass2_gpu.replace(oldn, newn)

                    gpu_names_linux.append(pass2_gpu)           
            return gpu_names_linux if gpu_names_linux else [UKNOWN_ERR]
    except Exception as e:
        r_logger.error("Failed to display GPU's info: %s", e)

    return [UKNOWN_ERR]

GPU_LIST = gpu_info() # global variable for easier implementation downstream

def _dxgi_vram_usage():
    """Get VRAM usage using DXGI, Windows-only."""
    if system == "Windows":
        _gpu_vram_list = []

        try:
            _dxgi = ctypes.windll.dxgi

            IID_IDXGIFactory1 = GUID("{770aae78-f26f-4dba-a829-253c83d1b387}")
            IID_IDXGIAdapter3 = GUID("{645967a4-1392-4310-a798-8053ce3e93fd}")

            factory = ctypes.c_void_p()

            if _dxgi.CreateDXGIFactory1(ctypes.byref(IID_IDXGIFactory1), ctypes.byref(factory)) != 0:
                return _gpu_vram_list

            adapter_idx = 0

            while True:
                adapter1 = ctypes.c_void_p()
                hr = call_vtable(factory, 12, [wintypes.HRESULT, wintypes.UINT, ctypes.c_void_p], adapter_idx, ctypes.byref(adapter1))
                if hr != 0:
                    break

                adapter3 = ctypes.c_void_p()
                hr_qi = call_vtable(adapter1, 0, [wintypes.HRESULT, ctypes.c_void_p, ctypes.c_void_p], ctypes.byref(IID_IDXGIAdapter3), ctypes.byref(adapter3))

                used_mem = 0
                used_gb = 0.0
                total_gb = 0.0
                gpu_name = ""

                if hr_qi == 0:
                    desc1 = DXGI_Adapter_Desc1()
                    hr_desc1 = call_vtable(adapter1, 10, [wintypes.HRESULT, ctypes.c_void_p], ctypes.byref(desc1))

                    memo_info_dedicated = DXGI_QUERY_VMEM_INF()
                    memo_info_shared = DXGI_QUERY_VMEM_INF()

                    hr_memo0 = call_vtable(adapter3, 14, [wintypes.HRESULT, wintypes.UINT, wintypes.UINT, ctypes.c_void_p], 0, 0, ctypes.byref(memo_info_dedicated))
                    hr_memo1 = call_vtable(adapter3, 14, [wintypes.HRESULT, wintypes.UINT, wintypes.UINT, ctypes.c_void_p], 0, 1, ctypes.byref(memo_info_shared))
                    
                    # dedicated video memory info
                    if hr_memo0 == 0:
                        used_mem += memo_info_dedicated.CurrentUsage

                    # shared system video memory info (from system RAM)
                    if hr_memo1 == 0:
                        used_mem += memo_info_shared.CurrentUsage

                    used_gb = float(used_mem) / (1024**3)

                    if hr_desc1 == 0 and desc1.VendorId != 0x1414:
                        gpu_name = str(desc1.Description).rstrip('\x00').strip()

                        dedi_gb = float(desc1.DedicatedVideoMemory) / (1024**3)
                        shar_gb = float(desc1.SharedSystemMemory) / (1024**3)

                        # display dedicated vram info for a dGPU, 
                        # dedicated + shared for an iGPU instead because those usually have <1.5 GB of "dedicated" vram (defined in System's BIOS/UEFI)
                        total_gb = dedi_gb if dedi_gb >= 1.5 else (dedi_gb + shar_gb)
                    
                    call_vtable(adapter3, 2, [wintypes.ULONG])    
                call_vtable(adapter1, 2, [wintypes.ULONG])

                if gpu_name:
                    _gpu_vram_list.append({"name": gpu_name, "used": used_gb, "total": total_gb, "phys_id": adapter_idx})

                adapter_idx += 1
            call_vtable(factory, 2, [wintypes.ULONG])
        except Exception as e:
            r_logger.error("Failed to query VRAM usage info via dxgi: %s", e)

        return _gpu_vram_list

# get gpu stats such as loads and vram info
def get_gpu_stats():
    """Finds and returns GPU loads, vram usage."""
    infostat = []

    if system == "Windows":
        try:
            import win32com.client

            wmi_obj = win32com.client.GetObject("winmgmts:\\\\.\\root\\cimv2")
            adapters = wmi_obj.ExecQuery("SELECT Name, AdapterRAM FROM Win32_VideoController")
            vram_totals = []

            for adapter in adapters:
                raw_ram = getattr(adapter, "AdapterRAM", 0) or 0

                try:
                    ram_b = int(raw_ram)
                    if ram_b < 0:
                        ram_b += 2**32
                except (ValueError, TypeError):
                    ram_b = 0

                vram_totals.append(ram_b / (1024 ** 3))

            perf_engine = []
            try:
                perf_engine = list(wmi_obj.ExecQuery("SELECT Name, UtilizationPercentage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine"))
            except Exception:
                pass

            vram_count = []
            try:
                vram_count = list(wmi_obj.ExecQuery("SELECT Name, DedicatedUsage, SharedUsage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory"))
            except Exception:
                pass

            vram_stats = _dxgi_vram_usage()

            for i in range(len(GPU_LIST)):
                gpu_name = GPU_LIST[i]

                match_dxgi = next(
                    (
                        d for d in vram_stats 
                        if d.get("name") 
                        and(
                            d["name"].lower() in gpu_name.lower() 
                            or gpu_name.lower() in d["name"].lower()
                        )
                    ),
                    None
                )
                
                phys_num = match_dxgi["phys_id"] if (match_dxgi and "phys_id" in match_dxgi) else i
                phys_key = f"phys_{phys_num}"
                
                active_loads = [
                    int(getattr(e, "UtilizationPercentage", 0) or 0) for e in perf_engine
                    if phys_key in str(getattr(e, "Name", ""))
                ]

                max_load = max(active_loads) if active_loads else 0
                
                if match_dxgi and match_dxgi.get("used", 0.0) > 0.0:
                    used_vram = match_dxgi.get("used", 0.0)
                    total_vram = match_dxgi.get("total", 0.0)
                else:
                    vram_b = 0
                    seen_pids = set()
                    tkey = f"phys_{phys_num}"

                    for m in vram_count:
                        m_name = str(getattr(m, "Name", ""))

                        if tkey in m_name:
                            parts = m_name.split('_')

                            if len(parts) > 1 and parts[0] == "pid":
                                pid = parts[1]

                                if pid not in seen_pids:
                                    vram_b += int(getattr(m, "DedicatedUsage", 0)) + int(getattr(m, "SharedUsage", 0))
                                    seen_pids.add(pid)
                                    
                    used_vram = vram_b / (1024**3)

                if match_dxgi:
                    total_vram = match_dxgi.get("total", 0.0)
                else:
                    total_vram = vram_totals[i] if i < len(vram_totals) else 0.0

                infostat.append((max_load, used_vram, total_vram))
        except Exception as e:
            r_logger.error("Failed to retrieve GPU statistic info for Windows system: %s", e)

    elif system == "Darwin":
        try:
            import re

            # macOS unified system memory stats
            total_vram_macos = 0.0

            cmd = ["sysctl", "-n", "hw.memsize"]
            output = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)

            try:
               total_vram_macos = int(output.strip()) / (1024**3)
            except (ValueError, TypeError) as e:
                r_logger.error("Error getting VRAM stats on macOS: %s", e)

            gpu_loads_macos = 0.0
            try:
                cmd = ["ioreg", "-r", "-d", "1", "-c", "IOAccelerator"]
                output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL)
                
                gpu_loads_macos = [float(m.group(1)) for m in re.finditer(r'"Device Utilization %"\s*=\s*(\d+(?:\.\d+)?)', output)]
            except Exception:
                pass

            used_vram_macos = 0.0
            try:
                _vm_stat = subprocess.check_output(["vm_stat"], universal_newlines=True, stderr=subprocess.DEVNULL)
                page_size = 4096
                firstl = _vm_stat.splitlines()[0] if _vm_stat else ""
                match = re.search(r"page size of (\d+) bytes", firstl)

                if match:
                    page_size = int(match.group(1))

                _page = {}

                for line in _vm_stat.splitlines():
                    if ":" in line:
                        k, v = line.split(":")
                        val_str = v.strip().rstrip(".")

                        if val_str.isdigit():
                            _page[k.strip()] = int(val_str)

                used_mem_macos = (_page.get("Pages active", 0) + _page.get("Pages wired down", 0)) * page_size
                used_vram_macos = used_mem_macos / (1024**3)
            except Exception:
                pass

            for i in range(len(GPU_LIST)):
                gpu_load_macos = gpu_loads_macos[i] if i < len(gpu_loads_macos) else 0.0

                infostat.append((gpu_load_macos, used_vram_macos, total_vram_macos))
        except Exception as e:
            r_logger.error("Failed to retrieve GPU statistic info for macOS: %s", e)

    elif system == "Linux":
        try:
            # for NVIDIA GPUs
            import shutil

            _nvidia = False

            if shutil.which("nvidia-smi"):
                try:
                    cmd = [
                        "nvidia-smi",
                        "--query-gpu=utilization.gpu,memory.used,memory.total",
                        "--format=csv,noheader,nounits"
                    ]
                    output = subprocess.check_output(cmd, universal_newlines=True, stderr=subprocess.DEVNULL).strip()

                    for line in output.splitlines():
                        parts = [p.strip() for p in line.split(",")]
                        if len(parts) >= 3:
                            gpu_load_nvidia_linux = float(parts[0])
                            used_vram_nvidia_linux = float(parts[1]) / 1024.0
                            total_vram_nvidia_linux = float(parts[2]) / 1024.0

                            infostat.append((gpu_load_nvidia_linux, used_vram_nvidia_linux, total_vram_nvidia_linux))
                        
                    _nvidia = True
                except Exception:
                    pass

            # for Intel/AMD GPUs
            if not _nvidia:
                drm_dir = "/sys/class/drm"

                if os.path.exists(drm_dir):
                    for card in sorted(os.listdir(drm_dir)):
                        if card.startswith("card") and "-" not in card:
                            device_dir = os.path.join(drm_dir, card, "device")

                            gpu_load_linux_file = os.path.join(device_dir, "gpu_busy_percent")
                            gpu_load_intelamd_linux = 0.0

                            if os.path.exists(gpu_load_linux_file):
                                try:
                                    with open(gpu_load_linux_file, "r") as f:
                                        gpu_load_intelamd_linux = float(f.read().strip())
                                except (OSError, ValueError) as e:
                                    r_logger.error("Failed to open GPU Load file for %s: %s", device_dir, e)

                            total_vram_linux_file = os.path.join(device_dir, "mem_info_vram_total")
                            used_vram_linux_file = os.path.join(device_dir, "mem_info_vram_used")

                            used_vram_intelamd_linux = 0.0
                            total_vram_intelamd_linux = 0.0

                            if os.path.exists(total_vram_linux_file) and os.path.exists(used_vram_linux_file):
                                try:
                                    with open(total_vram_linux_file, "r") as f:
                                        total_vram_intelamd_linux = float(f.read().strip()) / (1024**3)
                                        
                                    with open(used_vram_linux_file, "r") as f:
                                        used_vram_intelamd_linux = float(f.read().strip()) / (1024**3)
                                except (OSError, ValueError) as e:
                                    r_logger.error("Failed to open VRAM Usage file for %s: %s", device_dir, e)

                            infostat.append((gpu_load_intelamd_linux, used_vram_intelamd_linux, total_vram_intelamd_linux))
        except Exception as e:
            r_logger.error("Failed to retrieve GPU statistic info for Linux system: %s", e)

    # when everything else failed, fallback to zeros for display so things don't break
    while len(infostat) < len(GPU_LIST):
        infostat.append((0, 0.0, 0.0))

    return infostat # fallback return

class _gpu_pdh_reader:
    """LUID-matched GPU utilization and VRAM poller via PDH (Windows 10 1709+)."""
    if system == "Windows":
        def __init__(self, adapters):
            self.adapters = adapters
            self.query = wintypes.HANDLE()
            self.eng_counter = wintypes.HANDLE()
            self.dedi_counter = wintypes.HANDLE()
            self.shar_counter = wintypes.HANDLE()
            self.pdh = ctypes.windll.pdh

            self.ready = False

            self.pdh.PdhOpenQueryW.argtypes = [
                wintypes.LPCWSTR,
                ctypes.c_void_p,
                ctypes.POINTER(wintypes.HANDLE)
            ]
            self.pdh.PdhOpenQueryW.restype = wintypes.LONG

            self.pdh.PdhAddEnglishCounterW.argtypes = [
                wintypes.HANDLE, 
                wintypes.LPCWSTR, 
                ctypes.c_void_p, 
                ctypes.POINTER(wintypes.HANDLE)
            ]
            self.pdh.PdhAddEnglishCounterW.restype = wintypes.LONG

            self.pdh.PdhCollectQueryData.argtypes = [wintypes.HANDLE]
            self.pdh.PdhCollectQueryData.restype = wintypes.LONG

            self.pdh.PdhGetFormattedCounterArrayW.argtypes = [
                wintypes.HANDLE, wintypes.DWORD,
                ctypes.POINTER(wintypes.DWORD), 
                ctypes.POINTER(wintypes.DWORD),
                ctypes.c_void_p,
            ]
            self.pdh.PdhGetFormattedCounterArrayW.restype = wintypes.LONG

            self.pdh.PdhCloseQuery.argtypes = [wintypes.HANDLE]
            self.pdh.PdhCloseQuery.restype = wintypes.LONG

            try:
                if self.pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.query)) != 0:
                    return

                eng_status = self.pdh.PdhAddEnglishCounterW(self.query, r"\GPU Engine(*)\Utilization Percentage", 0, ctypes.byref(self.eng_counter))
                if eng_status != 0:
                    self.close()
                    return

                self.has_dedi_counter = self.pdh.PdhAddEnglishCounterW(self.query, r"\GPU Adapter Memory(*)\Dedicated Usage", 0, ctypes.byref(self.dedi_counter)) == 0
                self.has_shar_counter = self.pdh.PdhAddEnglishCounterW(self.query, r"\GPU Adapter Memory(*)\Shared Usage", 0, ctypes.byref(self.shar_counter)) == 0

                self.pdh.PdhCollectQueryData(self.query)

                self.ready = True
            except Exception as e:
                r_logger.error("Failed to start GPU's PDH counter(s): %s", e)
                self.close()

        def close(self):
            if self.query:
                try:
                    self.pdh.PdhCloseQuery(self.query)
                except Exception as e:
                    r_logger.warning("Failed to close GPU's PDH query: %s", e)

                self.query = wintypes.HANDLE()
                
            self.ready = False

        def read_counter_array(self, counter_h):
            buf_size = wintypes.DWORD(0)
            itemcount = wintypes.DWORD(0)
            status = self.pdh.PdhGetFormattedCounterArrayW(counter_h, _PDH_FMT_DOUBLE, ctypes.byref(buf_size), ctypes.byref(itemcount), None)

            if (status & 0xFFFFFFFF) != _PDH_MORE_DATA or buf_size.value == 0:
                return []

            counter_buf = ctypes.create_string_buffer(buf_size.value)
            status = self.pdh.PdhGetFormattedCounterArrayW(counter_h, _PDH_FMT_DOUBLE, ctypes.byref(buf_size), ctypes.byref(itemcount), counter_buf)
            if status != 0:
                return []

            fmt_counter_items = ctypes.cast(counter_buf, ctypes.POINTER(pdh_fmt_item_w))

            return [
                ((fmt_counter_items[idx].instance_name or "").lower(), 
                 fmt_counter_items[idx].formatted_value.double_value)
                for idx in range(itemcount.value)
                if fmt_counter_items[idx].formatted_value.c_status == 0
                and fmt_counter_items[idx].formatted_value.double_value >= 0
            ]

        def samples(self):
            if not self.ready or self.pdh.PdhCollectQueryData(self.query) != 0:
                return None

            eng_samples = self.read_counter_array(self.eng_counter)

            if self.has_dedi_counter:
                dedi_samples = self.read_counter_array(self.dedi_counter)
            else: dedi_samples = []

            if self.has_shar_counter:
                shar_samples = self.read_counter_array(self.shar_counter)
            else: shar_samples = []

            gpu_metrics = []
            for adapter in self.adapters:
                luid_key = adapter["luid_key"]
                util_by_eng = {}

                for instance_name, util_percent in eng_samples:
                    if luid_key in instance_name and util_percent > 0:
                        name_tokens = instance_name.split("_")
                        for token_idx in range(len(name_tokens) - 1):
                            if name_tokens[token_idx] == "eng":
                                eng_id = name_tokens[token_idx + 1]
                                util_by_eng[eng_id] = (util_by_eng.get(eng_id, 0.0) + util_percent)
                                break

                if util_by_eng:
                    peak_util = min(100.0, max(util_by_eng.values()))
                else: peak_util = 0.0

                dedi_bytes_used = sum(bytes_used for instance_name, bytes_used in dedi_samples if luid_key in instance_name)
                shar_bytes_used = sum(bytes_used for instance_name, bytes_used in shar_samples if luid_key in instance_name)

                used_gib = (dedi_bytes_used + shar_bytes_used) / (1024**3)
                gpu_metrics.append((peak_util, used_gib, adapter["total"]))

            return gpu_metrics
        
_glock = threading.Lock()
_gmon_started = False

_GPU_STATS = [
    (0, 0.0, _DXGI_ADAPTERS[idx]["total"] if idx < len(_DXGI_ADAPTERS) else 0.0)
    for idx in range(len(GPU_LIST))
]

def _gworker():
    pdh_reader = None
    COM_initd = False

    try:
        if system == "Windows":
            if _DXGI_ADAPTERS:
                pdh_reader = _gpu_pdh_reader(_DXGI_ADAPTERS)

            if not (pdh_reader and pdh_reader.ready):
                try:
                    import pythoncom
                    pythoncom.CoInitialize()
                    COM_initd = True
                except Exception as e:
                    r_logger.warning("Failed to initialize COM: %s", e)

        while True:
            try:
                if pdh_reader and pdh_reader.ready:
                    gpu_metrics = pdh_reader.samples()
                else: gpu_metrics = None

                if gpu_metrics is None:
                    gpu_metrics = get_gpu_stats()

                with _glock:
                    _GPU_STATS[:] = gpu_metrics
            except Exception as e:
                r_logger.error("GPU monitor tick failed: %s", e)

            time.sleep(1)
    finally:
        if pdh_reader:
            pdh_reader.close()

        if COM_initd:
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except Exception as e:
                r_logger.warning("Failed to uninitialize COM: %s", e)
            finally:
                COM_initd = False

def start_gmonitor():
    global _gmon_started

    if _gmon_started:
        return

    _gmon_started = True

    t = threading.Thread(target=_gworker, name="gpudae_2", daemon=True)
    t.start()

def gexposed():
    with _glock:
        return list(_GPU_STATS)