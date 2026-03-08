"""
CLI 界面节点（重构版）
纯输入界面，不进行路由，只收集用户输入
"""
import os
import logging
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import CLIInput, CLIOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def display_welcome() -> str:
    """显示欢迎信息"""
    return """
╔════════════════════════════════════════════════════════════╗
║          ZeroClaw 智能助手                                  ║
║                                                              ║
║  CLI 只是我的外衣，ZeroClaw 才是我的身体 🦊                 ║
║                                                              ║
║  我是一个智能助手，可以直接理解你的自然语言指令              ║
║                                                              ║
║  你可以问我：                                               ║
║  - \"帮我安装 ZeroClaw\"                                     ║
║  - \"创建一个实例\"                                          ║
║  - \"查看系统状态\"                                          ║
║  - \"启动网关\"                                              ║
║  - \"执行命令 ls -la\"                                       ║
║                                                              ║
║  输入 'exit' 或 'quit' 退出                                 ║
║                                                              ║
╚════════════════════════════════════════════════════════════╝
"""


def cli_node(
    state: CLIInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> CLIOutput:
    """
    title: CLI 输入界面
    desc: 纯输入界面，收集用户输入
    """
    ctx = runtime.context
    
    logger.info(f"CLI 节点: 命令='{state.command}'")
    
    menu_display = ""
    message = ""
    
    if not state.command or state.command == "":
        # 显示欢迎信息
        menu_display = display_welcome()
        message = "请输入您的指令..."
    else:
        # 直接传递用户输入给 Smart Agent
        message = "正在处理您的指令..."
    
    return CLIOutput(
        success=True,
        menu_display=menu_display,
        action="smart_agent",  # 总是路由到 Smart Agent
        parameters={"user_input": state.command},
        message=message
    )
