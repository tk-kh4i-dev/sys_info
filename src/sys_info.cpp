// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <filesystem>
#include <format>
#include <iostream>
#include <memory>
#include <regex>
#include <string>
#include <thread>
#include <tuple>
#include <vector>

#if defined(_WIN32) || defined(_WIN64)
#include <windows.h>
#elif defined(__APPLE__)
#include <mach/mach.h>
#include <mach/vm_statistics.h>
#include <mach/host_info.h>
#include <sys/sysctl.h>
#include <unistd.h>
#elif defined(__linux__)
#include <sys/sysinfo.h>
#include <unistd.h>
#endif

// local modules
#include "classes.hpp" // helper classes header file
#include "debug_logger.hpp" // debug framework's header file
#include "gpustats.hpp" // gpu info header file
#include "netstats.hpp" // networking logic header file
#include "os_info.hpp" // os information header file

constexpr const char* VERSION = "3.0.0";

constexpr int UI_WIDTH = 70;
constexpr int BAR_LENGTH = 20;

constexpr bool BIN_AUTO = true;
constexpr bool BIN_MANUAL = false;

static std::string PUB_IP = "Initializing ...";
static std::atomic<bool> global_keep_run{true};

namespace Colors {
    constexpr const char* RESET_ALL = "\033[0m";
    constexpr const char* RED_BOLD = "\033[1;31m";
    constexpr const char* YELLOW_BOLD = "\033[1;33m";
    constexpr const char* WHITE_BOLD = "\033[1;37m";
}

static void sig_hand(int signal) {
    if (signal == SIGINT || signal == SIGTERM) {
        global_keep_run = false;
    }
}

static size_t get_visi_len(const std::string& text) {
    static const std::regex ansi_regex(R"(\x1b\[[0-9;]*[mK])");
    return std::regex_replace(text, ansi_regex, "").length();
}

static std::string ljust_ansi_ignore(const std::string& text, size_t width, char fillchar = ' ') {
    size_t visi_len = get_visi_len(text);
    size_t padding = (width > visi_len) ? (width - visi_len) : 0;
    return text + std::string(padding, fillchar);
}

static std::string center_text(const std::string& text, size_t width) {
    size_t visi_len = get_visi_len(text);
    if (visi_len >= width) return text;
    size_t left_pad = (width - visi_len) / 2;
    size_t right_pad = width - visi_len - left_pad;
    return std::string(left_pad, ' ') + text + std::string(right_pad, ' ');
}

static std::string format_l(const std::string& input_line) {
    std::string clean_line = input_line;
    
    size_t pos;

    while ((pos = clean_line.find("\033[")) != std::string::npos) {
        size_t end_pos = clean_line.find("m", pos);

        if (end_pos != std::string::npos) {
            clean_line.erase(pos, end_pos - pos + 1);
        } 
        else {
            break;
        }
    }

    size_t visi_len = 0;

    for (size_t i = 0; i < clean_line.length();) {
        unsigned char c = clean_line[i];

        if (c < 0x80) i += 1;
        else if (c < 0xE0) i += 2;
        else if (c < 0xF0) i += 3;
        else i += 4;
        
        visi_len++;
    }

    size_t content_width = UI_WIDTH - 2;

    std::string balanced_line = input_line;
    if (visi_len < content_width) {
        balanced_line += std::string(content_width - visi_len, ' ');
    }

    return "│ " + balanced_line + " │";
}

