@echo off
REM ZeroClaw 依赖安装脚本 (Windows)

echo.
echo 🦊 ZeroClaw 智能助手 - 依赖安装
echo =================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 Python
    echo 请先安装 Python: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo ✅ Python 已安装
python --version
echo.

REM 检查 pip
pip --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 pip
    pause
    exit /b 1
)

echo ✅ pip 已安装
echo.

REM 升级 pip
echo 📦 升级 pip...
pip install --upgrade pip -q

REM 安装依赖
echo 📦 安装依赖...
pip install -q langgraph==0.2.61 langchain-core==0.3.37 pydantic==2.10.4 coze-coding-dev-sdk==1.0.0 jinja2==3.1.4

if errorlevel 1 (
    echo.
    echo ❌ 依赖安装失败
    echo 请检查网络连接或手动运行: pip install -r requirements.txt
    pause
    exit /b 1
)

echo.
echo ✅ 所有依赖安装完成！
echo.
echo 现在可以运行以下命令启动 ZeroClaw 智能助手:
echo   Windows: start.bat 或 python zeroclaw.py
echo.
pause
