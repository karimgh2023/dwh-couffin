@echo off
rem Whole pipeline: database, incremental ETL, dashboards.
rem Every run is added to output\pipeline.log. Docker Desktop must be running.
setlocal
cd /d "%~dp0.."
if not exist output mkdir output
set "PY=%USERPROFILE%\venvs\dwh\Scripts\python.exe"

call :pipeline >> "output\pipeline.log" 2>&1
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" (echo Pipeline OK) else (echo Pipeline FAILED, see output\pipeline.log)
exit /b %RESULT%

:pipeline
echo.
echo ===== %DATE% %TIME%
docker compose up -d --wait
if errorlevel 1 (
    echo FAILED: the database did not start. Is Docker Desktop running?
    exit /b 1
)
"%PY%" -m etl.run
if errorlevel 1 (
    echo FAILED: ETL
    exit /b 1
)
"%PY%" -m dashboard.run
if errorlevel 1 (
    echo FAILED: dashboards
    exit /b 1
)
echo SUCCESS
exit /b 0