/* --- MAIN HELPERS --- */
namespace infohelpers {
    static std::string cpu_brand() {

#if defined(_WIN32) || defined(_WIN64)
        HKEY hKey;
        char cpu_brand_windows[256] = {};
        DWORD bufSize = sizeof(cpu_brand_windows);

        if (RegOpenKeyExA(HKEY_LOCAL_MACHINE, R"(HARDWARE\DESCRIPTION\System\CentralProcessor\0)", 0, KEY_READ, &hKey) == ERROR_SUCCESS) {
            RegQueryValueExA(hKey, "ProcessorNameString", nullptr, nullptr, reinterpret_cast<LPBYTE>(cpu_brand_windows), &bufSize);
            RegCloseKey(hKey);
        }

        return std::string(cpu_brand_windows);
#elif defined(__APPLE__)
        char cpu_brand_macos[256] = {};
        size_t size = sizeof(cpu_brand_macos);

        sysctlbyname("machdep.cpu.brand_string", &cpu_brand_macos, &size, NULL, 0);
        return std::string(cpu_brand_macos);
#elif defined(__linux__)
        std::ifstream cpuinfo("/proc/cpuinfo");
        std::string line;

        while (std::getline(cpuinfo, line)) {
            if (line.find("model name") != std::string::npos) {
                size_t pos = line.find(':');
                if (pos != std::string::npos) {
                    std::string cpu_brand_linux = line.substr(pos + 1);

                    cpu_brand_linux.erase(0, cpu_brand_linux.find_first_not_of(" \t\r\n"));
                    cpu_brand_linux.erase(cpu_brand_linux.find_last_not_of(" \t\r\n") + 1);

                    return cpu_brand_linux;
                }
            }
        }

        return "Unknown CPU";
#else
        return "Unknown CPU";
#endif
    }

    static unsigned int physical_cpu_cores() {

#if defined(_WIN32) || defined(_WIN64)
        DWORD length = 0;

        GetLogicalProcessorInformationEx(RelationProcessorCore, nullptr, &length);

        if (GetLastError() != ERROR_INSUFFICIENT_BUFFER) return std::thread::hardware_concurrency();

        std::vector<BYTE> buffer(length);

        if (!GetLogicalProcessorInformationEx(RelationProcessorCore, reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(buffer.data()), &length)) {
            return std::thread::hardware_concurrency();
        }

        unsigned int physical_cores = 0;

        DWORD offset = 0;

        while (offset < length) {
            auto ptr = reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(buffer.data() + offset);

            if (ptr->Relationship == RelationProcessorCore) {
                physical_cores++;
            }

            offset += ptr->Size;
        }

        return physical_cores > 0 ? physical_cores : std::thread::hardware_concurrency();

#elif defined(__APPLE__) 
        int physical_cores = 0;
        size_t psize = sizeof(physical_cores);

        if (sysctlbyname("hw.physicalcpu", &physical_cores, &psize, nullptr, 0) == 0) {
            return static_cast<unsigned int>(physical_cores);
        }

        return std::thread::hardware_concurrency();

#elif defined(__linux__)
        std::ifstream cpuinfo("/proc/cpuinfo");
        std::string line;
        std::set<std::pair<int, int>> core_set; // (physical_id, core_id)

        int phys_id = -1, core_id = -1;

        while (std::getline(cpuinfo, line)) {
            if (line.rfind("physical id", 0) == 0) {
                size_t pos = line.find(':');
                if (pos != std::string::npos) phys_id = std::stoi(line.substr(pos + 1));
            }
            else if (line.rfind("core id", 0) == 0) {
                size_t pos = line.find(':');
                if (pos != std::string::npos) core_id = std::stoi(line.substr(pos + 1));
            }

            if (phys_id != -1 && core_id != -1) {
                core_set.insert({phys_id, core_id});

                phys_id = -1;
                core_id = -1;
            }
        }

        return !core_set.empty() ? static_cast<unsigned int>(core_set.size()) : std::thread::hardware_concurrency();

#else
        return std::thread::hardware_concurrency();
#endif
    }

    static unsigned int logical_cpu_cores() {
        return std::thread::hardware_concurrency();
    }

