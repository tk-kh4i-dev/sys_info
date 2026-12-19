// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#include <algorithm>
#include <cctype>
#include <exception>
#include <format>
#include <fstream>
#include <sstream>

#if defined(_WIN32) || defined(_WIN64)
#include <windows.h>
#else
#include <sys/utsname.h>
#endif

// local modules
#include "debug_logger.hpp" // debug framework's header file
#include "os_info.hpp"

std::string os_inf() {
    std::string sys_name;
#if defined(_WIN32) || defined(_WIN64)
    sys_name = "Windows";
#elif defined(__APPLE__)
    sys_name = "Darwin";
#elif defined(__linux__)
    sys_name = "Linux";
#else
    sys_name = "Unknown";
#endif
    
    if (sys_name == "Windows") {
        try {
#if defined(_WIN32) || defined(_WIN64)
            HKEY key;

            LONG status = RegOpenKeyExA(HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", 0, KEY_READ, &key);

            if (status != ERROR_SUCCESS) {
                throw std::runtime_error("Failed to open registry for Windows's OS info.");
            }

            auto query_str = [](HKEY hkey, const char* valueName) -> std::string {
                char buffer[256]{};

                DWORD dataSize = sizeof(buffer);

                if (RegQueryValueExA(hkey, valueName, NULL, NULL, reinterpret_cast<LPBYTE>(buffer), &dataSize) == ERROR_SUCCESS) {
                    return std::string(buffer);
                }

                throw std::runtime_error("Registry: string value required not found.");
            };

            auto query_DWORD = [](HKEY hkey, const char* valueName) -> DWORD {
                DWORD value = 0;
                DWORD dataSize = sizeof(value);

                if (RegQueryValueExA(hkey, valueName, NULL, NULL, reinterpret_cast<LPBYTE>(&value), &dataSize) == ERROR_SUCCESS) {
                    return value;
                }

                throw std::runtime_error("Registry: DWORD value required not found");
            };

            std::string product_name = query_str(key, "ProductName");
            std::string display_ver = query_str(key, "DisplayVersion");

            DWORD nt_major = 0;
            try {
                nt_major = query_DWORD(key, "CurrentMajorVersionNumber");
            } 
            catch (...) {
                nt_major = 0;
            }
            
            DWORD nt_minor = 0;
            try {
                nt_minor = query_DWORD(key, "CurrentMinorVersionNumber");
            }
            catch (...) {
                nt_minor = 0;
            }

            std::string build_str = query_str(key, "CurrentBuildNumber");
            
            std::string build_clean;

            for (char c : build_str) {
                if (std::isdigit(static_cast<unsigned char>(c))) { // only accept the string if the string is all digits, which make up the build number, e.g. '26100'
                    build_clean.push_back(c);
                }
            }

            int build_num = build_clean.empty() ? 0 : std::stoi(build_clean);

            std::string ubr_str;
            try {
                DWORD ubr_val = 0;
                DWORD dataSize = sizeof(ubr_val);
                
                if (RegQueryValueExA(key, "UBR", NULL, NULL, reinterpret_cast<LPBYTE>(&ubr_val), &dataSize) == ERROR_SUCCESS) {
                    ubr_str = std::format(".{}", ubr_val);
                }
                else {
                    throw std::runtime_error("UBR value not found in registry.");
                }
            }
            catch (const std::exception&) {
                ubr_str = "";
            }

            // display the service pack rev. on older Windows versions, 'sp' refers to 'service pack', 
            // sorry if it feels too abbreviated.
            std::string sp_str = "";
            try {
                std::string csd_val = query_str(key, "CSDVersion");
                if (!csd_val.empty()) {
                    std::string sp_clean;
                    
                    for (char c : csd_val) {
                        if (std::isdigit(static_cast<unsigned char>(c))) { // also only accept string if string is all digits. 
                            sp_clean.push_back(c);
                        }
                    }

                    if (!sp_clean.empty()) {
                        sp_str = std::format(" SP{}", sp_clean);
                    }
                }
            }
            catch (const std::exception&) {}

            RegCloseKey(key);

            if (build_num >= 22000 && product_name.find("Windows 10") != std::string::npos) {
                size_t pos = product_name.find("Windows 10");
                product_name.replace(pos, 10, "Windows 11");
            }

            std::string machine = "x86_64";
#if defined(_M_ARM64) || defined(__aarch64__)
            machine = "ARM64";
#elif defined(_M_IX86) || defined(__i386__)
            machine = "x86";
#endif
            return std::format("{}{} {} (Build {}.{}.{}{} - {})", product_name, sp_str, display_ver, nt_major, nt_minor, build_str, ubr_str, machine);
#else
            throw std::runtime_error("Incompatible platform!");
#endif
        }
        catch (const std::exception& e) {
            r_logger.error(std::format("Failed to read registry values: {}", e.what()));
            return "Windows";
        }
    }

    else if (sys_name == "Darwin") {} // fallback below will catch darwin and missing linux distros

    else if (sys_name == "Linux") {
        try {
            std::ifstream f("/etc/os-release");
            if (f.is_open()) {
                std::string line;

                while (std::getline(f, line)) {
                    if (line.rfind("PRETTY_NAME=", 0) == 0) {
                        size_t pos = line.find('=');

                        if (pos != std::string::npos) {
                            std::string val = line.substr(pos + 1);

                            val.erase(0, val.find_first_not_of(" \t\"'"));
                            val.erase(val.find_last_not_of(" \t\"'\r\n") + 1);

                            return val;
                        }
                    }
                }
            }
        }
        catch (const std::exception& e) {
            r_logger.error(std::format("Failed to read /etc/os-release: {}", e.what()));
            return "Linux";
        }
    }

// if not Windows. For macOS or unknown platforms.
#if !defined(_WIN32) && !defined(_WIN64)
    struct utsname uname_val;

    if (uname(&uname_val) == 0) {
        std::string mac_nonos_linux

        if (mac_nonos_linux == "x86_64" || mac_nonos_linux == "amd64") {
            mac_nonos_linux = "x86_64";
        }
        else if (mac_nonos_linux == "aarch64" || mac_nonos_linux == "arm64") {
            mac_nonos_linux = "ARM64";
        }

        return std::format("{} {} ({})", uname_val.sysname, uname_val.release, macos_non_linux);
    }
#endif

    return sys_name;
}