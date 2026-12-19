// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdio>
#include <format>
#include <memory>
#include <regex>
#include <string>
#include <vector>

#if defined(_WIN32) || defined(_WIN64)
#include <winsock2.h>
#include <windows.h>
#include <netioapi.h>
#include <ws2tcpip.h>
#pragma comment(lib, "iphlapi.lib")
#pragma comment(lib, "ws2_32.lib")
#elif defined(__APPLE__) || defined(__linux__)
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <netdb.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

// local modules
#include "debug_logger.hpp" // debug framework's header file
#include "netstats.hpp" // network logic header file

const std::string NETFAIL = "127.0.0.1 (Offline)";
const std::string NETFAIL_V6 = "::1 (Offline)";
const std::string NETOFF = "Disconnected";

const double FACTOR = 1000.0;

namespace nethelp {
    // make sure Winsock is initialized on Windows systems.
    void winsock_init() {
#if defined(_WIN32) || defined(_WIN64)
        static bool initialized = false;

        if (!initialized) {
            WSADATA wsaData;
            WSAStartup(MAKEWORD(2, 2), &wsaData);
            initialized = true;
        }
#endif
    }

    // help to close sockets
    void close_socket_fd(int fd) {
#if defined(_WIN32) || defined(_WIN64)
        closesocket(fd);
#else
        close(fd);
#endif
    }
}

/* Send a ping to a server to get the latency value. */
std::string ping() {
    std::string system;
#if defined(_WIN32) || defined(_WIN64)
    system = "Windows";
#elif defined(__APPLE__)
    system = "Darwin";
#elif defined(__linux__)
    system = "Linux";
#else
    system = "Unknown";
#endif

    // You can choose your own DNS server by replacing "8.8.8.8", 
    // but Google/Cloudflare or other large providers are recommended 
    // for better stability and data/signal integrity.
    std::string target_host = DEFAULT_HOST.data(); // ipv4 dns server ip
    std::string target_host_v6 = DEFAULT_HOST_V6.data(); // ipv6 dns server ip

    bool ipv6 = IPV6;

    std::string cmd;

    // Applies if the system use IPV6 instead of IPV4.
    if (system == "Windows") {
        cmd = ipv6 ? "ping -6 -n 1 -w 1000 " + target_host_v6
                   : "ping -n 1 -w 1000 " + target_host;
    }

    else if (system == "Darwin") {
        cmd = ipv6 ? "ping6 -c 1 -W 1000 " + target_host_v6
                   : "ping -c 1 -W 1000 " + target_host;
    }

    else if (system == "Linux") {
        cmd = ipv6 ? "ping6 -c 1 -W 1 " + target_host_v6
                   : "ping -c 1 -W 1 " + target_host;
    }
    
    else {
        return NETOFF;
    }

    try {
        std::array<char, 256> buffer;
        std::string result;

#if defined(_WIN32) || defined(_WIN64)
        std::unique_ptr<FILE, decltype(&_pclose)> pipe(_popen(cmd.c_str(), "r"), _pclose);
#else
        std::unique_ptr<FILE, decltype(&pclose)> pipe(popen(cmd.c_str(), "r"), pclose);
#endif
        
        if (!pipe) {
            return NETOFF;
        }

        while (fgets(buffer.data(), static_cast<int>(buffer.size()), pipe.get()) != nullptr) {
            result += buffer.data();
        }

        std::transform(result.begin(), result.end(), result.begin(), ::tolower);

        std::regex match_regex(R"((?:time[=<]\s*)?(\d+(?:\.\d+)?)\s*ms)");
        std::smatch match;

        if (std::regex_search(result, match, match_regex)) {
            return match[1].str() + " ms";
        }

        // if packet loss is 100% even with 3 ping tries then fallback to offline state
        if (result.find("timed out") != std::string::npos ||
            result.find("100% packet loss") != std::string::npos ||
            result.find("unreachable") != std::string::npos) {
            return NETOFF;
        }
    }
    catch (const std::exception& e) {
        r_logger.warning(std::format("Failed to process ping latency: {}", e.what()));
        return NETOFF;
    }

    return NETOFF;
}

