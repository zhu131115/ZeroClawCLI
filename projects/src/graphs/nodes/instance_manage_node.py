"""
实例管理节点
负责创建、启动、停止、删除多个 ZeroClaw 实例
"""
import os
import json
import subprocess
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import InstanceManageInput, InstanceManageOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 实例管理配置
CLI_DATA_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "data", "zeroclaw_instances")
INSTANCES_FILE = os.path.join(CLI_DATA_DIR, "instances.json")
INSTANCES_DIR = os.path.join(CLI_DATA_DIR, "running")


def ensure_dirs() -> None:
    """确保目录存在"""
    os.makedirs(CLI_DATA_DIR, exist_ok=True)
    os.makedirs(INSTANCES_DIR, exist_ok=True)


def load_instances() -> Dict[str, Dict[str, Any]]:
    """加载实例列表"""
    ensure_dirs()
    
    if os.path.exists(INSTANCES_FILE):
        try:
            with open(INSTANCES_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载实例列表失败: {e}")
    
    return {}


def save_instances(instances: Dict[str, Dict[str, Any]]) -> bool:
    """保存实例列表"""
    ensure_dirs()
    
    try:
        with open(INSTANCES_FILE, "w") as f:
            json.dump(instances, f, indent=2)
        logger.info("实例列表保存成功")
        return True
    except Exception as e:
        logger.error(f"保存实例列表失败: {e}")
        return False


def run_command(cmd: list[str], check: bool = True) -> tuple[bool, str, str]:
    """执行命令"""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=check
        )
        return True, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stdout, e.stderr
    except Exception as e:
        return False, "", str(e)


def is_port_in_use(port: int) -> bool:
    """检查端口是否被占用"""
    try:
        success, stdout, _ = run_command(["lsof", "-i", f":{port}"], check=False)
        return success and bool(stdout)
    except Exception:
        return False


def find_free_port(start_port: int = 9000) -> int:
    """查找可用端口"""
    port = start_port
    while port < 65535:
        if not is_port_in_use(port):
            return port
        port += 1
    return 0


def create_instance(
    instance_name: str,
    config_name: str,
    port: int
) -> tuple[bool, str, int]:
    """创建新实例"""
    instances = load_instances()
    
    # 检查实例是否已存在
    if instance_name in instances:
        return False, "实例已存在", 0
    
    # 分配端口
    if port == 0:
        port = find_free_port()
        if port == 0:
            return False, "无法找到可用端口", 0
    
    # 创建实例目录
    instance_dir = os.path.join(INSTANCES_DIR, instance_name)
    os.makedirs(instance_dir, exist_ok=True)
    
    # 创建实例日志文件
    log_file = os.path.join(instance_dir, "instance.log")
    pid_file = os.path.join(instance_dir, "instance.pid")
    
    # 保存实例信息
    instances[instance_name] = {
        "name": instance_name,
        "config": config_name,
        "port": port,
        "status": "created",
        "log_file": log_file,
        "pid_file": pid_file,
        "created_at": "",
        "started_at": ""
    }
    
    save_instances(instances)
    logger.info(f"创建实例成功: {instance_name} @ port {port}")
    
    return True, "实例创建成功", port


def start_instance(instance_name: str) -> tuple[bool, str]:
    """启动实例"""
    instances = load_instances()
    
    if instance_name not in instances:
        return False, f"实例 '{instance_name}' 不存在"
    
    instance = instances[instance_name]
    
    # 检查状态
    if instance.get("status") == "running":
        return False, "实例已在运行中"
    
    # 检查端口
    port = instance.get("port", 0)
    if is_port_in_use(port):
        return False, f"端口 {port} 已被占用"
    
    # 构建启动命令
    log_file = instance.get("log_file", "")
    pid_file = instance.get("pid_file", "")
    config_name = instance.get("config", "default")
    
    # 使用 zeroclaw gateway 启动
    cmd = [
        "zeroclaw", "gateway",
        "--port", str(port),
        "--config", config_name,
        "--daemon"
    ]
    
    # 启动实例
    try:
        with open(log_file, "a") as log:
            process = subprocess.Popen(
                cmd,
                stdout=log,
                stderr=log,
                start_new_session=True
            )
            
            # 保存 PID
            with open(pid_file, "w") as f:
                f.write(str(process.pid))
            
            # 更新实例状态
            instance["status"] = "running"
            instance["pid"] = process.pid
            instance["started_at"] = ""
            instances[instance_name] = instance
            save_instances(instances)
            
            logger.info(f"实例启动成功: {instance_name} (PID: {process.pid})")
            return True, f"实例启动成功，PID: {process.pid}"
    except Exception as e:
        logger.error(f"启动实例失败: {e}")
        return False, f"启动实例失败: {e}"


