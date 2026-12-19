// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#include "classes.hpp"

dxgic::GUID::GUID(const std::string& guid_str) {
    std::string hex;
    hex.reserve(32);

    for (char c : guid_str) {
        if (c != '-' && c != '{' && c != '}') {
            hex.push_back(c);
        }
    }

    if (hex.size() >= 32) {
        _Data1 = static_cast<uint32_t>(std::stoul(hex.substr(0, 8), nullptr, 16));
        _Data2 = static_cast<uint16_t>(std::stoul(hex.substr(8, 4), nullptr, 16));
        _Data3 = static_cast<uint16_t>(std::stoul(hex.substr(12, 4), nullptr, 16));

        for (int i = 0; i < 8; ++i) {
            _Data4[i] = static_cast<uint8_t>(std::stoul(hex.substr(16 + i * 2, 2), nullptr, 16));
        }
    }
}