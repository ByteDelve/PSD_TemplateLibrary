@echo off
chcp 65001 >nul
title PSD 全量模板工作台
cd /d "%~dp0"

echo ============================================
echo   PSD 全量模板工作台
echo   模板目录: %~dp0PSD
echo   导出目录: %~dp0exports
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 python，请先安装 Python 3.10+
  pause
  exit /b 1
)

echo 正在启动本地服务 http://127.0.0.1:8901/ ...
start "" http://127.0.0.1:8901/
python psd_server.py --port 8901
pause