# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.

"""
Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.

Can be used for displaying the current system's information

LICENSE: See details in 'LICENSE' in root directory
""" 

import os
import platform
import psutil
import re
import sys
import time

import colorama
from colorama import Fore, Style

system = platform.system()

# local modules
from config.config import (
    UI_LENGTH,
    UI_WIDTH,
    OS_BIN_DEFAULTS,
    BIN_AUTO,
    BIN_MANUAL,
    HIDE_IP
)
import src.internal.debug._debug_logger as _debug_logger # debug framework
from src.internal.debug._debug_logger import r_logger
from src.internal.collectors._cpustats import CPU_NAME, _cpu_clock # active cpu clock
from src.internal.collectors._gpustats import GPU_LIST, get_gpu_stats # retrieve system's GPU info such as name and resource usage
import src.internal.collectors._ramspecs as _ramspecs # list ram modules and their specs
import src.internal.collectors._netstats as _netst # network stats worker
from src.internal.collectors._os_info import os_inf, PC_MODEL # display system OS information

__version__ = "2.21.1"
__suffix__ = "-alpha" # not affected by VERSION

# use alternate buffer on exit if system is Windows 10 Build 1511 and above
if system == "Windows" and sys.getwindowsversion().major >= 10 and sys.getwindowsversion().build >= 10586:
    colorama.just_fix_windows_console()
    colorama.init(autoreset=True, convert=False, strip=False)
else:
    colorama.init(autoreset=True)

net_start = psutil.net_io_counters()

ANSI_ESC = re.compile(r'\x1b\[[0-9;]*[mK]')

# left-align text and ignore non-printable ANSI escape sequences
def ljust_ansi_ignore(text, width, fillchar=' '):
    visi_len = len(ANSI_ESC.sub('', text))
    padding = max(0, width - visi_len)
    return text + (fillchar * padding)

def format_l(text=""):
    inn_width = UI_WIDTH - 2
    return f"│ {ljust_ansi_ignore(text, inn_width)} │"
    
def size(n_bytes):
    if BIN_AUTO:
        # finds current OS, if OS is Windows, factor = 1024, if OS is unknown, default to factor of 1000
        current_os = platform.system()
        use_binary = OS_BIN_DEFAULTS.get(current_os)
    else:
        use_binary = BIN_MANUAL

    factor = 1024 if use_binary else 1000

    for unit in ["", "K", "M", "G", "T", "P", "E", "Z", "Y"]: # data size units
        if n_bytes < factor:
            suffix = "B" if (unit == "" or not use_binary) else "iB"
            return f"{n_bytes:.2f} {unit}{suffix}"
        n_bytes /= factor

def draw_header(title, version):
    version_str = f"v{__version__}{__suffix__}"
    header_text = f"{title} {version}"
    inn_width = UI_WIDTH - 2
    
    print("┌" + "─" * UI_WIDTH + "┐")
    print(f"│ {header_text.center(inn_width)} │")
    print(f"│ {version_str.center(inn_width)} │")
    print("├" + "─" * UI_WIDTH + "┤")

def draw_footer():
    print("└" + "─" * UI_WIDTH + "┘")

