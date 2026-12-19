// Copyright (c) 2026 tk-kh4i-dev. All rights reserved.

/*
To use, compile with standard C++20 via build.sh or cmake and execute the binary.
*/

#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <sstream>

#if defined(_WIN32) || defined(_WIN64)
#include <windows.h>
#else
#include <sys/utsname.h>
#endif

// local modules
#include "src/sys_info.hpp" // import our function that does the loop from sys_info.hpp

// compatibility checks
void compa_check() {
    if (sizeof(void*) * 8 != 64) {
        std::cerr << "ERROR: This utility must be executed on a 64-bit environment.\n";
        std::exit(1);
    }

#if defined(_WIN32) || defined(_WIN64)
    typedef NTSTATUS(WINAPI* pfnRtlGetVersion)(PRTL_OSVERSIONINFOW);

    HMODULE hNtdll = GetModuleHandleA("ntdll.dll");

    RTL_OSVERSIONINFOW winver{ sizeof(RTL_OSVERSIONINFOW) };

    if (hNtdll) {
        auto RtlGetVersion = reinterpret_cast<pfnRtlGetVersion>(GetProcAddress(hNtdll, "RtlGetVersion"));

        if (RtlGetVersion) {
            RtlGetVersion(&winver);
        }
    }

    if (winver.dwMajorVersion < 6 || (winver.dwMajorVersion == 6 && winver.dwMinorVersion < 1)) {
        std::cerr << "ERROR: OSes older than Windows 7 SP1 or Windows Server 2008 R2 is not supported.\n";
        std::exit(1);
    }

    if (winver.dwMajorVersion < 10) {
        char sysroot_buf[MAX_PATH]{};
        GetWindowsDirectoryA(sysroot_buf, MAX_PATH);

        std::filesystem::path sysroot(sysroot_buf[0] != '\0' ? sysroot_buf : "C:\\Windows");
        std::filesystem::path ucrt = sysroot / "System32" / "ucrtbase.dll";

        if (!std::filesystem::exists(ucrt)) {
            std::cerr << "ERROR: Universal C Runtime extension not found.\n"
                      << "Please install update KB2999226 before continuing.\n";
            std::exit(1);
        }
    }

#elif defined(__APPLE__)
    struct utsname uts;
    
    if (uname(&uts) == 0) {
        std::string machine = uts.machine;
        bool mac64 = (machine.find("64") != std::string::npos || machine == "x86_64" || machine == "arm64");

        if (!mac64) {
            std::cerr << "ERROR: This utility requires a 64-bit macOS operating system.\n";
            std::exit(1);
        }

        try {
            std::string macver = uts.release;
            std::vector<int> macparts;
            std::stringstream ss(macver);
            std::string item;

            while (std::getline(ss, item, '.') && macparts.size() < 2) {
                try {
                    macparts.push_back(std::stoi(item));
                }
                catch (...) {}
            }

            while (macparts.size() < 2) {
                macparts.push_back(0);
            }

            if (macparts[0] < 13) {
                std::cerr << "ERROR: This utility requires macOS X 10.9 (Mavericks) or newer.\n";
                std::exit(1);
            }
        }
        catch (...) {}
    }

#elif defined(__linux__)
    struct utsname uts;

    if (uname(&uts) == 0) {
        std::string machine = uts.machine;
        bool linux64 = (machine.find("64") != std::string::npos || machine == "amd64");
        
        if (!linux64) {
            std::cerr << "ERROR: This utility can only execute on a 64-bit Linux distribution.\n";
            std::exit(1);
        }

        try {
            std::string kernelver = uts.release;
            size_t hyphen_pos = kernelver.find('-');

            if (hyphen_pos != std::string::npos) {
                kernelver = kernelver.substr(0, hyphen_pos);
            }

            std::vector<int> kernelparts;
            std::stringstream ss(kernelver);
            std::string item;

            while (std::getline(ss, item, '.') && kernelparts.size() < 3) {
                try {
                    kernelparts.push_back(std::stoi(item));
                }
                catch (...) {}
            }

            while (kernelparts.size() < 3) {
                kernelparts.push_back(0);
            }

            if (std::tuple(kernelparts[0], kernelparts[1], kernelparts[2]) < std::tuple(2, 6, 13)) {
                std::cerr << "ERROR: Execution needs Linux Kernel 2.6.13 or newer.\n";
                std::exit(1);
            }
        }
        catch (...) {}
    }

#endif
}

// execute sys_info.cpp and handover control to it IF compatiblity check succeeds
int main(int argc, char* argv[]) {
#if defined(_WIN32) || defined(_WIN64)
    SetConsoleCP(65001);
    SetConsoleOutputCP(65001);
#endif

    compa_check();

    auto src_dir = std::filesystem::current_path() / "src"; // finds and maps the files/directories

    return run(argc, argv);
}