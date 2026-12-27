# Copyright (c) 2025-2026 tk-kh4i-dev.
## Bootstrapper -- DO NOT MODIFY

"""
To use, execute `python run.py` or `python3 run.py` in a terminal. If you found a `run.cmd`, use it instead.
"""

from __future__ import print_function

import os
import sys
import struct
import platform

PY_MIN_VER = (3, 6)
LINUX_MIN_VER = (2, 6, 13)

if getattr(sys, 'frozen', False):
    sys.path.insert(0, os.path.dirname(sys.executable))

# i landed on this, this will be final. NO MORE threading. 3am debugging fucked my sleep schedule up so bad
def _fwait(err_msg):
    print("ERROR: {0}".format(err_msg))

    print("Press Ctrl+C to exit ...")
    sys.stdout.flush()

    import time
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        raise SystemExit(1)

# compatibility checks
def compa_check():
    if "--skip-checks" in sys.argv[1:]:
        return

    if struct.calcsize("P") * 8 != 64:
        _fwait("This utility must be executed on a 64-bit Python installation")
        
    if sys.version_info < PY_MIN_VER:
        _fwait("This utility must be executed using at least Python 3.6")

    system = os.name
    system1 = sys.platform
    machine = platform.machine()

    if system == 'nt':
        winver = sys.getwindowsversion()
        winmajor, winminor = winver[0], winver[1]

        if winmajor < 6 or (winmajor == 6 and winminor < 1):
            _fwait("OSes older than Windows 7 SP1 or Windows Server 2008 R2 is not supported.")

        win64 = os.environ.get('PROCESSOR_ARCHITECTURE', '').endswith('64') or \
                os.environ.get('PROCESSOR_ARCHITEW6432') is not None
        
        if not win64:
            _fwait("This utility requires a 64-bit Windows operating system")
            
        if winmajor < 10:
            sysroot = os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'))
            ucrt = os.path.join(sysroot, 'ucrtbase.dll')

            if not os.path.exists(ucrt):
                _fwait("Universal C Runtime extension not found.\n"
                    "Please install update KB2999226 before continuing.")
    
    elif system1 == 'darwin':
        mac64 = '64' in machine or machine == 'x86_64' or machine == 'arm64'
    
        if not mac64:
            _fwait("This utility requires a 64-bit macOS operating system.")
    
        try:
            macver = platform.mac_ver()[0]
            macparts = [int(x) for x in macver.split('.')[:2]]

            while len(macparts) < 2:
                macparts.append(0)

            if macparts[0] < 10 or (macparts[0] == 10 and macparts[1] < 9):
                _fwait("This utility requires macOS X 10.9 (Mavericks) or newer.")
        except (ValueError, IndexError):
            pass

    elif system1.startswith('linux'):
        linux64 = '64' in machine or machine == 'amd64'

        if not linux64:
            _fwait("This utility can only execute on a 64-bit Linux distribution.")

        try:
            kernelver = platform.release().split('-')[0]
            kernelparts = [int(x) for x in kernelver.split('.')[:3]]

            while len(kernelparts) < 3:
                kernelparts.append(0)

            if tuple(kernelparts) < LINUX_MIN_VER:
                _fwait("Execution needs Linux Kernel 2.6.13 or newer.")
        except (ValueError, IndexError):
            pass

compa_check()

import multiprocessing
import time

# --- version, suffix checking ------------------------------------------------------------- #
root_dir = os.path.abspath(os.path.dirname(__file__))
src_dir = os.path.join(root_dir, "src")

sys.path.insert(0, str(root_dir))

ver_file = os.path.join(root_dir, "VERSION")
main_eng = os.path.join(src_dir, "main.py")

if os.path.exists(ver_file) and os.path.exists(main_eng):
    try:
        with open(ver_file, "r", encoding="utf-8") as f:
            ver_extract = [
                line.strip() for line in f.read().splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]

        current_ver = ver_extract[0] if len(ver_extract) > 0 else ""
        suffix = ver_extract[1] if len(ver_extract) > 1 else ""

        if current_ver:
            with open(main_eng, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
            
            for idx, line in enumerate(lines):
                if line.startswith("__version__ =") or line.startswith("__version__="):
                    lines[idx] = '__version__ = "{0}"'.format(current_ver)
                    break
            else:
                lines.insert(3, '__version__ = "{0}"'.format(current_ver))

            with open(main_eng, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")

        expected_name = "sys_info_{0}{1}".format(current_ver, suffix)

        if os.path.basename(root_dir) != expected_name:
            new_name = os.path.join(os.path.dirname(root_dir), expected_name)

            print("Detected change in VERSION. Updating ...")
            sys.stdout.flush()

            # if current name doesnt match expected_name, change the name and exit the process
            if not os.path.exists(new_name):
                os.rename(root_dir, new_name)
                os.chdir(new_name)
                root_dir = os.path.realpath(new_name)
                src_dir = os.path.join(root_dir, "src")
                sys.path[0] = str(root_dir)
                input("Version updated. Press any key to close ...")
                sys.exit(0)
    except Exception as e:
        from src.internal.debug._debug_logger import r_logger
        r_logger.error("Rename error: %s", e)
# ------------------------------------------------------------------------------------------ #

# execute main.py and handover control to it
if __name__ == "__main__":
    multiprocessing.freeze_support()

    if "--skip-checks" in sys.argv[1:]:
        if "--debug" in sys.argv[1:]:
            from src.internal.debug._debug_logger import r_logger
            r_logger.warning("[!] WARNING: Compatibility checks bypassed.")

        print("[!] WARNING: Compatibility checks bypassed.")
        sys.stdout.flush()
        time.sleep(0.4)
    
    from src.main import main # import our function that does the loop from main.py
    main()