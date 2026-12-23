# Copyright (c) 2025-2026 tk-kh4i-dev. All rights reserved.

"""
To use, execute `python run.py` or `python3 run.py` in a terminal.
"""

import os
import sys
import struct
import platform

PY_MIN_VER = (3, 6)
LINUX_MIN_VER = (2, 6, 13)

if getattr(sys, 'frozen', False):
    sys.path.insert(0, os.path.dirname(sys.executable))

# compatibility checks
def compa_check():
    if "--skip-checks" in sys.argv[1:]:
        return

    if struct.calcsize("P") * 8 != 64:
        print("ERROR: This utility must be executed on a 64-bit Python installation")
        print("Press Ctrl + C to exit ...")
        if KeyboardInterrupt:
            raise SystemExit(1)
        
    if sys.version_info < PY_MIN_VER:
        print("ERROR: This utility must be executed using at least Python 3.6")
        print("Press Ctrl + C to exit ...")
        if KeyboardInterrupt:
            raise SystemExit(1)

    system = os.name
    system1 = sys.platform

    if system == 'nt':
        winver = sys.getwindowsversion()

        if winver.major < 6 or (winver.major == 6 and winver.minor < 1):
            print("ERROR: OSes older than Windows 7 SP1 or Windows Server 2008 R2 is not supported.")
            print("Press Ctrl + C to exit ...")
            if KeyboardInterrupt:
                raise SystemExit(1)

        win64 = os.environ.get('PROCESSOR_ARCHITECTURE', '').endswith('64') or \
                os.environ.get('PROCESSOR_ARCHITEW6432') is not None
        
        if not win64:
            print("ERROR: This utility requires a 64-bit Windows operating system.")
            print("Press Ctrl + C to exit ...")
            if KeyboardInterrupt:
                raise SystemExit(1)
            
        if winver.major < 10:
            sysroot = os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'))
            ucrt = os.path.join(sysroot, 'ucrtbase.dll')

            if not os.path.exists(ucrt):
                print(
                    "ERROR: Universal C Runtime extension not found.\n"
                    "Please install update KB2999226 before continuing."
                )
                print("Press Ctrl + C to exit ...")
                if KeyboardInterrupt:
                    raise SystemExit(1)
                
    elif system1 == 'darwin':
        machine = platform.machine()
        mac64 = '64' in machine or machine == 'x86_64' or machine == 'arm64'
    
        if not mac64:
            print("ERROR: This utility requires a 64-bit macOS operating system.")
            print("Press Ctrl + C to exit ...")
            if KeyboardInterrupt:
                raise SystemExit(1)
    
        try:
            macver = platform.mac_ver()[0]
            macparts = [int(x) for x in macver.split('.')[:2]]

            while len(macparts) < 2:
                macparts.append(0)

            if macparts[0] < 10 or (macparts[0] == 10 and macparts[1] < 9):
                print("ERROR: This utility requires macOS X 10.9 (Mavericks) or newer.")
                print("Press Ctrl + C to exit ...")
                if KeyboardInterrupt:
                    raise SystemExit(1)
        except (ValueError, IndexError):
            pass

    elif system1.startswith('linux'):
        machine = platform.machine()
        linux64 = '64' in machine or machine == 'amd64'

        if not linux64:
            print("ERROR: This utility can only execute on a 64-bit Linux distribution.")
            print("Press Ctrl + C to exit ...")
            if KeyboardInterrupt:
                raise SystemExit(1)

        try:
            kernelver = platform.release().split('-')[0]
            kernelparts = [int(x) for x in kernelver.split('.')[:3]]

            while len(kernelparts) < 3:
                kernelparts.append(0)

            if tuple(kernelparts) < LINUX_MIN_VER:
                print("ERROR: Execution needs Linux Kernel 2.6.13 or newer.")
                print("Press Ctrl + C to exit ...")
                if KeyboardInterrupt:
                    raise SystemExit(1)
        except (ValueError, IndexError):
            pass

compa_check()

import pathlib # if compa_check() succeeds, import pathlib 
import multiprocessing
import time

# --- version, suffix checking ------------------------------------------------------------- #
root_dir = pathlib.Path(__file__).parent.resolve()
src_dir = root_dir / "src"
sys.path.insert(0, str(root_dir))

ver_file = root_dir / "VERSION"
main_eng = src_dir / "main.py"

if ver_file.exists() and main_eng.exists():
    try:
        ver_extract = [
            line.strip() for line in ver_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        current_ver = ver_extract[0] if len(ver_extract) > 0 else ""
        suffix = ver_extract[1] if len(ver_extract) > 1 else ""

        if current_ver:
            maincontent = main_eng.read_text(encoding="utf-8")
            lines = maincontent.splitlines()
            
            for idx, line in enumerate(lines):
                if line.startswith("__version__ =") or line.startswith("__version__="):
                    lines[idx] = f'__version__ = "{current_ver}"'
                    break
            else:
                lines.insert(3, f'__version__ = "{current_ver}"')

            main_eng.write_text("\n".join(lines) + "\n", encoding="utf-8")

        expected_name = f"sys_info_{current_ver}{suffix}"

        if root_dir.name != expected_name:
            new_name = root_dir.parent / expected_name
            print("Detected change in VERSION. Updating ...", flush=True)

            # if current name doesnt match expected_name, change the name and restart the process
            if not new_name.exists():
                root_dir.rename(new_name)
                os.chdir(new_name)
                root_dir = new_name.resolve()
                src_dir = root_dir / "src"
                sys.path[0] = str(src_dir)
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
        from src.internal.debug._debug_logger import r_logger
        
        if "--debug" in sys.argv[1:]:
            r_logger.warning("[!] WARNING: Compatibility checks bypassed.")

        print("[!] WARNING: Compatibility checks bypassed.", flush=True)
        time.sleep(0.4)
    
    from src.main import main # import our function that does the loop from main.py
    main()