    static double cpu_load_percent() {

#if defined(_WIN32) || defined(_WIN64)
        static FILETIME prev_idle_win{}, prev_kernel_win{}, prev_user_win{};
        FILETIME idle_win, kernel_win, user_win;

        if (!GetSystemTimes(&idle_win, &kernel_win, &user_win)) {
            return 0.0;
        }

        auto ft_to_uint64 = [](const FILETIME& ft) {
            return (static_cast<uint64_t>(ft.dwHighDateTime) << 32) | ft.dwLowDateTime;
        };

        if (ft_to_uint64(prev_idle_win) == 0 && ft_to_uint64(prev_kernel_win) == 0 && ft_to_uint64(prev_user_win) == 0) {
            prev_idle_win = idle_win;
            prev_kernel_win = kernel_win;
            prev_user_win = user_win;
            return 0.0;
        }

        uint64_t idle_diff_win = ft_to_uint64(idle_win) - ft_to_uint64(prev_idle_win);
        uint64_t kernel_diff_win = ft_to_uint64(kernel_win) - ft_to_uint64(prev_kernel_win);
        uint64_t user_diff_win = ft_to_uint64(user_win) - ft_to_uint64(prev_user_win);

        prev_idle_win = idle_win;
        prev_kernel_win = kernel_win;
        prev_user_win = user_win;

        uint64_t total_cpu_win = kernel_diff_win + user_diff_win;

        if (total_cpu_win == 0) {
            return 0.0;
        }

        return (static_cast<double>(total_cpu_win - idle_diff_win) / total_cpu_win) * 100.0;

#elif defined(__APPLE__)
        static unsigned long long prev_user_mac = 0, prev_system_mac = 0, prev_idle_mac = 0, prev_nice_mac = 0;

        host_cpu_load_info_data_t cpuinfo_mac;
        mach_msg_type_number_t cpu_load_count = HOST_CPU_LOAD_INFO_COUNT;

        if (host_statistics(mach_host_self(), HOST_CPU_LOAD_INFO, reinterpret_cast<host_info_t>(&cpuinfo_mac), &cpu_load_count) == KERN_SUCCESS) {
            unsigned long long user_mac = cpuinfo_mac.cpu_ticks[CPU_STATE_USER]; // idx: 0
            unsigned long long system_mac = cpuinfo_mac.cpu_ticks[CPU_STATE_SYSTEM]; // idx: 1
            unsigned long long idle_mac = cpuinfo_mac.cpu_ticks[CPU_STATE_IDLE]; // idx: 2
            unsigned long long nice_mac = cpuinfo_mac.cpu_ticks[CPU_STATE_NICE]; // idx: 3

            if (prev_user_mac == 0 && prev_system_mac == 0 && prev_idle_mac == 0 && prev_nice_mac == 0) {
                prev_user_mac = user;
                prev_system_mac = system_mac;
                prev_idle_mac = idle_mac;
                prev_nice_mac = nice_mac;
                return 0.0;
            }

            unsigned long long user_diff_mac = user_mac - prev_user_mac;
            unsigned long long system_diff_mac = system_mac - prev_system_mac;
            unsigned long long idle_diff_mac = idle_mac - prev_idle_mac;
            unsigned long long nice_diff_mac = nice_mac - prev_nice_mac;

            prev_user_mac = user_mac;
            prev_system_mac = system_mac;
            prev_idle_mac = idle_mac;
            prev_nice_mac = nice_mac;

            unsigned long long total_cpu_mac = user_diff_mac + system_diff_mac + idle_diff_mac + nice_diff_mac;

            if (total_cpu_mac == 0) {
                return 0.0;
            }

            return (static_cast<double>(total_cpu_mac - idle_diff_mac) / total_cpu_mac) * 100.0;
        }

        return 0.0;

#elif defined(__linux__)
        static uint64_t prev_user_linux = 0, prev_nice_linux = 0, prev_system_linux = 0, prev_idle_linux = 0;

        std::ifstream file("/proc/stat");
        if (!file.is_open()) {
            return 0.0;
        }

        std::string cpu_label;
        uint64_t user_linux, nice_linux, system_linux, idle_linux;

        file >> cpu_label >> user_linux >> nice_linux >> system_linux >> idle_linux;

        if (prev_user_linux == 0 && prev_nice_linux == 0 && prev_system_linux == 0 && prev_idle_linux == 0) {
            prev_user_linux = user_linux;
            prev_nice_linux = nice_linux;
            prev_system_linux = system_linux;
            prev_idle_linux = idle_linux;
            return 0.0;
        }

        uint64_t user_diff_linux = user_linux - prev_user_linux;
        uint64_t nice_diff_linux = nice_linux - prev_nice_linux;
        uint64_t system_diff_linux = system_linux - prev_system_linux;
        uint64_t idle_diff_linux = idle_linux - prev_idle_linux;

        prev_user_linux = user_linux;
        prev_nice_linux = nice_linux;
        prev_system_linux = system_linux;
        prev_idle_linux = idle_linux;

        uint64_t total_cpu_linux = user_diff_linux + nice_diff_linux + system_diff_linux + idle_diff_linux;

        if (total_cpu_linux == 0) {
            return 0.0;
        }

        return (static_cast<double>(total_cpu_linux - idle_diff_linux) / total_cpu_linux) * 100.0;

#else
        return 0.0;
#endif
    }

