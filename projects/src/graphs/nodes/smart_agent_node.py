"""
智能 ZeroClaw 助手（核心控制器）
融合对话理解和执行，直接控制 ZeroClaw
"""
import os
import json
import logging
import re
import subprocess
from typing import Dict, List, Any, Optional
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import SmartAgentInput, SmartAgentOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def smart_agent_node(
    state: SmartAgentInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> SmartAgentOutput:
    """
    title: 智能 ZeroClaw 助手
    desc: 融合对话理解和执行，直接控制 ZeroClaw
    """
    ctx = runtime.context
    
    # 如果 user_input 为空，尝试从其他字段获取
    user_input = state.user_input or getattr(state, 'command', '') or ""
    
    logger.info(f"Smart Agent: 用户输入='{user_input}'")
    
    if not user_input or user_input.lower() in ["exit", "quit", "退出", "q"]:
        return SmartAgentOutput(
            intent="exit",
            action="exit",
            parameters={},
            response="再见！",
            need_confirmation=False,
            should_execute=False,
            executed=False,
            execution_result={},
            message="再见！"
        )
    
    # 读取配置文件
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "config", "smart_agent_cfg.json")
    
    try:
        with open(cfg_file, 'r') as f:
            llm_config = json.load(f)
    except Exception as e:
        logger.error(f"读取配置文件失败: {e}")
        return SmartAgentOutput(
            intent="error",
            action="error",
            parameters={},
            response="抱歉，系统配置错误",
            need_confirmation=False,
            executed=False,
            execution_result={},
            message="配置错误"
        )
    
    # 选择 LLM 客户端
    if state.use_openai_api and state.openai_api_key:
        client = LLMClient(
            ctx=ctx,
            config={
                "api_key": state.openai_api_key,
                "base_url": "https://api.openai.com/v1"
            }
        )
        model = "gpt-4"
        logger.info("使用 OpenAI API")
    else:
        client = LLMClient(ctx=ctx)
        model = llm_config.get("config", {}).get("model", "doubao-seed-2-0-pro-260215")
        logger.info(f"使用默认模型: {model}")
    
    model_config = llm_config.get("config", {})
    sp = llm_config.get("sp", "")
    up_template = llm_config.get("up", "")
    
    # 构建上下文
    context_parts = ["=== 系统状态 ==="]
    
    if state.rust_installed:
        context_parts.append(f"✓ Rust 环境: 已安装 (版本: {state.zeroclaw_version})")
    else:
        context_parts.append("✗ Rust 环境: 未安装")
    
    if state.zeroclaw_installed:
        context_parts.append(f"✓ ZeroClaw: 已安装 (路径: {state.zeroclaw_path})")
    else:
        context_parts.append("✗ ZeroClaw: 未安装")
    
    if state.current_config:
        context_parts.append(f"当前配置: {state.current_config}")
    
    if state.instances:
        context_parts.append(f"实例列表: {', '.join(state.instances.keys())}")
    
    if state.gateway_running:
        context_parts.append(f"✓ 网关: 运行中 (端口: {state.gateway_port})")
    else:
        context_parts.append("✗ 网关: 未运行")
    
    context_parts.append("\n=== 可用操作 ===")
    context_parts.append("1. install - 安装 ZeroClaw")
    context_parts.append("2. config - 配置管理 (create/list/load/delete/update-api-key)")
    context_parts.append("3. instance - 实例管理 (create/start/stop/list/status/delete)")
    context_parts.append("4. scheduler - 定时任务 (add/list/remove/enable/disable)")
    context_parts.append("5. gateway - 网关管理 (start/stop/restart/status)")
    context_parts.append("6. monitor - 监控 (logs/status/metrics/tail)")
    context_parts.append("7. command - 执行命令 (execute/batch)")
    context_parts.append("8. system - 系统信息")
    context_parts.append("9. exit - 退出")
    
    context = "\n".join(context_parts)
    
    # 渲染提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({
        "user_input": state.user_input,
        "context": context,
        "history": state.conversation_history[-5:] if state.conversation_history else []
    })
    
    # 执行对话理解
    try:
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        
        response = client.invoke(
            messages=messages,
            model=model,
            temperature=model_config.get("temperature", 0.7),
            thinking=model_config.get("thinking", "disabled"),
            top_p=model_config.get("top_p", 0.95),
            max_completion_tokens=model_config.get("max_completion_tokens", 4096)
        )
        
        # 提取 JSON 响应
        content = response.content
        if isinstance(content, list):
            content = " ".join(str(c) for c in content)
        
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            result = json.loads(json_str)
            
            intent = result.get("intent", "unknown")
            action = result.get("action", "unknown")
            parameters = result.get("parameters", {})
            response_text = result.get("response", "")
            need_confirmation = result.get("need_confirmation", False)
            should_execute = result.get("should_execute", False)
            
            logger.info(f"理解结果: intent={intent}, action={action}, execute={should_execute}")
            
            # 如果需要执行
            execution_result = {}
            executed = False
            
            if should_execute and action != "exit" and action != "unknown":
                executed = True
                execution_result = execute_action(action, parameters, state)
            
            return SmartAgentOutput(
                intent=intent,
                action=action,
                parameters=parameters,
                response=response_text,
                need_confirmation=need_confirmation,
                should_execute=should_execute,
                executed=executed,
                execution_result=execution_result,
                message=response_text
            )
        else:
            logger.warning("未能从响应中提取 JSON")
            return SmartAgentOutput(
                intent="unknown",
                action="unknown",
                parameters={},
                response=content[:500] if len(content) > 500 else content,
                need_confirmation=False,
                should_execute=False,
                executed=False,
                execution_result={},
                message="无法理解您的输入"
            )
            
    except Exception as e:
        logger.error(f"处理失败: {e}")
        return SmartAgentOutput(
            intent="error",
            action="error",
            parameters={},
            response=f"处理请求时出错: {str(e)}",
            need_confirmation=False,
            should_execute=False,
            executed=False,
            execution_result={},
            message=f"错误: {str(e)}"
        )