/* Finds the private ip of the system it is executed on. */
std::string pvt_ip() {
    nethelp::winsock_init(); // initialize winsock

    try {
        // find the local system's private ip by open a socket
        int domain = IPV6 ? AF_INET6 : AF_INET;
        
        if (IPV6) {
            int s = static_cast<int>(socket(AF_INET6, SOCK_DGRAM, 0));
            if (s < 0) {
                throw std::runtime_error("Failed to create socket");
            }

            sockaddr_in6 loop_addr6{};
            loop_addr6.sin6_family = AF_INET6;
            loop_addr6.sin6_port = htons(DEFAULT_PORT_INT);

            inet_pton(AF_INET6, DEFAULT_HOST_V6.data(), &loop_addr6.sin6_addr);

            if (connect(s, reinterpret_cast<sockaddr*>(&loop_addr6), sizeof(loop_addr6)) < 0) {
                nethelp::close_socket_fd(s);
                throw std::runtime_error("Failure connecting to IPV6 target host");
            }

            sockaddr_in6 name6{};
            socklen_t namelen = sizeof(name6);

            if (getsockname(s, reinterpret_cast<sockaddr*>(&name6), &namelen) < 0) {
                nethelp::close_socket_fd(s);
                throw std::runtime_error("Failed to get IPV4 socket name");
            }

            char buffer[INET6_ADDRSTRLEN]{};
            inet_ntop(AF_INET6, &name6.sin6_addr, buffer, sizeof(buffer));

            nethelp::close_socket_fd(s);
            return std::string(buffer);
        }
        else {
            int s = static_cast<int>(socket(AF_INET, SOCK_DGRAM, 0));
            if (s < 0) {
                throw std::runtime_error("Failed to create socket");
            }

            sockaddr_in loop_addr{};
            loop_addr.sin_family = AF_INET;
            loop_addr.sin_port = htons(DEFAULT_PORT_INT); // open socket on port 80
            
            // obviously you can swap 8.8.8.8 for your DNS server of choice that's able to return your IP, 
            // but 8.8.8.8 is default here
            inet_pton(AF_INET, DEFAULT_HOST.data(), &loop_addr.sin_addr);

            if (connect(s, reinterpret_cast<sockaddr*>(&loop_addr), sizeof(loop_addr)) < 0) {
                nethelp::close_socket_fd(s);
                throw std::runtime_error("Failure connecting to target host");
            }

            sockaddr_in name{};
            socklen_t namelen = sizeof(name);

            if (getsockname(s, reinterpret_cast<sockaddr*>(&name), &namelen) < 0) {
                nethelp::close_socket_fd(s);
                throw std::runtime_error("Failed to get socket name");
            }

            char buffer[INET_ADDRSTRLEN]{};
            inet_ntop(AF_INET, &name.sin_addr, buffer, sizeof(buffer));

            nethelp::close_socket_fd(s);
            return std::string(buffer);
        }
    }
    catch (const std::exception& e) {
        r_logger.warning(std::format("Failed to resolve IP (private): {}", e.what()));
        return NETFAIL;
    }
}

/* Finds the public ip of the system it is executed on. */
std::string pub_ip() {
    // if opening a socket to google via port 80 in pvt_ip failed then there is a network issue,
    // then fallback to offline state
    if (pvt_ip() == NETFAIL) {
        return NETFAIL;
    }

    nethelp::winsock_init(); // initialize winsock

    try {
        int s = static_cast<int>(socket(AF_INET, SOCK_STREAM, 0));

        if (s < 0) {
            throw std::runtime_error("Failed to create socket.");
        }

        struct addrinfo hints{}, *res = nullptr;
        hints.ai_family = AF_INET;
        hints.ai_socktype = SOCK_STREAM;

        if (getaddrinfo(DEFAULT_API.data(), DEFAULT_PORT.data(), &hints, &res) != 0 || !res) {
            if (res) freeaddrinfo(res);
            nethelp::close_socket_fd(s);
            throw std::runtime_error("Failed to resolve URL");
        }

        if (connect(s, res->ai_addr, static_cast<int>(res->ai_addrlen)) < 0) {
            freeaddrinfo(res);
            nethelp::close_socket_fd(s);
            throw std::runtime_error("HTTP connection failed");
        }

        freeaddrinfo(res);

        std::string request = "GET / HTTP/1.1\r\nHost: api.ipify.org\r\nUser-Agent: C++20 Client\r\nConnection: close\r\n\r\n";
        send(s, request.c_str(), static_cast<int>(request.length()), 0);

        std::string response;
        char buffer[512];
        int bytes = 0;

        while ((bytes = recv(s, buffer, sizeof(buffer) - 1, 0)) > 0) {
            buffer[bytes] = '\0';
            response += buffer;
        }

        nethelp::close_socket_fd(s);

        size_t body_pos = response.find("\r\n\r\n");
        if (body_pos != std::string::npos) {
            std::string ip = response.substr(body_pos + 4);
            ip.erase(ip.find_last_not_of(" \n\r\t") + 1);
            return ip;
        }

        throw std::runtime_error("Invalid HTTP response format");
    }
    catch (const std::exception& e) {
        r_logger.warning(std::format("Failed to resolve public IP: {}", e.what()));
        return "Unknown (an error has occured)";
    }
}

/* Format the internet speed measurement logic. */
std::string net_speed(double b_delta) {
    double speed = 0.0;
    std::vector<std::string> units;

    if (USE_BITS_NET_SPEED) { // bits per second logic
        speed = b_delta * 8.0;
        units = {"bps", "Kbps", "Mbps", "Gbps", "Tbps", "Pbps", "Ebps"};
    }
    else { // bytes per second logic
        speed = b_delta;
        units = {"B/s", "KB/s", "MB/s", "GB/s", "TB/s", "PB/s", "EB/s"};
    }

    double factor = FACTOR; // factor is 1000.0 by default
    std::string unit = units.back();

    for (const auto& u : units) {
        if (speed < factor || u == units.back()) {
            unit = u;
            break;
        }

        speed /= factor;
    }

    return std::format("{:.1f} {}", speed, unit);
}