    static uint64_t total_ram_b() {

#if defined(_WIN32) || defined(_WIN64)
        MEMORYSTATUSEX ram_status;
        ram_status.dwLength = sizeof(ram_status);

        if (GlobalMemoryStatusEx(&ram_status)) {
            return ram_status.ullTotalPhys;
        }

        return 0;
#elif defined(__APPLE__)
        int mib[2] = {CTL_HW, HW_MEMSIZE};
        int64_t size = 0;
        size_t len = sizeof(size);

        if (sysctl(mib, 2, &size, &len, nullptr, 0) == 0) {
            return static_cast<uint64_t>(size);
        }

        return 0;
#elif defined(__linux__)
        struct sysinfo ram_info;
        
        if (sysinfo(&ram_info) == 0) {
            return static_cast<uint64_t>(ram_info.totalram) * ram_info.mem_unit;
        }

        return 0;
#else
        return 0;
#endif
    }

    static uint64_t avail_ram_b() {

#if defined(_WIN32) || defined(_WIN64)
        MEMORYSTATUSEX ram_status;
        ram_status.dwLength = sizeof(ram_status);

        if (GlobalMemoryStatusEx(&ram_status)) {
            return ram_status.ullAvailPhys;
        }

        return 0;
#elif defined(__APPLE__)
        mach_msg_type_number_t ram_count = HOST_VM_INFO64_COUNT;
        vm_statistics64_data_t vm_stat;

        if (host_statistics64(mach_host_self(), HOST_VM_INFO64, (host_info64_t)&vm_stat, &ram_count) == KERN_SUCCESS) {
            uint64_t page_size = 4096;
            return (vm_stat.free_count + vm_stat.inactive_count) * page_size;
        }

        return 0;
#elif defined(__linux__)
        struct sysinfo ram_info;

        if (sysinfo(&ram_info) == 0) {
            return static_cast<uint64_t>(ram_info.freeram + ram_info.bufferram) * ram_info.mem_unit;
        }

        return 0;
#else
        return 0;
#endif
    }

    static double ram_usage_percent() {
        uint64_t total_ram = total_ram_b();
        uint64_t avail_ram = avail_ram_b();

        if (total_ram == 0) {
            return 0.0;
        }

        return (static_cast<double>(total_ram - avail_ram) / total_ram) * 100.0;
    }

    static std::vector<std::string> disk_partitions() {
        std::vector<std::string> partitions;

#if defined(_WIN32) || defined(_WIN64)
        DWORD mask = GetLogicalDrives();

        for (char i = 0; i < 26; ++i) {
            if (mask & (1 << i)) {
                std::string drive = std::string(1, 'A' + i) + ":\\";
                partitions.push_back(drive);
            }
        }
#else
        partitions.push_back("/");
#endif

        return partitions;
    }
}

