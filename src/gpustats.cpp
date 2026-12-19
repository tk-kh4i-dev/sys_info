// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <format>
#include <fstream>
#include <memory>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>

#if defined(_WIN32) || defined(_WIN64)
#include <windows.h>
#include <dxgi.h>
#include <dxgi1_4.h>
#pragma comment(lib, "dxgi.lib")
#endif

// local modules
#include "classes.hpp" // helper classes header file
#include "debug_logger.hpp" // debug framework's header file
#include "gpustats.hpp"

namespace {
    std::string exec_cmd(const std::string& cmd) {
        std::array<char, 256> buffer;
        std::string result;
        
#if defined(_WIN32) || defined(_WIN64)
        std::unique_ptr<FILE, decltype(&_pclose)> pipe(_popen(cmd.c_str(), "r"), _pclose);
#else
        std::unique_ptr<FILE, decltype(&pclose)> pipe(popen(cmd.c_str(), "r"), pclose);
#endif

        if (!pipe) {
            return "";
        }

        while (fgets(buffer.data(), static_cast<int>(buffer.size()), pipe.get()) != nullptr) {
            result += buffer.data();
        }

        return result;
    }
}

/* Defines how to get the GPU name. */
std::vector<std::string> gpu_info() {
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

    try {
        if (sys_name == "Windows") {
            std::string cmd = "powershell -NoProfile -Command \"Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name\"";
            std::string output = exec_cmd(cmd);

            std::vector<std::string> gpu_names;
            std::stringstream ss(output);
            std::string line;

            while (std::getline(ss, line)) {
                line.erase(0, line.find_first_not_of(" \t\r\n"));
                line.erase(line.find_last_not_of(" \t\r\n") + 1);

                if (!line.empty()) {
                    gpu_names.push_back(line);
                }
            }

            return !gpu_names.empty() ? gpu_names : std::vector<std::string>{"Unknown"};
        }

        else if (sys_name == "Darwin") {
            std::string cmd = "system_profiler SPDisplaysDataType | grep 'Chipset Model'";
            std::string output = exec_cmd(cmd);

            std::vector<std::string> gpu_names;
            std::stringstream ss(output);
            std::string line;

            while (std::getline(ss, line)) {
                size_t pos = line.find("Chipset Model:");

                if (pos != std::string::npos) {
                    std::string value = line.substr(pos + 14);
                    value.erase(0, line.find_first_not_of(" \t\r\n"));
                    value.erase(line.find_last_not_of(" \t\r\n") + 1);
                    
                    if (!value.empty()) {
                        gpu_names.push_back(value);
                    }
                }
            }

            return !gpu_names.empty() ? gpu_names : std::vector<std::string>{"Unknown"};
        }
        
        else if (sys_name == "Linux") {
            std::string cmd = "lspci | grep -E 'VGA|3D'";
            std::string output = exec_cmd(cmd);

            std::vector<std::string> gpu_names;
            std::stringstream ss(output);
            std::string line;

            while (std::getline(ss, line)) {
                size_t pos = line.find("controller:");

                if (pos != std::string::npos) {
                    std::string value = line.substr(pos + 11);
                    value.erase(0, value.find_first_not_of(" \t\r\n"));
                    value.erase(value.find_last_not_of(" \t\r\n") + 1);

                    if (!value.empty()) {
                        gpu_names.push_back(value);
                    }
                }
            }

            return !gpu_names.empty() ? gpu_names : std::vector<std::string>{"Unknown"};
        }
    }
    catch (const std::exception& e) {
        r_logger.error(std::format("Failed to display GPU's info: {}", e.what()));
    }

    return {"Unknown"};
}

// Global variable definition for easier implementation downstream
std::vector<std::string> GPU_LIST = gpu_info();

