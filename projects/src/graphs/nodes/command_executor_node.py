"""
命令执行节点
提供强大的系统命令执行功能，支持 root 权限、批量执行、超时控制等
"""
import os
import subprocess
import logging
import shlex
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import CommandExecutorInput, CommandExecutorOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 命令执行历史存储
COMMAND_HISTORY_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "data", "command_history")
COMMAND_HISTORY_FILE = os.path.join(COMMAND_HISTORY_DIR, "history.json")


def ensure_dirs() -> None:
    """确保目录存在"""
    os.makedirs(COMMAND_HISTORY_DIR, exist_ok=True)


def load_history() -> List[Dict[str, Any]]:
    """加载命令历史"""
    ensure_dirs()
    
    if os.path.exists(COMMAND_HISTORY_FILE):
        try:
            import json
            with open(COMMAND_HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载命令历史失败: {e}")
    
    return []


def save_history(history: List[Dict[str, Any]]) -> bool:
    """保存命令历史"""
    ensure_dirs()
    
    try:
        import json
        with open(COMMAND_HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"保存命令历史失败: {e}")
        return False


def check_sudo_available() -> bool:
    """检查是否可以使用 sudo"""
    try:
        result = subprocess.run(["sudo", "-n", "true"], capture_output=True)
        return result.returncode == 0
    except Exception:
        return False


def execute_command(
    command: str,
    use_sudo: bool = False,
    timeout: int = 300,
    work_dir: str = None,
    env_vars: Dict[str, str] = None,
    capture_output: bool = True
) -> Tuple[bool, str, str, int]:
    """
    执行单个命令
    
    Args:
        command: 要执行的命令
        use_sudo: 是否使用 sudo
        timeout: 超时时间（秒）
        work_dir: 工作目录
        env_vars: 环境变量
        capture_output: 是否捕获输出
    
    Returns:
        (success, stdout, stderr, return_code)
    """
    # 构建命令列表
    cmd_parts = []
    if use_sudo:
        cmd_parts.append("sudo")
    
    # 使用 shlex 安全地分割命令
    cmd_parts.extend(shlex.split(command))
    
    # 准备环境变量
    env = os.environ.copy()
    if env_vars:
        env.update(env_vars)
    
    try:
        logger.info(f"执行命令: {' '.join(cmd_parts)}")
        
        result = subprocess.run(
            cmd_parts,
            capture_output=capture_output,
            text=True,
            timeout=timeout,
            cwd=work_dir,
            env=env,
            check=False
        )
        
        success = result.returncode == 0
        stdout = result.stdout if capture_output else ""
        stderr = result.stderr if capture_output else ""
        
        return success, stdout, stderr, result.returncode
        
    except subprocess.TimeoutExpired as e:
        error_msg = f"命令执行超时（{timeout}秒）"
        logger.error(error_msg)
        return False, "", error_msg, -1
        
    except Exception as e:
        error_msg = f"命令执行失败: {e}"
        logger.error(error_msg)
        return False, "", error_msg, -1


def execute_batch_commands(
    commands: List[str],
    use_sudo: bool = False,
    timeout: int = 300,
    stop_on_error: bool = True,
    work_dir: str = None
) -> List[Dict[str, Any]]:
    """
    批量执行命令
    
    Args:
        commands: 命令列表
        use_sudo: 是否使用 sudo
        timeout: 超时时间（秒）
        stop_on_error: 遇到错误是否停止
        work_dir: 工作目录
    
    Returns:
        执行结果列表
    """
    results = []
    
    for i, cmd in enumerate(commands, 1):
        logger.info(f"执行批量命令 {i}/{len(commands)}: {cmd}")
        
        success, stdout, stderr, return_code = execute_command(
            cmd, use_sudo, timeout, work_dir
        )
        
        result = {
            "index": i,
            "command": cmd,
            "success": success,
            "stdout": stdout,
            "stderr": stderr,
            "return_code": return_code,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        results.append(result)
        
        # 如果出错且设置了停止，则中断执行
        if not success and stop_on_error:
            logger.warning(f"命令执行失败，停止批量执行")
            break
    
    return results


def save_command_to_history(
    command: str,
    success: bool,
    output: str,
    return_code: int
) -> None:
    """保存命令到历史"""
    history = load_history()
    
    history_entry = {
        "command": command,
        "success": success,
        "output": output[:1000],  # 限制输出长度
        "return_code": return_code,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # 限制历史记录数量
    history.insert(0, history_entry)
    if len(history) > 100:
        history = history[:100]
    
    save_history(history)


def get_system_info() -> Dict[str, Any]:
    """获取系统信息"""
    try:
        import platform
        import psutil
        
        return {
            "hostname": platform.node(),
            "os": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "cpu_count": psutil.cpu_count(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_total": psutil.virtual_memory().total // (1024 ** 3),
            "memory_available": psutil.virtual_memory().available // (1024 ** 3),
            "disk_total": psutil.disk_usage("/").total // (1024 ** 3),
            "disk_free": psutil.disk_usage("/").free // (1024 ** 3),
            "current_user": os.getlogin() if hasattr(os, 'getlogin') else os.environ.get('USER', 'unknown'),
            "sudo_available": check_sudo_available()
        }
    except Exception as e:
        logger.error(f"获取系统信息失败: {e}")
        return {"error": str(e)}


def command_executor_node(
    state: CommandExecutorInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> CommandExecutorOutput:
    """
    title: 命令执行器
    desc: 执行系统命令，支持 root 权限、批量执行和超时控制
    """
    ctx = runtime.context
    
    logger.info(f"命令执行器操作: {state.action}")
    
    success = True
    message = ""
    results: List[Dict[str, Any]] = []
    system_info: Dict[str, Any] = {}
    history: List[Dict[str, Any]] = []
    
    if state.action == "execute":
        # 执行单个命令
        if not state.command:
            return CommandExecutorOutput(
                success=False,
                results=[],
                system_info={},
                history=[],
                message="命令不能为空"
            )
        
        use_sudo = state.use_sudo or state.force_root
        success, stdout, stderr, return_code = execute_command(
            state.command,
            use_sudo=use_sudo,
            timeout=state.timeout,
            work_dir=state.work_dir,
            env_vars=state.env_vars,
            capture_output=True
        )
        
        # 保存到历史
        save_command_to_history(state.command, success, stdout + stderr, return_code)
        
        result = {
            "command": state.command,
            "success": success,
            "stdout": stdout,
            "stderr": stderr,
            "return_code": return_code,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        results.append(result)
        message = "命令执行完成" if success else "命令执行失败"
    
    elif state.action == "batch":
        # 批量执行命令
        if not state.commands or len(state.commands) == 0:
            return CommandExecutorOutput(
                success=False,
                results=[],
                system_info={},
                history=[],
                message="命令列表不能为空"
            )
        
        use_sudo = state.use_sudo or state.force_root
        results = execute_batch_commands(
            state.commands,
            use_sudo=use_sudo,
            timeout=state.timeout,
            stop_on_error=state.stop_on_error,
            work_dir=state.work_dir
        )
        
        all_success = all(r["success"] for r in results)
        success = all_success
        message = f"批量执行完成：{len(results)}/{len(state.commands)} 个命令成功"
    
    elif state.action == "history":
        # 查看命令历史
        history = load_history()
        success = True
        message = f"找到 {len(history)} 条历史记录"
    
    elif state.action == "system_info":
        # 获取系统信息
        system_info = get_system_info()
        success = True
        message = "获取系统信息成功"
    
    elif state.action == "check_sudo":
        # 检查 sudo 权限
        sudo_available = check_sudo_available()
        system_info = {"sudo_available": sudo_available}
        success = True
        message = f"Sudo 权限：{'可用' if sudo_available else '不可用'}"
    
    elif state.action == "clear_history":
        # 清空历史
        save_history([])
        success = True
        message = "命令历史已清空"
    
    else:
        success = False
        message = f"不支持的操作: {state.action}"
    
    return CommandExecutorOutput(
        success=success,
        results=results,
        system_info=system_info,
        history=history,
        message=message
    )