static std::string size(double n_bytes) {
    bool use_binary = false;

#if defined(_WIN32) || defined(_WIN64)
    if (BIN_AUTO) use_binary = true;
#elif defined(__APPLE__)
    if (BIN_AUTO) use_binary = false;
#elif defined(__linux__)
    if (BIN_AUTO) use_binary = false;
#else
    if (BIN_AUTO) use_binary = false;
#endif
    if (!BIN_AUTO) use_binary = BIN_MANUAL;

    double factor = use_binary ? 1024.0 : 1000.0;
    const std::vector<std::string> units = {"", "K", "M", "G", "T", "P", "E" "Z"};

    for (const auto& unit : units) {
        if (n_bytes < factor) {
            std::string suffix = (unit.empty() || !use_binary) ? "B" : "iB";
            return std::format("{:.2f} {}{}", n_bytes, unit, suffix);
        }

        n_bytes /= factor;
    }

    return std::format("{:.2f} YB", n_bytes);
}

static void draw_header(const std::string& title, const std::string& version) {
    std::string version_str = std::format("v{}", VERSION);
    std::string header_text = version.empty() ? title : std::format("{} {}", title, version);

    size_t inn_width = UI_WIDTH - 2;
    
    std::string thick_horizontal_line = "";
    
    for (int i = 0; i < UI_WIDTH; ++i) {
        thick_horizontal_line += "─";
    }

    std::cout << "┌" << thick_horizontal_line << "┐\n";
    std::cout << std::format("│ {} │\n", center_text(header_text, inn_width));
    std::cout << std::format("│ {} │\n", center_text(version_str, inn_width));
    std::cout << "├" << thick_horizontal_line << "┤\n";
}

static void draw_footer() {
    std::string thick_horizontal_line = "";

    for (int i = 0; i < UI_WIDTH; ++i) {
        thick_horizontal_line += "─";
    }

    std::cout << "└" << thick_horizontal_line << "┘\n";
}

