// Copyright (c) 2026 tk-kh4i-dev. Licensed under the MIT License.

// The commented out lines are left as an option. 
// By default the debug console is disabled, you can un-comment the lines to enable console mode.
// Caution: Console mode is NOT tested.

#include <algorithm>
#include <chrono>
#include <exception>
#include <format>
#include <map>

// local modules
#include "debug_logger.hpp" // debug framework's header file

Logger r_logger;

class RotatingFileHandler : public Handler {
private:
    std::filesystem::path log_file;
    size_t maxBytes;
    int backupCount;

    LogLevel level{LogLevel::INFO};

    std::string format;
    std::ofstream file_stream;
    std::mutex mtx;

    void rotate() {
        if (!file_stream.is_open()) return;
        file_stream.close();

        for (int i = backupCount - 1; i >= 1; --i) {
            auto src = log_file.string() + "." + std::to_string(i);
            auto dst = log_file.string() + "." + std::to_string(i + 1);

            if (std::filesystem::exists(src)) {
                std::filesystem::rename(src, dst);
            }
        }

        if (std::filesystem::exists(log_file)) {
            std::filesystem::rename(log_file, log_file.string() + ".1");
        }

        file_stream.open(log_file, std::ios::out | std::ios::app);
    }

public:
    RotatingFileHandler(const std::string& filename, size_t maxB, int backupC)
        : log_file(filename), maxBytes(maxB), backupCount(backupC) {
        file_stream.open(log_file, std::ios::out | std::ios::app);
    }

    void setLevel(LogLevel lvl) override {
        level = lvl; 
    }

    void setFormatter(const std::string& fmt) override { 
        format = fmt; 
    }

    void log(LogLevel lvl, const std::string& msg) override {
        if (static_cast<int>(lvl) < static_cast<int>(level)) return;

        std::lock_guard<std::mutex> lock(mtx);

        if (std::filesystem::exists(log_file) && std::filesystem::file_size(log_file) >= maxBytes) {
            rotate();
        }

        auto now = std::chrono::system_clock::now();
        auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(now.time_since_epoch()) % 1000;
        
        std::string lvl_str;

        switch(lvl) {
            case LogLevel::DEBUG: lvl_str = "DEBUG"; break;
            case LogLevel::INFO: lvl_str = "INFO"; break;
            case LogLevel::WARNING: lvl_str = "WARNING"; break;
            case LogLevel::ERROR: lvl_str = "ERROR"; break;
            case LogLevel::CRITICAL: lvl_str = "CRITICAL"; break;
        }

        std::string log_entry = std::format("[{:%Y-%m-%d %H:%M:%S}.{:03d}] [{}] [main:0] [Thrd:Main] -> {}\n",
                                            now, ms.count(), lvl_str, msg);

        if (file_stream.is_open()) {
            file_stream << log_entry;
            file_stream.flush();
        }
    }
};

void Logger::addHandler(std::shared_ptr<Handler> h) {
    handlers.push_back(h);
}

void Logger::removeHandler(std::shared_ptr<Handler> h) {
    handlers.erase(std::remove(handlers.begin(), handlers.end(), h), handlers.end());
}

void Logger::log(LogLevel base_lvl, const std::string& msg) {
    for (auto& handler : handlers) {
        handler->log(base_lvl, msg);
    }
}

void Logger::log(int lvl, const std::string& msg) {
    log(static_cast<LogLevel>(lvl), msg);
}

void Logger::setLevel(LogLevel lvl) { 
    level = lvl; 
}


void Logger::debug(const std::string& msg) { 
    log(LogLevel::DEBUG, msg); 
}
void Logger::info(const std::string& msg) {
    log(LogLevel::INFO, msg); 
}
void Logger::warning(const std::string& msg) { 
    log(LogLevel::WARNING, msg); 
}
void Logger::error(const std::string& msg) { 
    log(LogLevel::ERROR, msg); 
}


void Logger::critical(const std::string& msg, const std::string& exc_info) {
    if (exc_info.empty()) {
        log(LogLevel::CRITICAL, msg);
    }
    else {
        log(LogLevel::CRITICAL, msg + "\n" + exc_info);
    }
}

void handle_unhandled_exception(const std::string& exc_type, const std::string& exc_value, const std::string& exc_trcebck) {
    r_logger.critical(
        "[!] CRITICAL ERROR OCCURED!",
        exc_type + ": " + exc_value + "\n" + exc_trcebck
    );
}

void ini_log(const std::string& level) {
    std::map<std::string, LogLevel> LEVELS = {
        {"DEBUG", LogLevel::DEBUG},
        {"INFO", LogLevel::INFO},
        {"WARNING", LogLevel::WARNING},
        {"ERROR", LogLevel::ERROR},
        {"CRITICAL", LogLevel::CRITICAL}
    };

    std::string upper_level = level;
    std::transform(upper_level.begin(), upper_level.end(), upper_level.begin(), ::toupper);

    LogLevel base_lvl = LEVELS.contains(upper_level) ? LEVELS[upper_level] : LogLevel::INFO;

    std::string f_format = "[%(asctime)s.%(msecs)03d] [%(levelname)s] [%(name)s:%(lineno)d] [Thrd:%(threadName)s] -> %(message)s";

    // c_format = logging.Formatter(
    //     fmt="[%(levelname)s] %(message)s"
    // )

    auto log_dir = std::filesystem::current_path() / "logs";
    std::filesystem::create_directories(log_dir);

    std::string log_file = (log_dir / "app_debug.log").string();

    auto f_handler = std::make_shared<RotatingFileHandler>(log_file, 80 * 1024 * 1024, 7);
    f_handler->setLevel(base_lvl);
    f_handler->setFormatter(f_format);

    // c_handler = logging.StreamHandler(sys.stdout)
    // c_handler.setLevel(base_lvl)
    // c_handler.setFormatter(c_format)

    r_logger.setLevel(base_lvl);

    r_logger.handlers.clear();

    r_logger.addHandler(f_handler);
    // r_logger.addHandler(c_handler);

    std::set_terminate([]() {
        try {
            std::rethrow_exception(std::current_exception());
        } 
        catch (const std::exception& e) {
            handle_unhandled_exception("std::exception", e.what(), "");
        } 
        catch (...) {
            handle_unhandled_exception("UnknownException", "An unknown error occurred", "");
        }
    });

    r_logger.log(base_lvl, std::format("Current level: {}. Usage: sys_info.exe (cmd/pwsh), if you want to enable debug mode, add the '--debug' flag after the execution command, anything more severe than 'INFO' will be logged automatically.", upper_level));
}