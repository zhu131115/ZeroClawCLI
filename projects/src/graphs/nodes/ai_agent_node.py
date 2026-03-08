"""
AI Agent 节点
提供智能规划、执行和测试能力，让 ZeroClaw 能够自主完成任务
"""
import os
import json
import logging
import re
from typing import Dict, List, Any, Optional
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import AgentInput, AgentOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Agent 配置
AGENT_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "data", "ai_agent")
TASKS_FILE = os.path.join(AGENT_DIR, "tasks.json")


def ensure_dirs() -> None:
    """确保目录存在"""
    os.makedirs(AGENT_DIR, exist_ok=True)


def load_tasks() -> List[Dict[str, Any]]:
    """加载任务历史"""
    ensure_dirs()
    
    if os.path.exists(TASKS_FILE):
        try:
            with open(TASKS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载任务历史失败: {e}")
    
    return []


def save_tasks(tasks: List[Dict[str, Any]]) -> bool:
    """保存任务历史"""
    ensure_dirs()
    
    try:
        with open(TASKS_FILE, "w") as f:
            json.dump(tasks, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"保存任务历史失败: {e}")
        return False


def plan_task(goal: str, context: str) -> List[Dict[str, Any]]:
    """
    使用 LLM 规划任务步骤
    
    Args:
        goal: 用户目标
        context: 上下文信息（可用工具、系统状态等）
    
    Returns:
        步骤列表 [{"step": 1, "action": "...", "description": "..."}]
    """
    ctx = Context()
    client = LLMClient(ctx=ctx)
    
    # 读取配置文件
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "config", "ai_agent_plan_cfg.json")
    
    try:
        with open(cfg_file, 'r') as f:
            llm_config = json.load(f)
    except Exception as e:
        logger.error(f"读取配置文件失败: {e}")
        return []
    
    config = llm_config.get("config", {})
    sp = llm_config.get("sp", "")
    up_template = llm_config.get("up", "")
    
    # 渲染提示词模板
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({
        "goal": goal,
        "context": context
    })
    
    try:
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        
        response = client.invoke(
            messages=messages,
            model=config.get("model", "doubao-seed-2-0-pro-260215"),
            temperature=config.get("temperature", 0.3),
            thinking=config.get("thinking", "disabled"),
            top_p=config.get("top_p", 0.95),
            max_completion_tokens=config.get("max_completion_tokens", 4096)
        )
        
        # 提取JSON
        content = response.content
        if isinstance(content, list):
            # 可能是 multimodal 响应
            content = " ".join(str(c) for c in content)
        
        # 提取JSON部分
        json_match = re.search(r'\[.*\]', content, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            steps = json.loads(json_str)
            logger.info(f"规划成功，共 {len(steps)} 个步骤")
            return steps
        else:
            logger.warning("未能从响应中提取JSON，尝试直接解析")
            steps = json.loads(content)
            return steps
            
    except Exception as e:
        logger.error(f"任务规划失败: {e}")
        return []


def execute_step(step: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行单个步骤
    
    Args:
        step: 步骤信息
    
    Returns:
        执行结果
    """
    tool_type = step.get("tool", "")
    command = step.get("command", "")
    
    result = {
        "step": step.get("step"),
        "action": step.get("action"),
        "success": False,
        "output": "",
        "error": ""
    }
    
    try:
        if tool_type == "command":
            import subprocess
            if command:
                # 检查是否需要sudo
                if command.startswith("sudo "):
                    process = subprocess.run(
                        command,
                        shell=True,
                        capture_output=True,
                        text=True,
                        timeout=300
                    )
                else:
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
                    result["error"] = f"命令执行失败，返回码: {process.returncode}"
            else:
                result["error"] = "命令为空"
        
        else:
            result["error"] = f"不支持的工具类型: {tool_type}"
    
    except subprocess.TimeoutExpired:
        result["error"] = "命令执行超时"
    except Exception as e:
        result["error"] = str(e)
    
    return result


def verify_result(step: Dict[str, Any], execution_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    验证执行结果是否符合预期
    
    Args:
        step: 步骤信息
        execution_result: 执行结果
    
    Returns:
        验证结果
    """
    ctx = Context()
    client = LLMClient(ctx=ctx)
    
    # 读取配置文件
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "config", "ai_agent_verify_cfg.json")
    
    try:
        with open(cfg_file, 'r') as f:
            llm_config = json.load(f)
    except Exception as e:
        logger.error(f"读取配置文件失败: {e}")
        return {
            "passed": execution_result.get("success", False),
            "reason": "验证失败，基于执行结果判断",
            "suggestion": "",
            "success_rate": 100 if execution_result.get("success", False) else 0
        }
    
    config = llm_config.get("config", {})
    sp = llm_config.get("sp", "")
    up_template = llm_config.get("up", "")
    
    expected = step.get("expected_result", "")
    actual_output = execution_result.get("output", "")
    success = execution_result.get("success", False)
    
    # 渲染提示词模板
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({
        "step": step.get("step"),
        "action": step.get("action"),
        "description": step.get("description"),
        "expected": expected,
        "success": success,
        "actual_output": actual_output
    })
    
    try:
        messages = [
            SystemMessage(content=sp),
            HumanMessage(content=user_prompt)
        ]
        
        response = client.invoke(
            messages=messages,
            model=config.get("model", "doubao-seed-2-0-lite-260215"),
            temperature=config.get("temperature", 0.3),
            thinking=config.get("thinking", "disabled"),
            top_p=config.get("top_p", 0.95),
            max_completion_tokens=config.get("max_completion_tokens", 2048)
        )
        
        # 提取JSON
        content = response.content
        if isinstance(content, list):
            content = " ".join(str(c) for c in content)
        
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            verification = json.loads(json_str)
            return verification
        else:
            verification = json.loads(content)
            return verification
            
    except Exception as e:
        logger.error(f"结果验证失败: {e}")
        return {
            "passed": success,  # 如果LLM验证失败，直接使用执行结果
            "reason": f"验证失败，基于执行结果判断: {'成功' if success else '失败'}",
            "suggestion": "",
            "success_rate": 100 if success else 0
        }


def ai_agent_node(
    state: AgentInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> AgentOutput:
    """
    title: AI 智能代理
    desc: 自我规划、自我执行、自我测试的智能代理
    """
    ctx = runtime.context
    
    logger.info(f"AI Agent 任务: {state.goal}, 模式: {state.mode}")
    
    success = True
    message = ""
    plan: List[Dict[str, Any]] = []
    execution_results: List[Dict[str, Any]] = []
    verification_results: List[Dict[str, Any]] = []
    
    if state.mode == "plan":
        # 仅规划模式
        plan = plan_task(state.goal, state.context)
        
        success = len(plan) > 0
        message = f"规划完成，共 {len(plan)} 个步骤" if success else "规划失败"
    
    elif state.mode == "execute":
        # 执行模式（使用已有的规划）
        if state.plan and len(state.plan) > 0:
            plan = state.plan
            
            for step in plan:
                logger.info(f"执行步骤 {step.get('step')}: {step.get('action')}")
                
                # 执行步骤
                execution_result = execute_step(step)
                execution_results.append(execution_result)
                
                # 验证结果
                verification = verify_result(step, execution_result)
                verification_results.append(verification)
                
                # 如果验证失败且不是最后一步，可以选择停止
                if not verification.get("passed", False):
                    logger.warning(f"步骤 {step.get('step')} 验证失败: {verification.get('reason')}")
                    if not state.continue_on_error:
                        break
            
            all_passed = all(v.get("passed", False) for v in verification_results)
            success = all_passed
            message = f"执行完成，{len(verification_results)}/{len(plan)} 个步骤通过验证"
        else:
            success = False
            message = "没有提供执行计划"
    
    elif state.mode == "auto":
        # 自动模式：规划 -> 执行 -> 验证
        
        # 1. 规划
        logger.info("开始任务规划...")
        plan = plan_task(state.goal, state.context)
        
        if not plan or len(plan) == 0:
            success = False
            message = "任务规划失败"
        else:
            logger.info(f"规划完成，共 {len(plan)} 个步骤，开始执行...")
            
            # 2. 执行并验证
            for step in plan:
                logger.info(f"\n{'='*60}")
                logger.info(f"步骤 {step.get('step')}/{len(plan)}: {step.get('action')}")
                logger.info(f"描述: {step.get('description')}")
                
                # 执行步骤
                logger.info("执行中...")
                execution_result = execute_step(step)
                execution_results.append(execution_result)
                
                logger.info(f"执行结果: {'成功' if execution_result.get('success') else '失败'}")
                if execution_result.get('output'):
                    logger.info(f"输出: {execution_result.get('output')[:200]}")
                
                # 验证结果
                logger.info("验证中...")
                verification = verify_result(step, execution_result)
                verification_results.append(verification)
                
                logger.info(f"验证结果: {'通过' if verification.get('passed') else '未通过'}")
                logger.info(f"原因: {verification.get('reason')}")
                
                # 如果验证失败
                if not verification.get("passed", False):
                    logger.warning(f"步骤 {step.get('step')} 验证失败")
                    
                    # 如果不是最后一步且配置为遇到错误停止
                    if not state.continue_on_error:
                        logger.warning("遇到错误，停止执行")
                        break
                    
                    # 尝试重新规划（智能重试）
                    if state.auto_replan and step.get('step') < len(plan):
                        logger.info("尝试重新规划...")
                        failed_context = f"""
执行失败的步骤:
- 步骤 {step.get('step')}: {step.get('action')}
- 失败原因: {verification.get('reason')}
- 实际输出: {execution_result.get('output')[:500]}
- 建议: {verification.get('suggestion')}

已完成的步骤:
{json.dumps(execution_results, indent=2, ensure_ascii=False)}
"""
                        new_plan = plan_task(state.goal, failed_context)
                        if new_plan and len(new_plan) > 0:
                            logger.info(f"重新规划成功，新计划包含 {len(new_plan)} 个步骤")
                            plan = new_plan
                        else:
                            logger.warning("重新规划失败，继续执行原计划")
            
            # 3. 总结
            all_passed = all(v.get("passed", False) for v in verification_results)
            passed_count = sum(1 for v in verification_results if v.get("passed", False))
            
            success = all_passed
            message = f"""
任务完成！
总步骤: {len(plan)}
通过: {passed_count}
失败: {len(plan) - passed_count}
成功率: {passed_count / len(plan) * 100:.1f}%
"""
            
            # 保存任务历史
            task_record = {
                "goal": state.goal,
                "timestamp": str(logger.handlers[0].formatter.converter()) if logger.handlers else "",
                "plan": plan,
                "execution_results": execution_results,
                "verification_results": verification_results,
                "success": success,
                "summary": {
                    "total_steps": len(plan),
                    "passed_steps": passed_count,
                    "failed_steps": len(plan) - passed_count,
                    "success_rate": passed_count / len(plan) * 100
                }
            }
            
            tasks = load_tasks()
            tasks.insert(0, task_record)
            if len(tasks) > 50:  # 限制历史记录数量
                tasks = tasks[:50]
            save_tasks(tasks)
    
    else:
        success = False
        message = f"不支持的模式: {state.mode}"
    
    return AgentOutput(
        success=success,
        plan=plan,
        execution_results=execution_results,
        verification_results=verification_results,
        message=message
    )
