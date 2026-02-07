@echo off
REM NYC Congestion Pricing Audit Pipeline - Easy Runner
REM This batch file uses the correct Python 3.13 installation

echo ================================================================================
echo NYC CONGESTION PRICING AUDIT PIPELINE
echo ================================================================================
echo.

REM Set the Python path
set PYTHON=C:\Users\5530\AppData\Local\Microsoft\WindowsApps\python3.13.exe

echo Using Python: %PYTHON%
echo.

REM Check if we should run test or full pipeline
if "%1"=="test" (
    echo Running TEST pipeline...
    echo.
    %PYTHON% test_pipeline.py
) else if "%1"=="dashboard" (
    echo Launching Streamlit dashboard...
    echo.
    %PYTHON% -m streamlit run src\dashboard.py
) else if "%1"=="content" (
    echo Generating public content...
    echo.
    %PYTHON% src\content_generator.py
) else (
    echo Running FULL pipeline...
    echo WARNING: This will download data and may take 1-2 hours!
    echo.
    echo Press Ctrl+C to cancel, or
    pause
    echo.
    %PYTHON% pipeline.py
)

echo.
echo ================================================================================
echo Done!
echo ================================================================================
pause