void display_specs() {
    std::cout << "\033[H" << std::flush;
    draw_header("SYSTEM DIAGNOSTICS & MONITOR", "");

    // OS Info
    std::string full_os = os_inf();
    std::string hostname = "Unknown";

#if defined(_WIN32) || defined(_WIN64)
    char hbuf[MAX_COMPUTERNAME_LENGTH + 1];
    DWORD hlen = sizeof(hbuf);
    if (GetComputerNameA(hbuf, &hlen)) hostname = hbuf;
#else
    char hbuf[256];
    if (gethostname(hbuf, sizeof(hbuf)) == 0) hostname = hbuf;
#endif

    std::cout << format_l(std::format("[SYS] OS: {}", full_os)) << "\n";
    std::cout << format_l(std::format("[SYS] Hostname: {}", hostname)) << "\n";

    std::string thick_horizontal_line = "";
    for (int i = 0; i < UI_WIDTH; ++i) {
        thick_horizontal_line += "─";
    }

    // CPU Info
    std::cout << "├" << thick_horizontal_line << "┤\n";
    std::string cpu_name = infohelpers::cpu_brand();

    size_t max_cpu_len = UI_WIDTH - 16;
    if (cpu_name.length() > max_cpu_len) cpu_name = cpu_name.substr(0, max_cpu_len);

    std::cout << format_l(std::format("[CPU] Model: {}", cpu_name)) << "\n";
    std::cout << format_l(std::format("[CPU] Cores: {} Physical | {} Logical", infohelpers::physical_cpu_cores(), infohelpers::logical_cpu_cores())) << "\n";

    double cpu_usage = infohelpers::cpu_load_percent();
    const char* cpu_bar_color = (cpu_usage >= 80.0) ? Colors::RED_BOLD : (cpu_usage >= 60.0 ? Colors::YELLOW_BOLD : Colors::WHITE_BOLD);
    int filled_length = static_cast<int>(std::round(BAR_LENGTH * cpu_usage / 100.0));

    std::string cpu_bar = "";
    for (int i = 0; i < filled_length; ++i) {
        cpu_bar += "█";
    }

    std::string empty_cpu_bar = "";
    for (int i = 0; i < (BAR_LENGTH - filled_length); ++i) {
        empty_cpu_bar += "░";
    }

    std::cout << format_l(std::format("[CPU] Load: [{}{}{}{}] {}{:.0f}%{}",
        cpu_bar_color, cpu_bar, Colors::RESET_ALL, empty_cpu_bar, cpu_bar_color, cpu_usage, Colors::RESET_ALL)) << "\n";
    
    // Memory Info
    std::cout << "├" << thick_horizontal_line << "┤\n";
    uint64_t total_svmem = infohelpers::total_ram_b();
    uint64_t avail_svmem = infohelpers::avail_ram_b();
    double svmem_percent = infohelpers::ram_usage_percent();

    std::cout << format_l(std::format("[MEM] Total: {} | Available: {}", size(total_svmem), size(avail_svmem))) << "\n";

    const char* ram_bar_color = (svmem_percent >= 80.0) ? Colors::RED_BOLD : (svmem_percent >= 60.0 ? Colors::YELLOW_BOLD : Colors::WHITE_BOLD);
    int ram_filled = static_cast<int>(std::round(BAR_LENGTH * svmem_percent / 100.0));
    
    std::string ram_bar = "";
    for (int i = 0; i < ram_filled; ++i) {
        ram_bar += "█";
    }

    std::string ram_empty = "";
    for (int i = 0; i < (BAR_LENGTH - ram_filled); ++i) {
        ram_empty += "░";
    }

    std::cout << format_l(std::format("[MEM] Usage: [{}{}{}{}] {}{:.1f}%{}",
        ram_bar_color, ram_bar, Colors::RESET_ALL, ram_empty, ram_bar_color, svmem_percent, Colors::RESET_ALL)) << "\n";

    // GPU Info
    std::cout << "├" << thick_horizontal_line << "┤\n";
    auto gpu_stats = get_gpu_stats();

    for (size_t idx = 0; idx < GPU_LIST.size(); ++idx) {
        double gpu_load = 0.0, vram_used = 0.0, vram_total = 0.0;

        if (idx < gpu_stats.size()) {
            std::tie(gpu_load, vram_used, vram_total) = gpu_stats[idx];
        }

        std::string vram_str = (vram_total > 0.0 && vram_total < 1.0) ?
            std::format("{:.0f} / {:0f} MB", vram_used * 1024.0, vram_total * 1024.0) :
            std::format("{:.2f} / {:.2f} GB", vram_used, vram_total);
            
        std::string stats = std::format("{:.0f} / 100% | {}", gpu_load, vram_str);
        std::string gpu_name = GPU_LIST[idx];

        size_t max_gpu_len = (UI_WIDTH - 2) - std::string(std::format("[GPU {}] ", idx)).length() - stats.length() - 1;

        if (gpu_name.length() > max_gpu_len) {
            gpu_name = gpu_name.substr(0, max_gpu_len);
        }

        std::string l_char = std::format("[GPU {}] {}", idx, gpu_name);

        size_t space_gap = (UI_WIDTH - 2) > (l_char.length() + stats.length()) ?
                           (UI_WIDTH - 2) - l_char.length() - stats.length() : 1;

        std::cout << format_l(std::format("{}{}{}", l_char, std::string(space_gap, ' '), stats)) << "\n";
    }

    // Network Info
    std::cout << "├" << thick_horizontal_line << "┤\n";
    
    static uint64_t prev_recv = 0;
    static uint64_t prev_sent = 0;

    uint64_t cur_recv = recv_bytes();
    uint64_t cur_sent = sent_bytes();

    if (prev_recv == 0 && prev_sent == 0) {
        prev_recv = cur_recv;
        prev_sent = cur_sent;
        return;
    }

    uint64_t dload_delta = cur_recv - prev_recv;
    uint64_t uload_delta = cur_sent - prev_sent;

    prev_recv = cur_recv;
    prev_sent = cur_sent;

    std::string dload_str = net_speed(static_cast<double>(dload_delta));
    std::string uload_str = net_speed(static_cast<double>(uload_delta));

    std::cout << format_l(std::format("[NET] Public IP: {}", PUB_IP)) << "\n";
    std::cout << format_l(std::format("[NET] Local IP: {}", pvt_ip())) << "\n";
    std::cout << format_l(std::format("[NET] Download: {} | Upload: {}", dload_str, uload_str)) << "\n";
    std::cout << format_l(std::format("[NET] Latency: {}", ping())) << "\n";
    
    // Disk Info
    std::cout << "├" << thick_horizontal_line << "┤\n";
    std::cout << format_l("[DSK] Mountpoint          Total           Used            Usage") << "\n";

    auto partitions = infohelpers::disk_partitions();

    for (const auto& path : partitions) {
        try {
            std::filesystem::space_info disk_space = std::filesystem::space(path);

            uint64_t disk_total = disk_space.capacity;
            uint64_t disk_used = disk_space.capacity - disk_space.available;

            double disk_percent = (disk_total > 0) ? (static_cast<double>(disk_used) / disk_total * 100.0) : 0.0;

            const char* disk_bar_color = (disk_percent >= 90.0) ? Colors::RED_BOLD : (disk_percent >= 80.0 ? Colors::YELLOW_BOLD : Colors::WHITE_BOLD);

            std::string percent_str = std::format("{}{:>3}%{}", disk_bar_color, static_cast<int>(disk_percent), Colors::RESET_ALL);

            std::string p_str = std::format("      ├─ {:<15}{:<14} {:<12}       {:>15}",
                path, size(disk_total), size(disk_used), percent_str);
            
            std::cout << format_l(p_str) << "\n";
        }
        catch (const std::exception& e) {
            r_logger.error(std::format("Couldn't display disk information for {}: {}", path, e.what()));
            continue;
        }
    }

    draw_footer();
}

