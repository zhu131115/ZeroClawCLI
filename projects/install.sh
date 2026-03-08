#!/bin/bash
# ZeroClaw 依赖安装脚本

set -e

echo "🦊 ZeroClaw 智能助手 - 依赖安装"
echo "================================="
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 Python 3"
    exit 1
fi

echo "✅ Python 3 已安装: $(python3 --version)"
echo ""

# 检查 pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ 错误: 未找到 pip3"
    exit 1
fi

echo "✅ pip3 已安装"
echo ""

# 升级 pip
echo "📦 升级 pip..."
pip3 install --upgrade pip -q

# 安装依赖
echo "📦 安装依赖..."
pip3 install -q \
    langgraph==0.2.61 \
    langchain-core==0.3.37 \
    pydantic==2.10.4 \
    coze-coding-dev-sdk==1.0.0 \
    jinja2==3.1.4 \
    || {
        echo "❌ 依赖安装失败"
        exit 1
    }

echo ""
echo "✅ 所有依赖安装完成！"
echo ""
echo "现在可以运行以下命令启动 ZeroClaw 智能助手:"
echo "  Linux/macOS: ./start.sh 或 python3 zeroclaw.py"
echo "  Windows:    start.bat"
echo ""
