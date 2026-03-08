"""
定时任务节点
负责配置和管理 cron 定时任务
"""
import os
import json
import subprocess
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import SchedulerInput, SchedulerOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 定时任务配置
SCHEDULER_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "data", "scheduler")
TASKS_FILE = os.path.join(SCHEDULER_DIR, "tasks.json")
CRON_DIR = os.path.join(SCHEDULER_DIR, "cron_scripts")


def ensure_dirs() -> None:
    """确保目录存在"""
    os.makedirs(SCHEDULER_DIR, exist_ok=True)
    os.makedirs(CRON_DIR, exist_ok=True)


def load_tasks() -> List[Dict[str, Any]]:
    """加载任务列表"""
    ensure_dirs()
    
    if os.path.exists(TASKS_FILE):
        try:
            with open(TASKS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载任务列表失败: {e}")
    
    return []


def save_tasks(tasks: List[Dict[str, Any]]) -> bool:
    """保存任务列表"""
    ensure_dirs()
    
    try:
        with open(TASKS_FILE, "w") as f:
            json.dump(tasks, f, indent=2)
        logger.info("任务列表保存成功")
        return True
    except Exception as e:
        logger.error(f"保存任务列表失败: {e}")
        return False


def validate_cron_expression(cron_expr: str) -> bool:
    """验证 Cron 表达式"""
    parts = cron_expr.strip().split()
    if len(parts) != 5:
        return False
    
    # 简单验证：每部分应该是 * 或数字
    for part in parts:
        if part != "*" and not part.replace("-", "").replace("/", "").replace(",", "").isdigit():
            return False
    
    return True


def create_cron_script(task_name: str, command: str, instance_name: str) -> str:
    """创建 cron 执行脚本"""
    script_path = os.path.join(CRON_DIR, f"{task_name}.sh")
    
    script_content = f"""#!/bin/bash
# ZeroClaw 定时任务脚本: {task_name}
# 创建时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

cd {os.getenv("COZE_WORKSPACE_PATH", ".")}

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 执行任务: {task_name}" >> {os.path.join(SCHEDULER_DIR, f"{task_name}.log")}

# 执行命令
{command}

exit_code=$?
if [ $exit_code -eq 0 ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 任务 {task_name} 执行成功" >> {os.path.join(SCHEDULER_DIR, f"{task_name}.log")}
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 任务 {task_name} 执行失败，退出码: $exit_code" >> {os.path.join(SCHEDULER_DIR, f"{task_name}.log")}
fi

exit $exit_code
"""
    
    with open(script_path, "w") as f:
        f.write(script_content)
    
    # 添加执行权限
    os.chmod(script_path, 0o755)
    
    return script_path


def install_cron_task(task_name: str, cron_expr: str, script_path: str) -> bool:
    """安装 cron 任务"""
    try:
        # 获取当前用户的 crontab
        result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
        current_cron = result.stdout if result.returncode == 0 else ""
        
        # 检查任务是否已存在
        task_marker = f"# ZeroClaw Task: {task_name}"
        if task_marker in current_cron:
            logger.warning(f"Cron 任务 '{task_name}' 已存在")
            return True
        
        # 添加新任务
        new_entry = f"\n{task_marker}\n{cron_expr} {script_path}\n"
        updated_cron = current_cron + new_entry
        
        # 写入新的 crontab
        process = subprocess.Popen(["crontab", "-"], stdin=subprocess.PIPE, text=True)
        process.communicate(input=updated_cron)
        
        if process.returncode == 0:
            logger.info(f"Cron 任务 '{task_name}' 安装成功")
            return True
        else:
            logger.error(f"Cron 任务 '{task_name}' 安装失败")
            return False
    except Exception as e:
        logger.error(f"安装 cron 任务异常: {e}")
        return False


def remove_cron_task(task_name: str) -> bool:
    """移除 cron 任务"""
    try:
        # 获取当前用户的 crontab
        result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
        current_cron = result.stdout if result.returncode == 0 else ""
        
        if not current_cron:
            return True
        
        # 移除任务（移除包含标记的所有行）
        task_marker = f"# ZeroClaw Task: {task_name}"
        lines = current_cron.split("\n")
        new_lines = []
        skip_next = False
        
        for line in lines:
            if task_marker in line:
                skip_next = True
                continue
            if skip_next:
                skip_next = False
                continue
            new_lines.append(line)
        
        # 写入新的 crontab
        updated_cron = "\n".join(new_lines)
        process = subprocess.Popen(["crontab", "-"], stdin=subprocess.PIPE, text=True)
        process.communicate(input=updated_cron)
        
        if process.returncode == 0:
            logger.info(f"Cron 任务 '{task_name}' 移除成功")
            return True
        else:
            logger.error(f"Cron 任务 '{task_name}' 移除失败")
            return False
    except Exception as e:
        logger.error(f"移除 cron 任务异常: {e}")
        return False


def run_task_now(task_name: str, command: str) -> tuple[bool, str]:
    """立即运行任务"""
    try:
        logger.info(f"立即执行任务: {task_name}")
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"任务 '{task_name}' 执行成功")
            return True, result.stdout
        else:
            logger.error(f"任务 '{task_name}' 执行失败: {result.stderr}")
            return False, result.stderr
    except Exception as e:
        logger.error(f"执行任务异常: {e}")
        return False, str(e)


