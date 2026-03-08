"""
ZeroClaw CLI 管理工具主图编排（重构版）
AI Agent 是核心控制器，CLI 只是输入界面
外部循环由调用方控制
"""
from langgraph.graph import StateGraph, END
from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput
)
from graphs.nodes.cli_node import cli_node
from graphs.nodes.smart_agent_node import smart_agent_node


# 创建状态图
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# 添加节点
builder.add_node("cli", cli_node)
builder.add_node("smart_agent", smart_agent_node)

# 设置入口点
builder.set_entry_point("cli")

# 添加边：CLI → Smart Agent → END（无循环）
builder.add_edge("cli", "smart_agent")
builder.add_edge("smart_agent", END)

# 编译图
main_graph = builder.compile()
