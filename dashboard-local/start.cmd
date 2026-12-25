@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 python，请先安装 Python 3.10+ 并加入 PATH。
  pause
  exit /b 1
)

echo [1/2] 完整性检查...
python -I -B server.py --check
if errorlevel 1 (
  echo.
  echo [错误] 完整性检查未通过，原因见上方 FAIL 行。
  pause
  exit /b 1
)

echo [2/2] 启动工作台 http://127.0.0.1:18762 ...
python -I -B server.py --open
if errorlevel 1 (
  echo.
  echo [错误] 工作台异常退出，原因见上方输出（常见：端口 18762 被占用）。
  pause
  exit /b 1
)
endlocal