def scheduler_node(
    state: SchedulerInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> SchedulerOutput:
    """
    title: 定时任务管理
    desc: 配置和管理 cron 定时任务
    """
    ctx = runtime.context
    
    logger.info(f"定时任务操作: {state.sub_action}")
    
    tasks = load_tasks()
    success = False
    message = ""
    task_status = ""
    
    if state.sub_action == "add":
        # 添加任务
        if not state.task_name or not state.cron_expression or not state.command:
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message="任务名称、Cron 表达式和命令都不能为空"
            )
        
        # 检查任务是否已存在
        if any(t.get("name") == state.task_name for t in tasks):
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message=f"任务 '{state.task_name}' 已存在"
            )
        
        # 验证 Cron 表达式
        if not validate_cron_expression(state.cron_expression):
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message=f"无效的 Cron 表达式: {state.cron_expression}"
            )
        
        # 创建执行脚本
        script_path = create_cron_script(state.task_name, state.command, state.instance_name)
        
        # 安装 cron 任务
        if install_cron_task(state.task_name, state.cron_expression, script_path):
            # 保存任务信息
            task = {
                "name": state.task_name,
                "cron_expression": state.cron_expression,
                "command": state.command,
                "instance": state.instance_name,
                "script_path": script_path,
                "enabled": True,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "last_run": "",
                "status": "scheduled"
            }
            tasks.append(task)
            save_tasks(tasks)
            
            success = True
            message = f"任务 '{state.task_name}' 添加成功"
            task_status = "scheduled"
        else:
            success = False
            message = "Cron 任务安装失败"
    
    elif state.sub_action == "list":
        # 列出所有任务
        success = True
        message = f"找到 {len(tasks)} 个定时任务"
    
    elif state.sub_action == "remove":
        # 移除任务
        if not state.task_name:
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message="任务名称不能为空"
            )
        
        # 移除 cron 任务
        remove_cron_task(state.task_name)
        
        # 从列表中删除
        tasks = [t for t in tasks if t.get("name") != state.task_name]
        save_tasks(tasks)
        
        success = True
        message = f"任务 '{state.task_name}' 移除成功"
    
    elif state.sub_action == "enable":
        # 启用任务
        if not state.task_name:
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message="任务名称不能为空"
            )
        
        for task in tasks:
            if task.get("name") == state.task_name:
                task["enabled"] = True
                task["status"] = "scheduled"
                save_tasks(tasks)
                success = True
                message = f"任务 '{state.task_name}' 已启用"
                task_status = "enabled"
                break
        else:
            success = False
            message = f"任务 '{state.task_name}' 不存在"
    
    elif state.sub_action == "disable":
        # 禁用任务
        if not state.task_name:
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message="任务名称不能为空"
            )
        
        for task in tasks:
            if task.get("name") == state.task_name:
                task["enabled"] = False
                task["status"] = "disabled"
                save_tasks(tasks)
                success = True
                message = f"任务 '{state.task_name}' 已禁用"
                task_status = "disabled"
                break
        else:
            success = False
            message = f"任务 '{state.task_name}' 不存在"
    
    elif state.sub_action == "run_now":
        # 立即运行任务
        if not state.task_name or not state.command:
            return SchedulerOutput(
                success=False,
                tasks=tasks,
                task_status="",
                message="任务名称和命令都不能为空"
            )
        
        success, result = run_task_now(state.task_name, state.command)
        
        if success:
            # 更新最后运行时间
            for task in tasks:
                if task.get("name") == state.task_name:
                    task["last_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    save_tasks(tasks)
                    break
            
            message = f"任务 '{state.task_name}' 执行成功"
            task_status = "success"
        else:
            message = f"任务 '{state.task_name}' 执行失败: {result}"
            task_status = "failed"
    
    else:
        message = f"不支持的操作: {state.sub_action}"
    
    return SchedulerOutput(
        success=success,
        tasks=tasks,
        task_status=task_status,
        message=message
    )