/* Get VRAM usage using DXGI, Windows-only. */
std::vector<DxgiVramInfo> _dxgi_vram_usage() {
    std::vector<DxgiVramInfo> _gpu_vram_list;

#if defined(_WIN32) || defined(_WIN64)
    try {
        IDXGIFactory1* Factory = nullptr;

        if (FAILED(CreateDXGIFactory1(__uuidof(IDXGIFactory1), reinterpret_cast<void**>(&Factory))) || !Factory) {
            return _gpu_vram_list;
        }

        UINT adapter_idx = 0;
        IDXGIAdapter1* Adapter1 = nullptr;

        while (Factory->EnumAdapters1(adapter_idx, &Adapter1) != DXGI_ERROR_NOT_FOUND) {
            IDXGIAdapter3* Adapter3 = nullptr;
            HRESULT hr_qi = Adapter1->QueryInterface(__uuidof(IDXGIAdapter3), reinterpret_cast<void**>(&Adapter3));

            double used_gb = 0.0;
            double total_gb = 0.0;
            std::string gpu_name;

            if (SUCCEEDED(hr_qi) && Adapter3) {
                dxgic::DXGI_Adapter_Desc1 desc1{};

                DXGI_ADAPTER_DESC1 desc{};
                HRESULT hr_desc1 = Adapter1->GetDesc1(&desc);
                
                if (SUCCEEDED(hr_desc1)) { // translation layer
                    std::ranges::copy(desc.Description, desc1.Description);

                    desc1.VendorId = desc.VendorId;
                    desc1.DeviceId = desc.DeviceId;
                    desc1.SubSysId = desc.SubSysId;
                    desc1.Revision = desc.Revision;
                    desc1.DedicatedVideoMemory = desc.DedicatedVideoMemory;
                    desc1.DedicatedSystemMemory = desc.DedicatedSystemMemory;
                    desc1.SharedSystemMemory = desc.SharedSystemMemory;
                    
                    desc1.AdapterLuid._Data1 = desc.AdapterLuid.LowPart;
                    desc1.AdapterLuid._Data2 = static_cast<uint16_t>(desc.AdapterLuid.HighPart & 0xFFFF);
                    desc1.AdapterLuid._Data3 = static_cast<uint16_t>((desc.AdapterLuid.HighPart >> 16) & 0xFFFF);
                    std::ranges::fill(desc1.AdapterLuid._Data4, 0);

                    desc1.Flags = desc.Flags;

                    _gpu_vram_list.push_back({
                        gpu_name,
                        used_gb,
                        total_gb,
                        desc.AdapterLuid.LowPart,
                        desc.AdapterLuid.HighPart
                    });
                }

                dxgic::DXGI_QUERY_VMEM_INF memo_info_dedicated{};
                dxgic::DXGI_QUERY_VMEM_INF memo_info_shared{};

                uint64_t used_mem = 0;
                uint64_t total_allocated_mem = desc1.DedicatedVideoMemory;

                // dedicated video memory info
                DXGI_QUERY_VIDEO_MEMORY_INFO ms_vmem_local{};
                HRESULT hr_memo0 = Adapter3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &ms_vmem_local);
                if (SUCCEEDED(hr_memo0)) {
                    memo_info_dedicated.Budget = ms_vmem_local.Budget;
                    memo_info_dedicated.CurrentUsage = ms_vmem_local.CurrentUsage;

                    used_mem += memo_info_dedicated.CurrentUsage;
                }
                
                // shared system video memory info (from system RAM)
                DXGI_QUERY_VIDEO_MEMORY_INFO ms_vmem_nonlocal{};
                HRESULT hr_memo1 = Adapter3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_NON_LOCAL, &ms_vmem_nonlocal);
                if (SUCCEEDED(hr_memo1)) {
                    memo_info_shared.Budget = ms_vmem_nonlocal.Budget;
                    memo_info_shared.CurrentUsage = ms_vmem_nonlocal.CurrentUsage;

                    used_mem += memo_info_shared.CurrentUsage;
                }
                
                used_gb = static_cast<double>(used_mem) / (1024.0 * 1024.0 * 1024.0);

                if (SUCCEEDED(hr_desc1) && desc1.VendorId != 0x1414) {
                    char ch[128];
                    char DefChar = ' ';

                    WideCharToMultiByte(CP_ACP, 0, desc1.Description, -1, ch, 128, &DefChar, NULL);
                    gpu_name = std::string(ch);

                    // std::wstring w_desc1(desc1.Description);
                    // gpu_name = std::string(w_desc1.begin(), w_desc1.end());

                    double dedi_gb = static_cast<double>(desc1.DedicatedVideoMemory) / (1024.0 * 1024.0 * 1024.0);
                    double shar_gb = static_cast<double>(desc1.SharedSystemMemory) / (1024.0 * 1024.0 * 1024.0);

                    // display dedicated vram info for a dGPU, for iGPU, 
                    // dedicated + shared because those usually have <1.5 GB of "dedicated" vram
                    total_gb = (dedi_gb >= 1.5) ? dedi_gb : (dedi_gb + shar_gb);
                }

                Adapter3->Release();
            }

            Adapter1->Release();

            if (!gpu_name.empty()) {
                _gpu_vram_list.push_back({gpu_name, used_gb, total_gb});
            }

            adapter_idx++;
        }
        
        Factory->Release();
    }
    catch (const std::exception& e) {
        r_logger.error(std::format("Failed to query VRAM usage info via dxgi: {}", e.what()));
    }
#endif

    return _gpu_vram_list;
}

