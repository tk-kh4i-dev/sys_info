// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#pragma once

#include <string>

// local modules
#include "debug_logger.hpp" // debug framework's header file

constexpr bool USE_BITS_NET_SPEED = true; // option to either measure and display network speed in bytes or bits per second

constexpr std::string_view DEFAULT_API = "api.ipify.org";

constexpr std::string_view DEFAULT_HOST = "8.8.8.8"; // ipv4 default
constexpr std::string_view DEFAULT_HOST_V6 = "2001:4860:4860::8888"; // ipv6 default

constexpr std::string_view DEFAULT_PORT = "80";
const int DEFAULT_PORT_INT = 80;

constexpr bool IPV6 = false; // toggle to either use ipv4 or ipv6, currently ipv6 is not working so keep it like this

/* Send a ping to a server to get the latency value. */
std::string ping();

/* Finds the private ip of the system it is executed on. */
std::string pvt_ip();

/* Finds the public ip of the system it is executed on. */
std::string pub_ip();

/* Format the network speed measurement logic. */
std::string net_speed(double b_delta);

/* Measures and returns incoming network traffic info (will be defined later in the main script). */
uint64_t recv_bytes();

/* Measures and returns outgoing network traffic info (will be defined later in the main script). */
uint64_t sent_bytes();