int run(int argc, char* argv[]) {
    std::signal(SIGINT, sig_hand);
    std::signal(SIGTERM, sig_hand);

    bool is_debug = false;
    for (int i = 1; i < argc; ++i) {
        if (std::string(argv[i]) == "--debug") {
            is_debug = true;
            break;
        }
    }

    if (is_debug) {
        ini_log("DEBUG");
    }
    else {
        ini_log();
    }

#if defined(_WIN32) || defined(_WIN64)
    HANDLE hOut = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD dwMode = 0;

    if (hOut != INVALID_HANDLE_VALUE && GetConsoleMode(hOut, &dwMode)) {
        SetConsoleMode(hOut, dwMode | ENABLE_VIRTUAL_TERMINAL_PROCESSING);
    }
#endif

    // for dramatic effects
    if (is_debug) {
        r_logger.info("[!] Starting ...");

        r_logger.info("Initializing system diagnostics ...");

        r_logger.info("Starting network monitor ...");
        
        r_logger.info("Startup completed.");
    }

    PUB_IP = pub_ip();
    std::cout << std::format("Public IP: {}\n", PUB_IP);

    std::cout << "\033[H\033[?25l" << std::flush;

    while (global_keep_run) {
        display_specs();
        std::this_thread::sleep_for(std::chrono::seconds(1));
    }

    std::string exit_msg = "\n[!] Stopping ...\n";

    if (is_debug) {
        r_logger.info(exit_msg);
        r_logger.info(std::format("Process terminated. Exit code: {}.", 0));
    } 
    else {
        std::cout << exit_msg << std::flush;
        std::this_thread::sleep_for(std::chrono::milliseconds(800));
    }

    std::cout << "\033[?25h" << std::flush;

    return 0;
}