/* Finds and returns GPU loads, vram usage. */
std::vector<std::tuple<double, double, double>> get_gpu_stats() {
    std::vector<std::tuple<double, double, double>> infostat;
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
            auto vram_stats = _dxgi_vram_usage();

            for (size_t i = 0; i < GPU_LIST.size(); ++i) {
                // size_t display_idx = GPU_LIST.size() - 1 - i;

                double max_load = 0.0;
                double used_vram = 0.0;
                double total_vram = 0.0;

                std::string gpu_name = GPU_LIST[i];
                std::string gpu_name_lower = gpu_name;

                std::transform(gpu_name_lower.begin(), gpu_name_lower.end(), gpu_name_lower.begin(), ::tolower);

                auto match_dxgi = std::find_if(
                    vram_stats.begin(),
                    vram_stats.end(),
                    [&](const DxgiVramInfo& d) {
                        std::string d_name_lower = d.name;

                        std::transform(d_name_lower.begin(), d_name_lower.end(), d_name_lower.begin(), ::tolower);

                        return !d.name.empty() && (d_name_lower.find(gpu_name_lower) != std::string::npos || gpu_name_lower.find(d_name_lower) != std::string::npos);
                    }
                );

                // size_t r_hw_idx = i;
                std::string luid_filter = "";

                if (match_dxgi != vram_stats.end()) {
                    used_vram = match_dxgi->used;
                    total_vram = match_dxgi->total;

                    // r_hw_idx = std::distance(vram_stats.begin(), match_dxgi);
                    luid_filter = std::format("_luid_0x{:08x}_0x{:08x}_", match_dxgi->luid_high, match_dxgi->luid_low);
                }
                
                if (luid_filter.empty()) {
                    luid_filter = std::format("_phys_{}_", i);
                }

                // else if (!vram_stats.empty() && i < vram_stats.size()) {
                //     used_vram = vram_stats[i].used;
                //     total_vram = vram_stats[i].total;
                // }

                // size_t dyna_counter_idx = (GPU_LIST.size() - 1) - r_hw_idx;

                std::string cmd = std::format(
                    // "powershell -NoProfile -Command \"(Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples | Where-Object {{ $_.InstanceName -match '_phys_{}' }} | Measure-Object -Property CookedValue -Sum | Select-Object -ExpandProperty Sum\"",
                    "powershell -NoProfile -Command \"$val = ((Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples | Where-Object {{ $_.InstanceName -match '{}' -and $_.InstanceName -match '_engtype_3d' }} | Measure-Object -Property CookedValue -Max).Maximum; if ($val) {{ [math]::Round($val, 2) }} else {{ 0 }}\"", 
                    luid_filter
                );

                std::string load_output = exec_cmd(cmd);
                
                // This block is commented out 1st.
                if (!load_output.empty()) {
                    try {
                        load_output.erase(0, load_output.find_first_not_of(" \t\r\n"));
                        load_output.erase(load_output.find_last_not_of(" \t\r\n") + 1);

                        if (!load_output.empty()) {
                            max_load = std::stod(load_output);

                            if (max_load > 100.0) {
                                max_load = 100.0;
                            }
                        }
                    } 
                    catch (...) { max_load = 0.0; }
                }

                infostat.push_back({max_load, used_vram, total_vram});
            }
        }
        catch (const std::exception& e) {
            r_logger.error(std::format("Failed to retrieve GPU statistic info for Windows system: {}", e.what()));
        }
    }

    else if (sys_name == "Darwin") {
        try {
            // macOS unified system memory stats
            double total_vram_macos = 0.0;
            try {
                std::string mem_output = exec_cmd("sysctl -n hw.memsize");

                mem_output.erase(0, mem_output.find_first_not_of(" \t\r\n"));
                mem_output.erase(mem_output.find_last_not_of(" \t\r\n") + 1);
                
                if (!mem_output.empty()) {
                    uint64_t total_mem_macos = std::stoull(mem_output);
                    total_vram_macos = static_cast<double>(total_mem_macos) / (1024.0 * 1024.0 * 1024.0);
                }
            }
            catch (...) {}
            
            double gpu_load_macos = 0.0;
            try {
                std::string output = exec_cmd("ioreg -r -d 1 -c IOAccelerator");
                std::stringstream ss(output);
                std::string line;

                while (std::getline(ss, line)) {
                    if (line.find("Device Utilization %") != std::string::npos) {
                        size_t pos = line.find('=');
                        
                        if (pos != std::string::npos) {
                            std::string value = line.substr(pos + 1);

                            value.erase(0, value.find_first_not_of(" \t\r\n"));
                            value.erase(value.find_last_not_of(" \t\r\n") + 1);

                            gpu_load_macos = std::stod(value);
                            break;
                        }
                    }
                }
            }
            catch (...) {}

            double used_vram_macos = 0.0;
            try {
                std::string vm_stat_output = exec_cmd("vm_stat");
                std::stringstream ss(vm_stat_output);
                std::string line;

                uint64_t active_pages = 0;
                uint64_t wired_pages = 0;

                while (std::getline(ss, line)) {
                    if (line.find("Pages active:") != std::string::npos) {
                        size_t pos = line.find(':');
                        std::string value = line.substr(pos + 1);

                        value.erase(std::remove(value.begin(), value.end(), '.'), value.end());
                        active_pages = std::stoull(value);
                    }
                    else if (line.find("Pages wired down:") != std::string::npos) {
                        size_t pos = line.find(':');
                        std::string value = line.substr(pos + 1);
                        
                        value.erase(std::remove(value.begin(), value.end(), '.'), value.end());
                        wired_pages = std::stoull(value);
                    }
                }

                uint64_t page_size = 4096;
                uint64_t used_mem_macos = (active_pages + wired_pages) * page_size;

                used_vram_macos = static_cast<double>(used_mem_macos) / (1024.0 * 1024.0 * 1024.0);
            }
            catch (...) {}

            infostat.push_back({gpu_load_macos, used_vram_macos, total_vram_macos});
        }
        catch (const std::exception& e) {
            r_logger.error(std::format("Failed to retrieve GPU statistic info for MacOS: {}", e.what()));
        }  
    }

    else if (sys_name == "Linux") {
        try {
            // for NVIDIA GPUs
            bool _nvidia = false;

            if (std::system("which nvidia-smi > /dev/null 2>&1") == 0) {
                try {
                    std::string output = exec_cmd("nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits");
                    std::stringstream ss(output);
                    std::string line;

                    while (std::getline(ss, line)) {
                        std::stringstream line_ss(line);
                        std::string part0, part1, part2;

                        if (std::getline(line_ss, part0, ',') && std::getline(line_ss, part1, ',') && std::getline(line_ss, part2, ',')) {
                            double gpu_load_nvidia_linux = std::stod(part0);
                            double used_vram_nvidia_linux = std::stod(part1) / 1024.0;
                            double total_vram_nvidia_linux = std::stod(part2) / 1024.0;

                            infostat.push_back({gpu_load_nvidia_linux, used_vram_nvidia_linux, total_vram_nvidia_linux});

                            _nvidia = true;
                        }
                    }
                }
                catch (...) {}
            }

            // for Intel/AMD GPUs
            if (!_nvidia) {
                std::string drm_dir = "/sys/class/drm";

                double gpu_load_intelamd_linux = 0.0;
                double used_vram_intelamd_linux = 0.0;
                double total_vram_intelamd_linux = 0.0;

                if (std::filesystem::exists(drm_dir)) {
                    for (const auto& entry : std::filesystem::directory_iterator(drm_dir)) {
                        std::string filename = entry.path().filename().string();

                        if (filename.starts_with("card") && filename.find('-') == std::string::npos) {
                            auto device_dir = entry.path() / "device";

                            auto gpu_load_linux_file = device_dir / "gpu_busy_percent";
                            if (std::filesystem::exists(gpu_load_linux_file)) {
                                try {
                                    std::ifstream f(gpu_load_linux_file);

                                    if (f.is_open()) {
                                        f >> gpu_load_intelamd_linux;
                                    }
                                }
                                catch (...) {}
                            }

                            auto total_vram_linux_file = device_dir / "mem_info_vram_total";
                            auto used_vram_linux_file = device_dir / "mem_info_vram_used";

                            if (std::filesystem::exists(total_vram_linux_file) && std::filesystem::exists(used_vram_linux_file)) {
                                try {
                                    uint64_t r_total = 0, r_used = 0;

                                    std::ifstream f1(total_vram_linux_file);
                                    if (f1.is_open()) {
                                        f1 >> r_total;
                                    }

                                    std::ifstream f2(used_vram_linux_file);
                                    if (f2.is_open()) {
                                        f2 >> r_used;
                                    }

                                    total_vram_intelamd_linux = static_cast<double>(r_total) / (1024.0 * 1024.0 * 1024.0);
                                    used_vram_intelamd_linux = static_cast<double>(r_used) / (1024.0 * 1024.0 * 1024.0);
                                }
                                catch (...) {}
                            }
                        }
                    }
                }

                infostat.push_back({gpu_load_intelamd_linux, used_vram_intelamd_linux, total_vram_intelamd_linux});
            }
        }
        catch (const std::exception& e) {
            r_logger.error(std::format("Failed to retrieve GPU statistic info for Linux system: {}", e.what()));
        }
    }

    // when everything else failed, fallback to zeros for display so things don't break
    while (infostat.size() < GPU_LIST.size()) {
        infostat.push_back({0, 0.0, 0.0});
    }

    return infostat; // fallback return
}