/* Get info about total network bytes received */
uint64_t recv_bytes() {
    uint64_t total_recv_bytes = 0;

#if defined(_WIN32) || defined(_WIN64)
    PMIB_IF_TABLE2 pIfTable_recv = nullptr;

    if (GetIfTable2(&pIfTable_recv) == NO_ERROR) {
        for (ULONG i = 0; i < pIfTable_recv->NumEntries; i++) {
            if (pIfTable_recv->Table[i].Type != IF_TYPE_SOFTWARE_LOOPBACK && pIfTable_recv->Table[i].OperStatus == IfOperStatusUp) {
                total_recv_bytes += pIfTable_recv->Table[i].InOctets;
            }
        }

        FreeMibTable(pIfTable_recv);
    }

#elif defined(__APPLE__)
    struct ifaddrs* mac_interfaces_recv = nullptr;
    
    if (getifaddrs(&mac_interfaces_recv) == 0) {
        for (ifaddrs* ifa_recv = mac_interfaces_recv; ifa_recv != nullptr; ifa_recv = ifa_recv->ifa_next) {
            if (ifa_recv->ifa_addr != nullptr && ifa_recv->ifa_addr->sa_family == AF_LINK) {
                if ((ifa_recv->ifa_flags & IFF_LOOPBACK) == 0 && (ifa_recv->ifa_flags & IFF_UP) != 0) {
                    auto* data = reinterpret_cast<struct if_data*>(ifa_recv->ifa_data);

                    if (data != nullptr) {
                        total_recv_bytes += data->ifi_ibytes; // Incoming bytes count
                    }
                }
            }
        }
        
        freeifaddrs(mac_interfaces_recv);
    }

#elif defined(__linux__)
    std::ifstream file("/proc/net/dev");

    if (file.is_open()) {
        std::string line;
        std::getline(file, line); // Skip headers
        std::getline(file, line);

        while (std::getline(file, line)) {
            std::stringstream ss(line);
            std::string interface_n; // interface's name
            
            ss >> interface_n;

            if (interface_n.find("lo:") != std::string::npos) {
                continue;
            }

            uint64_t r_bytes_recv_linux;
            
            if (ss >> r_bytes_recv_linux) {
                total_recv_bytes += r_bytes_recv_linux;
            }
        }
    }
#endif

    return total_recv_bytes;
} 

/* Get info about total network bytes sent */
uint64_t sent_bytes() {
    uint64_t total_sent_bytes = 0;

#if defined(_WIN32) || defined(_WIN64)
    PMIB_IF_TABLE2 pIfTable_sent = nullptr;

    if (GetIfTable2(&pIfTable_sent) == NO_ERROR) {
        for (ULONG i = 0; i < pIfTable_sent->NumEntries; i++) {
            if (pIfTable_sent->Table[i].Type != IF_TYPE_SOFTWARE_LOOPBACK && pIfTable_sent->Table[i].OperStatus == IfOperStatusUp) {
                total_sent_bytes += pIfTable_sent->Table[i].OutOctets;
            }
        }

        FreeMibTable(pIfTable_sent);
    }

#elif defined(__APPLE__)
    struct ifaddrs* mac_interfaces_sent = nullptr;

    if (getifaddrs(&mac_interfaces_sent) == 0) {
        for (ifaddrs* ifa_sent = mac_interfaces_sent; ifa_sent != nullptr; ifa_sent = ifa_sent->ifa_next) {
            if ((ifa_sent->ifa_flags & IFF_LOOPBACK) == 0 && (ifa_sent->ifa_flags & IFF_UP) != 0) {
                auto* data = reinterpret_cast<struct if_data*>(ifa_sent->ifa_data);

                if (data != nullptr) {
                    total_sent_bytes += data->ifi_obytes;
                }
            }
        }

        freeifaddrs(mac_interfaces_sent);
    }

#elif defined(__linux__)
    std::ifstream file("/proc/net/dev");

    if (file.is_open()) {
        std::string line;
        std::getline(file, line); // Skip headers
        std::getline(file, line);

        while (std::getline(file, line)) {
            std::stringstream ss(line);
            std::string interface_n; // interface's name

            ss >> interface_n;

            if (interface_n.find("lo:") != std::string::npos) {
                continue;
            }

            uint64_t r_bytes_sent_linux, r_packets_linux, r_errs_linux, r_drop_linux, r_fifo_linux, r_frame_linux, r_compressed_linux, r_multicast_linux;
            uint64_t t_bytes_linux;

            if (ss >> r_bytes_sent_linux >> r_packets_linux >> r_errs_linux >> r_drop_linux >> r_fifo_linux >> r_frame_linux >> r_compressed_linux >> r_multicast_linux >> t_bytes_linux) {
                total_sent_bytes += t_bytes_linux; // Outgoing/transmitted bytes
            }
        }
    }
#endif
    
    return total_sent_bytes;
}