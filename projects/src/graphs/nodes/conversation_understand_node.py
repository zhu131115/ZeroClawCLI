"""
对话理解节点
使用 LLM 理解用户的自然语言输入，决定如何响应用户
"""
import os
import json
import logging
import re
from typing import Dict, List, Any
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import ConversationInput, ConversationOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def conversation_understand_node(
    state: ConversationInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ConversationOutput:
    """
    title: 对话理解
    desc: 使用 LLM 理解用户自然语言输入，决定如何响应
    """
    ctx = runtime.context
    
    logger.info(f"对话理解节点: 用户输入='{state.user_input}'")
    
    # 读取配置文件
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "config", "conversation_agent_cfg.json")
    
    try:
        with open(cfg_file, 'r') as f:
            llm_config = json.load(f)
    except Exception as e:
        logger.error(f"读取配置文件失败: {e}")
        return ConversationOutput(
            intent="unknown",
            action="unknown",
            parameters={},
            response="抱歉，我无法理解您的输入。请重试或使用菜单选项。",
            need_confirmation=False
        )
    
    # 检查是否配置了自定义 API
    if state.use_openai_api and state.openai_api_key:
        # 使用用户的 OpenAI API
        client = LLMClient(
            ctx=ctx,
            config={
                "api_key": state.openai_api_key,
                "base_url": "https://api.openai.com/v1"
            }
        )
        logger.info("使用用户的 OpenAI API")
    else:
        # 使用默认的豆包模型
        client = LLMClient(ctx=ctx)
        logger.info("使用默认模型")
    
    model_config = llm_config.get("config", {})
    sp = llm_config.get("sp", "")
    up_template = llm_config.get("up", "")
    
    # 构建上下文
    context_parts = []
    
    # 添加系统状态
    if state.rust_installed:
        context_parts.append(f"- Rust 环境: 已安装 (版本: {state.zeroclaw_version})")
    else:
        context_parts.append("- Rust 环境: 未安装")
    
    if state.zeroclaw_installed:
        context_parts.append(f"- ZeroClaw: 已安装 (路径: {state.zeroclaw_path})")
    else:
        context_parts.append("- ZeroClaw: 未安装")
    
    # 添加配置信息
    if state.current_config:
        context_parts.append(f"- 当前配置: {state.current_config}")
    
    # 添加实例信息
    if state.instances:
        instance_names = list(state.instances.keys())
        context_parts.append(f"- 实例列表: {', '.join(instance_names[:5])}")
    
    context = "\n".join(context_parts) if context_parts else "系统状态未知"
    
    # 渲染提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({
        "user_input": state.user_input,
        "context": context
    })
    
    try:
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        
        # 选择模型
        if state.use_openai_api:
            model = "gpt-4"  # 使用 OpenAI 模型
        else:
            model = model_config.get("model", "doubao-seed-2-0-pro-260215")
        
        response = client.invoke(
            messages=messages,
            model=model,
            temperature=model_config.get("temperature", 0.7),
            thinking=model_config.get("thinking", "disabled"),
            top_p=model_config.get("top_p", 0.95),
            max_completion_tokens=model_config.get("max_completion_tokens", 4096)
        )
        
        # 提取 JSON
        content = response.content
        if isinstance(content, list):
            content = " ".join(str(c) for c in content)
        
        # 提取 JSON 部分
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            result = json.loads(json_str)
            
            intent = result.get("intent", "unknown")
            action = result.get("action", "unknown")
            parameters = result.get("parameters", {})
            response_text = result.get("response", "")
            need_confirmation = result.get("need_confirmation", False)
            next_steps = result.get("next_steps", "")
            
            logger.info(f"对话理解成功: intent={intent}, action={action}")
            
            return ConversationOutput(
                intent=intent,
                action=action,
                parameters=parameters,
                response=response_text,
                need_confirmation=need_confirmation,
                next_steps=next_steps
            )
        else:
            logger.warning("未能从响应中提取 JSON")
            return ConversationOutput(
                intent="unknown",
                action="unknown",
                parameters={},
                response=content[:500] if len(content) > 500 else content,
                need_confirmation=False
            )
            
    except Exception as e:
        logger.error(f"对话理解失败: {e}")
        return ConversationOutput(
            intent="error",
            action="error",
            parameters={},
            response=f"抱歉，处理您的请求时出错: {str(e)}",
            need_confirmation=False
        )
