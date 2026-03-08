#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZeroClaw 智能助手 - 可执行启动脚本
直接运行此文件即可启动智能助手
"""
import sys
import os

# 添加项目路径到 Python 路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, os.path.join(SCRIPT_DIR, "src"))

try:
    from graphs.graph import main_graph
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保在项目根目录运行此脚本")
    print("或运行: python -m src.main")
    sys.exit(1)


def print_welcome():
    """打印欢迎信息"""
    print("""
╔════════════════════════════════════════════════════════════╗
║          ZeroClaw 智能助手 🦊                             ║
║                                                              ║
║  CLI 只是我的外衣，ZeroClaw 才是我的身体                    ║
║                                                              ║
║  你可以用自然语言告诉我你想要做什么                          ║
║                                                              ║
║  示例:                                                      ║
║  - \"帮我安装 ZeroClaw\"                                     ║
║  - \"查看系统状态\"                                          ║
║  - \"创建一个实例\"                                          ║
║  - \"启动网关\"                                              ║
║                                                              ║
║  输入 'exit' 或 'quit' 退出                                 ║
║                                                              ║
╚════════════════════════════════════════════════════════════╝
    """)


def main():
    """主函数"""
    print_welcome()
    
    print("=" * 60)
    print()
    
    while True:
        try:
            # 获取用户输入
            user_input = input("您: ").strip()
            
            # 空输入跳过
            if not user_input:
                continue
            
            # 检查退出命令
            if user_input.lower() in ["exit", "quit", "退出", "q"]:
                print()
                print("再见！👋")
                print()
                break
            
            # 调用智能助手
            result = main_graph.invoke({"command": user_input})
            
            # 显示结果
            print()
            print(f"助手: {result.get('response', '无法处理您的请求')}")
            print()
            print("=" * 60)
            print()
            
        except KeyboardInterrupt:
            print()
            print()
            print("再见！👋")
            print()
            break
        except Exception as e:
            print(f"错误: {e}")
            print()
            print("=" * 60)
            print()


if __name__ == "__main__":
    main()
