@echo off
chcp 65001 >nul
title Filzra 本地模板工作台
cd /d "%~dp0"
echo 正在启动本地服务 http://127.0.0.1:8899/studio.html
start "" http://127.0.0.1:8899/studio.html
python -m http.server 8899 --bind 127.0.0.1