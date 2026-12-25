@echo off
setlocal

cd /d "%~dp0"

set "MODE=prompt"

if /i "%~1"=="--help" goto :help
if /i "%~1"=="-h" goto :help
if /i "%~1"=="/?" goto :help

if /i "%~1"=="--all" set "MODE=all"
if /i "%~1"=="-a" set "MODE=all"
if /i "%~1"=="--logs-only" set "MODE=logs"
if /i "%~1"=="-lo" set "MODE=logs"
if /i "%~1"=="--caches-only" set "MODE=caches"
if /i "%~1"=="-co" set "MODE=caches"

if not "%~1"=="" if "%MODE%"=="prompt" (
    echo Unknown option: %~1
    echo Use -h or --help for usage information.
    pause
    exit /b 1
)

set "CACHE_ERR=0"
set "LOG_ERR=0"

if "%MODE%"=="logs" goto :clear_logs

echo Cleaning caches inside `src/` and `config/`...

for %%t in ("src" "config") do (
    if exist "%%~t\" (
        pushd "%%~t"
        for /d /r %%d in (__pycache__) do (
            if exist "%%d" (
                call :delete_folder "%%d" "cache" CACHE_ERR
            )
        )
        popd
    )
)



if "%CACHE_ERR%"=="0" (
    echo Caches were deleted successfully.
) else (
    echo Caches cleanup finished with errors.
)
echo.

if "%MODE%"=="caches" goto :end
if "%MODE%"=="all" goto :clear_logs

:prompt_logs
set "REPLY="
set /p "REPLY=Do you want to clear logs too? (y/N): "
if /i "%REPLY%"=="Y" goto :clear_logs
if /i "%REPLY%"=="N" goto :end
goto :prompt_logs

:clear_logs
set "LOG_DIR=logs"
if exist "%LOG_DIR%\" (
    call :delete_folder "%LOG_DIR%" "logs" LOG_ERR
    if "%LOG_ERR%"=="0" (
        echo Logs were deleted successfully.
    ) else (
        echo Logs cleanup finished with errors.
    )
) else (
    echo No "%LOG_DIR%" folder found.
)

:end
pause
if "%CACHE_ERR%"=="1" exit /b 1
if "%LOG_ERR%"=="1" exit /b 1
exit /b 0

:help
echo Usage: %~nx0 [OPTION]
echo.
echo Cleans __pycache__ folders inside src/, with an option to remove logs/.
echo.
echo Options:
echo   -a,  --all           Clear both caches and logs without prompting
echo   -co, --caches-only   Clear caches only without prompting for logs
echo   -lo, --logs-only     Clear logs only, skipping cache cleanup
echo   -h,  --help          Display this help message and exit
exit /b 0

:delete_folder
set "TARGET=%~1"
set "TYPE=%~2"
set "ERR_VAR=%~3"
echo Removing: "%TARGET%"
rd /s /q "%TARGET%" 2>nul

if exist "%TARGET%" (
    echo Standard deletion failed partially for "%TARGET%", attempting fallback ...

    python -c "import shutil; shutil.rmtree(r'%TARGET%', ignore_errors=True)"

    if exist "%TARGET%" (
        echo [ERROR] Could not delete "%TARGET%". Please check for any processes utilizing %TYPE%.
        set "%ERR_VAR%=1"
    ) else (
        echo Fallback successfully removed "%TARGET%".
    )
)
exit /b
