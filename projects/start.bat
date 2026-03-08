@echo off
REM ZeroClaw 智能助手启动脚本 (Windows)

echo.
echo 🦊 ZeroClaw 智能助手
echo ==================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 Python
    echo 请先安装 Python: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查依赖
echo 📦 检查依赖...
python -c "import langgraph" >nul 2>&1
if errorlevel 1 (
    echo ⚠️  检测到依赖未安装
    echo 正在安装依赖...
    pip install -q langgraph langchain-core pydantic coze-coding-dev-sdk jinja2 >nul 2>&1
    if errorlevel 1 (
        echo ❌ 依赖安装失败
        echo 请手动运行: pip install -r requirements.txt
        pause
        exit /b 1
    )
    echo ✅ 依赖安装完成
) else (
    echo ✅ 依赖已就绪
)

echo.
echo 💬 智能助手启动中...
echo 提示: 输入 'exit' 或 'quit' 退出
echo.

REM 运行智能助手
set PYTHONPATH=%CD%;%CD%\src
python -c "from graphs.graph import main_graph; import sys; print('欢迎使用 ZeroClaw 智能助手！🦊'); print('CLI 只是我的外衣，ZeroClaw 才是我的身体'); print('你可以用自然语言告诉我你想要做什么'); print('例如:'); print('  - \"帮我安装 ZeroClaw\"'); print('  - \"查看系统状态\"'); print('  - \"创建一个实例\"'); print('  - \"启动网关\"'); print(''); print('=' * 50); print(''); [print(f'助手: {main_graph.invoke({\"command\": input(\\\"您: \\\").strip()}).get(\\\"response\\\", \\\"无法处理您的请求\\\")}'); print(''); print('=' * 50); print('') if x.strip() not in ['exit', 'quit', '退出', 'q'] else (print(''); print('再见！👋'); sys.exit(0)) for x in iter(input, '')]"
