@echo off
cd /d "%~dp0"
py -3 host.py
if errorlevel 1 pause
