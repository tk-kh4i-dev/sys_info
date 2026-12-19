#!/bin/bash

echo "Checking for residuals in temp folder ..."
if [ -n "$(find temp/* -maxdepth 1 -mindepth 1 -print -quit)" ]; then
    echo "Folder is not empty. Executing removal..."
    rm -rf temp/*
else
    echo "Folder is already empty. Skipping ..."
fi

echo "Compiling utility from source code ..."

g++ -std=c++20 -static -static-libgcc -static-libstdc++ run.cpp src/classes.cpp src/debug_logger.cpp src/gpustats.cpp src/netstats.cpp src/os_info.cpp src/sys_info.cpp -o sys_info.exe -lws2_32 -liphlpapi -ldxgi

if [ $? -eq 0 ]; then
    echo "Compilation completed successfully."
else
    echo "Compilation failed! Please check the errors above."
    exit 1
fi