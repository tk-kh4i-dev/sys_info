// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#pragma once

#include <string>
#include <tuple>
#include <vector>

// local modules
#include "classes.hpp" // helper classes header file
#include "debug_logger.hpp" // debug framework's header file

struct DxgiVramInfo {
    std::string name;

    double used{0.0};
    double total{0.0};
    uint32_t luid_low;
    long luid_high;
};

/* Defines how to get the GPU name. */
std::vector<std::string> gpu_info();

/* Global variable for easier implementation downstream */
extern std::vector<std::string> GPU_LIST;

/* Get VRAM usage using DXGI, Windows-only. */
std::vector<DxgiVramInfo> _dxgi_vram_usage();

/* Finds and returns GPU loads, vram usage. */
std::vector<std::tuple<double, double, double>> get_gpu_stats();