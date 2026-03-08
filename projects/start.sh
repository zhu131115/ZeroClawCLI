#!/bin/bash
# ZeroClaw 智能助手启动脚本 (Linux/macOS)

set -e

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 Python 3"
    echo "请先安装 Python 3: https://www.python.org/downloads/"
    exit 1
fi

echo "🦊 ZeroClaw 智能助手"
echo "=================="
echo ""

# 检查依赖
echo "📦 检查依赖..."
if ! python3 -c "import langgraph" &> /dev/null; then
    echo "⚠️  检测到依赖未安装"
    echo "正在安装依赖..."
    pip3 install -q langgraph langchain-core pydantic coze-coding-dev-sdk jinja2 || {
        echo "❌ 依赖安装失败"
        echo "请手动运行: pip3 install -r requirements.txt"
        exit 1
    }
    echo "✅ 依赖安装完成"
else
    echo "✅ 依赖已就绪"
fi

echo ""
echo "💬 智能助手启动中..."
echo "提示: 输入 'exit' 或 'quit' 退出"
echo ""

# 运行智能助手
export PYTHONPATH="${SCRIPT_DIR}:${SCRIPT_DIR}/src"
python3 -c "
from graphs.graph import main_graph

print('欢迎使用 ZeroClaw 智能助手！🦊')
print('CLI 只是我的外衣，ZeroClaw 才是我的身体')
print('你可以用自然语言告诉我你想要做什么')
print('例如:')
print('  - \"帮我安装 ZeroClaw\"')
print('  - \"查看系统状态\"')
print('  - \"创建一个实例\"')
print('  - \"启动网关\"')
print('')
print('=' * 50)
print('')

while True:
    try:
        user_input = input('您: ').strip()
        
        if not user_input:
            continue
            
        if user_input.lower() in ['exit', 'quit', '退出', 'q']:
            print('')
            print('再见！👋')
            break
        
        result = main_graph.invoke({'command': user_input})
        print('')
        print(f'助手: {result.get(\"response\", \"无法处理您的请求\")}')
        print('')
        print('=' * 50)
        print('')
        
    except KeyboardInterrupt:
        print('')
        print('')
        print('再见！👋')
        break
    except Exception as e:
        print(f'错误: {e}')
        print('')
"
