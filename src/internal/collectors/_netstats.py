# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.
# Configs available in config/config.py

import platform
import psutil
import re
import socket
import subprocess
import threading
import time
import urllib.request

# local modules
from config.config import (
    API_URL,
    DEFAULT_HOST,
    DEFAULT_PORT,
    FACTOR,
    USE_BITS_NET_SPEED,
    UKNOWN_ERR
)
from src.internal.debug._debug_logger import r_logger # debug framework

NETFAIL = "127.0.0.1 (Offline)"
NETOFF = "Disconnected"

_DATA = {
    "publ_ip": "Initializing ...",
    "pvte_ip": "Initializing ...",
    "lat": "Initializing ...",
    "dload_str": "0.0 bps",
    "uload_str": "0.0 bps"
}

_lock = threading.Lock()
_net_start = psutil.net_io_counters()

target_host = DEFAULT_HOST # dns server ip

ipv6 = ":" in target_host
ipv4 = not ipv6

def _ping():
    """Send a ping to a server to get the latency value."""
    system = platform.system()

    if system == 'Windows':
        if ipv4:
            ip_cmd = ["ping"]
        elif ipv6:
            ip_cmd = ["ping", "-6"]
        cmd = ip_cmd + ["-n", "1", "-w", "1000", target_host]
    elif system == 'Darwin':
        if ipv4:
            ip_mac = "ping"
        elif ipv6:
            ip_mac = "ping6"
        cmd = [ip_mac, "-c", "1", "-W", "1000", target_host]
    elif system == 'Linux':
        if ipv4:
            ip_linux = "ping"
        elif ipv6:
            ip_linux = "ping6"
        cmd = [ip_linux, "-c", "1", "-W", "1", target_host]
    else:
        return NETOFF
    
    try:
        output = subprocess.run(cmd, universal_newlines=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        result = output.stdout.lower()
        match = re.search(r"(?:time[=<]\s*)?(\d+(?:\.\d+)?)\s*ms", result)
        
        if match:
            return f"{match.group(1)} ms"

        # if packet loss is 100% even with 3 ping tries then fallback to offline state
        if "timed out" in result or "100% packet loss" in result or "unreachable" in result:
            return NETOFF
    except Exception as e:
        r_logger.warning("Failed to process ping latency: %s", e)
        return NETOFF

def _pvt_ip():
    """Finds the private ip of the system it is executed on."""
    try:
        # find the local system's private ip by open a socket on port 80, changeable via global: DEFAULT_PORT
        if ipv4:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                # changeable via global: DEFAULT_HOST (defined in config.json)
                target_host = DEFAULT_HOST
                s.connect((target_host, DEFAULT_PORT))
                return s.getsockname()[0]
        elif ipv6:
            with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as s:
                target_host = DEFAULT_HOST
                s.connect((target_host, DEFAULT_PORT))
                return s.getsockname()[0]
    except Exception as e:
        r_logger.warning("Failed to resolve IP (private): %s", e)
        return NETFAIL

def _pub_ip():
    """Finds the public ip of the system it is executed on."""
    # if opening a socket to google via port 80 (default) in pvt_ip failed then there is a network issue,
    # then fallback to offline state
    if _pvt_ip() == NETFAIL:
        return NETFAIL

    # Query an API to get public ip. Public ones are recommended, 
    # but you can drop in any API that you want.
    try:
        with urllib.request.urlopen(API_URL, timeout=5) as response:
            return response.read().decode('utf-8')
    except Exception as e:
        r_logger.warning("Failed to resolve public IP: %s", e)
        return UKNOWN_ERR
        
def _net_speed(b_delta):
    """Format the internet speed measurement logic."""
    if USE_BITS_NET_SPEED: # bits per second logic
        speed = float(b_delta) * 8
        units = ['bps', 'Kbps', 'Mbps', 'Gbps', 'Tbps', 'Pbps', 'Ebps']
    else: # bytes per second logic
        speed = float(b_delta)
        units = ['B/s', 'KB/s', 'MB/s', 'GB/s', 'TB/s', 'PB/s', 'EB/s']
        
    factor = FACTOR # factor is 1000.0 by default, configurable in config/config.py

    for u in units:
        if speed < factor or u == units[-1]:
            break
        speed /= factor

    return f"{speed:.1f} {u}"

def _worker():
    global _net_start

    init_pub = _pub_ip()
    init_pvt = _pvt_ip()

    with _lock:
        _DATA["publ_ip"] = init_pub
        _DATA["pvte_ip"] = init_pvt

    while True:
        try:
            net_now = psutil.net_io_counters()

            dload_delta = net_now.bytes_recv - _net_start.bytes_recv
            uload_delta = net_now.bytes_sent - _net_start.bytes_sent

            _net_start = net_now

            cur_ping = _ping()
            cur_pvtip = _pvt_ip()

            with _lock:
                _DATA["dload_str"] = _net_speed(dload_delta)
                _DATA["uload_str"] = _net_speed(uload_delta)
                _DATA["lat"] = cur_ping
                _DATA["pvte_ip"] = cur_pvtip
        except Exception:
            pass

        time.sleep(1)

def start_net_monitor():
    t = threading.Thread(target=_worker, name="netdae", daemon=True)
    t.start()

def exposed():
    with _lock:
        return (
            _DATA["publ_ip"], 
            _DATA["pvte_ip"], 
            _DATA["dload_str"], 
            _DATA["uload_str"], 
            _DATA["lat"]
        )