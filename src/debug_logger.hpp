// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

#pragma once

#include <string>
#include <vector>
#include <memory>
#include <filesystem>
#include <iostream>
#include <fstream>
#include <mutex>

#if defined(_WIN32) || defined(_WIN64)
#undef ERROR
#endif

constexpr const char* version = "1.3.1";

enum class LogLevel {
    DEBUG = 10,
    INFO = 20,
    WARNING = 30,
    ERROR = 40,
    CRITICAL = 50
};

struct Handler {
    virtual ~Handler() = default;
    virtual void setLevel(LogLevel lvl) = 0;
    virtual void setFormatter(const std::string& fmt) = 0;
    virtual void log(LogLevel lvl, const std::string& msg) = 0;
};

class Logger {
    public:
        LogLevel level{LogLevel::INFO};
        std::vector<std::shared_ptr<Handler>> handlers;

        void setLevel(LogLevel lvl);
        void addHandler(std::shared_ptr<Handler> h);
        void removeHandler(std::shared_ptr<Handler> h);
        void log(LogLevel base_lvl, const std::string& msg);
        void log(int lvl, const std::string& msg);
        void critical(const std::string& msg, const std::string& exc_info = "");
        void debug(const std::string& msg);
        void info(const std::string& msg);
        void warning(const std::string& msg);
        void error(const std::string& msg);
};

extern Logger r_logger;

void handle_unhandled_exception(const std::string& exc_type = "", 
                                const std::string& exc_value = "", 
                                const std::string& exc_trcebck = "");

void ini_log(const std::string& level = "INFO");