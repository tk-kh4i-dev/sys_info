// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#pragma once

#include <cstddef>
#include <cstdint>
#include <cwchar>
#include <string>

// get vram info helper classes - for windows-only
namespace dxgic {
    /* Defines how to get a GPU's GUID. */
    struct GUID {
        uint32_t _Data1{};
        uint16_t _Data2{};
        uint16_t _Data3{};
        uint8_t _Data4[8]{};

        GUID() = default;
        GUID(const std::string& guid_str);
    };

    /* Get the description of the GPU adapter using DXGI. */
    struct DXGI_Adapter_Desc1 {
        wchar_t Description[128]{};
        uint32_t VendorId{};
        uint32_t DeviceId{};
        uint32_t SubSysId{};
        uint32_t Revision{};
        size_t DedicatedVideoMemory{};
        size_t DedicatedSystemMemory{};
        size_t SharedSystemMemory{};
        GUID AdapterLuid{};
        uint32_t Flags{};
    };

    /* Query memory (VRAM) info. */
    struct DXGI_QUERY_VMEM_INF {
        uint64_t Budget{};
        uint64_t CurrentUsage{};
        uint64_t AvailableForReservation{};
        uint64_t CurrentReservation{};
    };
}