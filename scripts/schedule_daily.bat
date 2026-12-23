@echo off
rem Creates the Windows scheduled task: the pipeline runs every day at 20:00.
rem To remove it: schtasks /Delete /TN "DWH couffin"
schtasks /Create /TN "DWH couffin" /TR "\"%~dp0run_pipeline.bat\"" /SC DAILY /ST 20:00 /F