def stop_instance(instance_name: str) -> tuple[bool, str]:
    """停止实例"""
    instances = load_instances()
    
    if instance_name not in instances:
        return False, f"实例 '{instance_name}' 不存在"
    
    instance = instances[instance_name]
    
    # 检查状态
    if instance.get("status") != "running":
        return False, "实例未在运行"
    
    # 获取 PID
    pid = instance.get("pid")
    pid_file = instance.get("pid_file", "")
    
    if not pid:
        # 尝试从 pid 文件读取
        if os.path.exists(pid_file):
            with open(pid_file, "r") as f:
                try:
                    pid = int(f.read().strip())
                except ValueError:
                    pass
    
    if pid:
        try:
            os.kill(pid, 15)  # SIGTERM
            logger.info(f"实例停止成功: {instance_name} (PID: {pid})")
        except ProcessLookupError:
            logger.warning(f"进程不存在: {pid}")
    
    # 更新状态
    instance["status"] = "stopped"
    instance["pid"] = None
    instances[instance_name] = instance
    save_instances(instances)
    
    return True, "实例停止成功"


def get_instance_status(instance_name: str) -> Dict[str, Any]:
    """获取实例状态"""
    instances = load_instances()
    
    if instance_name not in instances:
        return {"exists": False}
    
    instance = instances[instance_name]
    
    # 检查进程是否还在运行
    pid = instance.get("pid")
    if pid:
        try:
            os.kill(pid, 0)  # 检查进程是否存在
            running = True
        except ProcessLookupError:
            running = False
            instance["status"] = "stopped"
            save_instances(instances)
    else:
        running = False
    
    return {
        "exists": True,
        "name": instance_name,
        "status": instance.get("status"),
        "running": running,
        "port": instance.get("port"),
        "config": instance.get("config"),
        "pid": pid,
        "created_at": instance.get("created_at"),
        "started_at": instance.get("started_at")
    }


def delete_instance(instance_name: str) -> tuple[bool, str]:
    """删除实例"""
    instances = load_instances()
    
    if instance_name not in instances:
        return False, f"实例 '{instance_name}' 不存在"
    
    instance = instances[instance_name]
    
    # 如果实例正在运行，先停止
    if instance.get("status") == "running":
        stop_instance(instance_name)
    
    # 删除实例目录
    instance_dir = os.path.join(INSTANCES_DIR, instance_name)
    try:
        if os.path.exists(instance_dir):
            import shutil
            shutil.rmtree(instance_dir)
    except Exception as e:
        logger.warning(f"删除实例目录失败: {e}")
    
    # 从列表中删除
    del instances[instance_name]
    save_instances(instances)
    
    logger.info(f"实例删除成功: {instance_name}")
    return True, "实例删除成功"


def instance_manage_node(
    state: InstanceManageInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> InstanceManageOutput:
    """
    title: 实例管理
    desc: 创建、启动、停止、删除 ZeroClaw 实例
    """
    ctx = runtime.context
    
    logger.info(f"实例管理操作: {state.sub_action}")
    
    instances = load_instances()
    success = False
    message = ""
    status_info = {}
    
    if state.sub_action == "create":
        # 创建实例
        if not state.instance_name:
            return InstanceManageOutput(
                success=False,
                instances=instances,
                current_instance="",
                instance_status="",
                message="实例名称不能为空"
            )
        
        config_name = state.config_name or "default"
        success, message, port = create_instance(state.instance_name, config_name, state.port)
        
    elif state.sub_action == "start":
        # 启动实例
        if not state.instance_name:
            return InstanceManageOutput(
                success=False,
                instances=instances,
                current_instance="",
                instance_status="",
                message="实例名称不能为空"
            )
        
        success, message = start_instance(state.instance_name)
        if success:
            status_info = get_instance_status(state.instance_name)
    
    elif state.sub_action == "stop":
        # 停止实例
        if not state.instance_name:
            return InstanceManageOutput(
                success=False,
                instances=instances,
                current_instance="",
                instance_status="",
                message="实例名称不能为空"
            )
        
        success, message = stop_instance(state.instance_name)
    
    elif state.sub_action == "list":
        # 列出所有实例
        success = True
        message = f"找到 {len(instances)} 个实例"
    
    elif state.sub_action == "status":
        # 查看实例状态
        if not state.instance_name:
            return InstanceManageOutput(
                success=False,
                instances=instances,
                current_instance="",
                instance_status="",
                message="实例名称不能为空"
            )
        
        status_info = get_instance_status(state.instance_name)
        if status_info.get("exists"):
            success = True
            message = f"实例 '{state.instance_name}' 状态: {status_info.get('status')}"
        else:
            success = False
            message = f"实例 '{state.instance_name}' 不存在"
    
    elif state.sub_action == "delete":
        # 删除实例
        if not state.instance_name:
            return InstanceManageOutput(
                success=False,
                instances=instances,
                current_instance="",
                instance_status="",
                message="实例名称不能为空"
            )
        
        success, message = delete_instance(state.instance_name)
    
    else:
        message = f"不支持的操作: {state.sub_action}"
    
    return InstanceManageOutput(
        success=success,
        instances=instances,
        current_instance=state.instance_name if success else "",
        instance_status=status_info.get("status", "") if status_info else "",
        message=message
    )