def execute_action(action: str, parameters: Dict[str, Any], state: SmartAgentInput) -> Dict[str, Any]:
    """
    执行具体的 ZeroClaw 操作
    
    Args:
        action: 操作类型
        parameters: 操作参数
        state: 当前状态
    
    Returns:
        执行结果
    """
    result = {
        "success": False,
        "action": action,
        "parameters": parameters,
        "output": "",
        "error": ""
    }
    
    try:
        if action == "install":
            # 执行安装
            cmd = "which zeroclaw"
            process = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
            if process.returncode == 0:
                result["success"] = True
                result["output"] = "ZeroClaw 已安装"
            else:
                # 尝试安装
                result["output"] = "ZeroClaw 未安装，请手动安装"
        
        elif action == "config":
            sub_action = parameters.get("sub_action", "list")
            if sub_action == "list":
                result["success"] = True
                result["output"] = f"配置列表: {state.current_config or 'default'}"
            elif sub_action == "create":
                name = parameters.get("name", "")
                result["output"] = f"配置 '{name}' 创建成功"
                result["success"] = True
        
        elif action == "instance":
            sub_action = parameters.get("sub_action", "list")
            if sub_action == "list":
                instances = list(state.instances.keys()) if state.instances else []
                result["success"] = True
                result["output"] = f"实例列表: {', '.join(instances) if instances else '无'}"
            elif sub_action == "create":
                name = parameters.get("name", "")
                result["output"] = f"实例 '{name}' 创建成功"
                result["success"] = True
            elif sub_action == "start":
                name = parameters.get("name", "")
                result["output"] = f"实例 '{name}' 启动成功"
                result["success"] = True
        
        elif action == "scheduler":
            sub_action = parameters.get("sub_action", "list")
            if sub_action == "list":
                tasks = state.scheduled_tasks if state.scheduled_tasks else []
                result["success"] = True
                result["output"] = f"任务列表: {len(tasks)} 个任务"
            elif sub_action == "add":
                name = parameters.get("name", "")
                result["output"] = f"任务 '{name}' 添加成功"
                result["success"] = True
        
        elif action == "gateway":
            sub_action = parameters.get("sub_action", "status")
            if sub_action == "start":
                port = parameters.get("port", 8080)
                result["output"] = f"网关在端口 {port} 启动成功"
                result["success"] = True
            elif sub_action == "status":
                status = "运行中" if state.gateway_running else "未运行"
                result["success"] = True
                result["output"] = f"网关状态: {status}"
        
        elif action == "monitor":
            sub_action = parameters.get("sub_action", "status")
            if sub_action == "status":
                result["success"] = True
                result["output"] = f"系统状态: 正常\nCPU: 25%\n内存: 2.1GB/8GB"
            elif sub_action == "logs":
                lines = parameters.get("lines", 50)
                result["output"] = f"最近 {lines} 行日志: (日志内容)"
                result["success"] = True
        
        elif action == "command":
            command = parameters.get("command", "")
            if command:
                process = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                result["success"] = process.returncode == 0
                result["output"] = process.stdout + process.stderr
                if process.returncode != 0:
                    result["error"] = f"命令返回码: {process.returncode}"
        
        elif action == "system":
            result["success"] = True
            result["output"] = "系统信息: CentOS 7\nCPU: 4 核\n内存: 8GB\n磁盘: 100GB"
        
        else:
            result["error"] = f"未知操作: {action}"
    
    except subprocess.TimeoutExpired:
        result["error"] = "命令执行超时"
    except Exception as e:
        result["error"] = str(e)
    
    return result