def main_UI():
    """This is the main loop (function) of the utility."""
    print("\033[H", end="", flush=True)

    draw_header("SYSTEM DIAGNOSTICS & MONITOR", "")
    
    # OS Info
    uname = platform.uname()
    _os_inf = os_inf()
    max_model_len = UI_WIDTH - 15
    pc_model = PC_MODEL[:max_model_len] if len(PC_MODEL) > max_model_len else PC_MODEL

    print(format_l(f"[SYS] System Model: {pc_model}"))
    print(format_l(f"[SYS] OS: {_os_inf}"))
    print(format_l(f"[SYS] Hostname: {uname.node}"))
    
    # CPU Info
    print("├" + "─" * UI_WIDTH + "┤")
    max_cpu_len = UI_WIDTH - 16

    cpu_name = CPU_NAME[:max_cpu_len] if len(CPU_NAME) > max_cpu_len else CPU_NAME

    print(format_l(f"[CPU] Model: {cpu_name}"))

    print(format_l(f"[CPU] Cores: {psutil.cpu_count(logical=False)} Physical | {psutil.cpu_count(logical=True)} Logical"))

    cpufreq = psutil.cpu_freq()
    active_cpufreq = _cpu_clock()
    if cpufreq and active_cpufreq and active_cpufreq > 0:
        print(format_l(f"[CPU] Base Clock: {cpufreq.max / 1000:.2f} GHz | Active Clock: {Fore.WHITE + Style.BRIGHT}{active_cpufreq:.2f} GHz{Style.RESET_ALL}"))
    
    cpu_usage = psutil.cpu_percent(interval=0)
    if cpu_usage >= 80:
        cpu_bar_color = Fore.RED + Style.BRIGHT
    elif cpu_usage >= 60:
        cpu_bar_color = Fore.YELLOW + Style.BRIGHT
    else:
        cpu_bar_color = Fore.WHITE + Style.BRIGHT

    bar_length = UI_LENGTH
    filled_length = int(round(bar_length * cpu_usage / 100))
    bar = cpu_bar_color + '█' * filled_length + Style.RESET_ALL + '░' * (bar_length - filled_length)
    print(format_l(f"[CPU] Load: [{bar}] {cpu_bar_color}{cpu_usage}%{Style.RESET_ALL}"))
    
    # Memory Info
    print("├" + "─" * UI_WIDTH + "┤")
    svmem = psutil.virtual_memory()
    print(format_l(f"[MEM] Total: {size(svmem.total)} | Available: {size(svmem.available)}"))

    if svmem.percent >= 80:
        ram_bar_color = Fore.RED + Style.BRIGHT
    elif svmem.percent >= 60:
        ram_bar_color = Fore.YELLOW + Style.BRIGHT
    else:
        ram_bar_color = Fore.WHITE + Style.BRIGHT

    ram_filled = int(round(bar_length * svmem.percent / 100))
    ram_bar = ram_bar_color + '█' * ram_filled + Style.RESET_ALL + '░' * (bar_length - ram_filled)
    print(format_l(f"[MEM] Usage: [{ram_bar}] {ram_bar_color}{svmem.percent}%{Style.RESET_ALL}"))

    for slot_index, dimm_module in enumerate(_ramspecs.RAM_MODULES):
        if dimm_module["part"]:
            part_number_str = f"{dimm_module['part']}"
        else:
            part_number_str = "Unknown"

        dimm_spec_line = (
            f"[MEM] DIMM {slot_index}: {part_number_str} — {dimm_module['type']} @ "
            f"{dimm_module['speed']} — {dimm_module['capacity']}"
        )

        max_dimm_line_width = UI_WIDTH - 2

        if len(dimm_spec_line) > max_dimm_line_width:
            dimm_spec_line = dimm_spec_line[:max_dimm_line_width]

        print(format_l(dimm_spec_line))

    # GPU Info
    print("├" + "─" * UI_WIDTH + "┤")
    gpu_stats = get_gpu_stats()

    for idx, gpu_name in enumerate(GPU_LIST):
        if idx < len(gpu_stats):
            cur_stat = gpu_stats[idx]

        while isinstance(cur_stat, (tuple, list)) and len(cur_stat) == 1 and isinstance(cur_stat[0], (tuple, list)):
            cur_stat = cur_stat[0]

        gpu_load_used, vram_used, vram_total = (list(cur_stat) + [0, 0.0, 0.0])[:3]
        gpu_load_total = 100
       
        # Extract the number if it's wrapped in a tuple/list, then convert to float
        if isinstance(gpu_load_used, (tuple, list)):
            gpu_load_used = float(gpu_load_used[0])
        else:
            gpu_load_used = float(gpu_load_used)

        if isinstance(vram_used, (tuple, list)):
            vram_used = float(vram_used[0]) 
        else: 
            vram_used = float(vram_used)

        if isinstance(vram_total, (tuple, list)):
            vram_total = float(vram_total[0])
        else: 
            vram_total = float(vram_total)
        
        if 0.0 < vram_total < 1.0:
            # Format in MB (convert GB to MB)
            vram_str = f"{vram_used * 1024:.0f} / {vram_total * 1024:.0f} MB"
        else:
            # Format in GB
            vram_str = f"{vram_used:.2f} / {vram_total:.2f} GB"

        stats = f"{gpu_load_used:.0f} / {gpu_load_total}% | {vram_str}"

        max_gpu_len = (UI_WIDTH - 2) - len(f"[GPU {idx}] ") - len(stats) - 1
        if len(gpu_name) > max_gpu_len:
            gpu_tchard = gpu_name[:max_gpu_len] # tchard = truncated
        else:
            gpu_tchard = gpu_name # tchard = truncated

        l_char = f"[GPU {idx}] {gpu_tchard}"
        space_gap = " " * max(1, (UI_WIDTH - 2) - len(l_char) - len(stats))

        print(format_l(f"{l_char}{space_gap}{stats}"))
    
    # Network Info
    print("├" + "─" * UI_WIDTH + "┤")

    public_ip, private_ip, dload_str, uload_str, ping_info = _netst.exposed()
    
    display_pub_ip = "Hidden" if HIDE_IP == True else public_ip
    display_priv_ip = "Hidden" if HIDE_IP == True else private_ip

    print(format_l(f"[NET] Public IP: {display_pub_ip}"))
    print(format_l(f"[NET] Private IP: {display_priv_ip}"))
    print(format_l(f"[NET] Download: {dload_str} | Upload: {uload_str}"))
    print(format_l(f"[NET] Latency: {ping_info}"))

    # Disk Info
    print("├" + "─" * UI_WIDTH + "┤")
    print(format_l("[DSK] Mountpoint         Total           Used             Usage"))

    system = platform.system()

    partitions = psutil.disk_partitions(all=False)

    if system != "Windows":
        known_mnts = {p.mountpoint for p in partitions}
        for p in psutil.disk_partitions(all=True):
            if p.mountpoint not in known_mnts and p.fstype == '9p' and 'aname=drvfs' in p.opts:
                partitions.append(p)

    seen_drives = set() # linux
    
    for partition in partitions:
        if 'loop' in partition.device or not partition.fstype or 'ro' in partition.opts.split(','):
            continue

        try:
            stat_dev = os.stat(partition.mountpoint).st_dev
            if stat_dev in seen_drives:
                continue
            seen_drives.add(stat_dev)

            partition_usage = psutil.disk_usage(partition.mountpoint)
            
            if partition_usage.percent >= 90:
                disk_bar_color = Fore.RED + Style.BRIGHT
            elif partition_usage.percent >= 80:
                disk_bar_color = Fore.YELLOW + Style.BRIGHT
            else:
                disk_bar_color = Fore.WHITE + Style.BRIGHT

            mnt = partition.mountpoint
            if len(mnt) > 12:
                mnt = "..." + mnt[-9:]

            disk_str = f"         {mnt:<12} " \
                       f"{size(partition_usage.total):<10} " \
                       f"      {size(partition_usage.used):<10} " \
                       f"        {disk_bar_color}{partition_usage.percent}%{Style.RESET_ALL}"
            
            print(format_l(disk_str))
        except (PermissionError, OSError, ValueError) as e:
            r_logger.error("Couldn't display disk information for %s: %s", partition.mountpoint, e)
            continue

    draw_footer()

def main():
    """Starting entry of program."""
    is_debug = "--debug" in sys.argv[1:]

    if is_debug:
        _debug_logger.ini_log("DEBUG")
    else:
        _debug_logger.ini_log()

    if os.name == 'nt':
        try:
            os.system('')
        except Exception:
            pass

    # for dramatic effects
    if is_debug:
        r_logger.debug("[!] Starting ...")
        r_logger.debug("Initializing collectors ...")
        r_logger.debug("Starting network monitor ...")
        from src.internal.collectors._netstats import start_net_monitor
        start_net_monitor()
        r_logger.debug("Startup completed.")
    else:
        from src.internal.collectors._netstats import start_net_monitor
        start_net_monitor()

    try:
        print("\033[?1049h\033[H\033[?25l", end="", flush=True)
        while True:
            main_UI() # the main UI loop runs here in main
            time.sleep(1) # refresh the loop every 1 second
    except KeyboardInterrupt:
        r_logger.info("Process terminated. Exit code: %s.", 0)
        sys.exit(0)
    finally:
        print("\033[?25h\033[?1049l", end="", flush=True)
