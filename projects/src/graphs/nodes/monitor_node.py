"""
日志监控节点
负责实时日志、日志查询和系统状态监控
"""
import os
import json
import logging
import psutil
from typing import Dict, List, Any, Optional
from datetime import datetime
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import MonitorInput, MonitorOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 日志和监控配置
LOGS_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "logs")
MONITOR_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "data", "monitor")
METRICS_FILE = os.path.join(MONITOR_DIR, "metrics.json")


def ensure_dirs() -> None:
    """确保目录存在"""
    os.makedirs(LOGS_DIR, exist_ok=True)
    os.makedirs(MONITOR_DIR, exist_ok=True)


def get_instance_log_path(instance_name: str) -> Optional[str]:
    """获取实例日志文件路径"""
    instances_dir = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", "."),
        "data", "zeroclaw_instances", "running"
    )
    
    instance_dir = os.path.join(instances_dir, instance_name)
    log_file = os.path.join(instance_dir, "instance.log")
    
    if os.path.exists(log_file):
        return log_file
    
    return None


def get_gateway_log_path() -> str:
    """获取网关日志文件路径"""
    gateway_dir = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", "."),
        "data", "gateway"
    )
    return os.path.join(gateway_dir, "gateway.log")


def read_log_file(
    log_path: str,
    lines: int = 100,
    follow: bool = False
) -> tuple[bool, List[str]]:
    """读取日志文件"""
    if not os.path.exists(log_path):
        return False, [f"日志文件不存在: {log_path}"]
    
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            # 读取最后 N 行
            all_lines = f.readlines()
            log_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        
        return True, log_lines
    except Exception as e:
        logger.error(f"读取日志文件异常: {e}")
        return False, [f"读取日志失败: {e}"]


def read_instance_logs(
    instance_name: str,
    lines: int = 100,
    follow: bool = False
) -> tuple[bool, List[str]]:
    """读取实例日志"""
    log_path = get_instance_log_path(instance_name)
    
    if not log_path:
        return False, [f"实例 '{instance_name}' 的日志文件不存在"]
    
    return read_log_file(log_path, lines, follow)


def read_gateway_logs(
    lines: int = 100,
    follow: bool = False
) -> tuple[bool, List[str]]:
    """读取网关日志"""
    log_path = get_gateway_log_path()
    return read_log_file(log_path, lines, follow)


def get_instance_status(instance_name: str) -> Dict[str, Any]:
    """获取实例状态"""
    instances_file = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", "."),
        "data", "zeroclaw_instances", "instances.json"
    )
    
    status = {
        "name": instance_name,
        "exists": False,
        "running": False,
        "pid": None,
        "port": None,
        "config": None,
        "created_at": None,
        "started_at": None
    }
    
    if not os.path.exists(instances_file):
        return status
    
    try:
        with open(instances_file, "r") as f:
            instances = json.load(f)
        
        if instance_name in instances:
            instance = instances[instance_name]
            status.update({
                "exists": True,
                "running": instance.get("status") == "running",
                "pid": instance.get("pid"),
                "port": instance.get("port"),
                "config": instance.get("config"),
                "created_at": instance.get("created_at"),
                "started_at": instance.get("started_at")
            })
            
            # 检查进程是否真的在运行
            if status["pid"]:
                try:
                    os.kill(status["pid"], 0)
                except ProcessLookupError:
                    status["running"] = False
    except Exception as e:
        logger.error(f"获取实例状态异常: {e}")
    
    return status


def get_system_metrics() -> Dict[str, Any]:
    """获取系统性能指标"""
    try:
        # CPU 信息
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        
        # 内存信息
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_total = memory.total / (1024 ** 3)  # GB
        memory_used = memory.used / (1024 ** 3)  # GB
        memory_free = memory.free / (1024 ** 3)  # GB
        
        # 磁盘信息
        disk = psutil.disk_usage("/")
        disk_percent = disk.percent
        disk_total = disk.total / (1024 ** 3)  # GB
        disk_used = disk.used / (1024 ** 3)  # GB
        disk_free = disk.free / (1024 ** 3)  # GB
        
        # 网络信息
        net_io = psutil.net_io_counters()
        
        # ZeroClaw 进程信息
        zeroclaw_processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
            try:
                if "zeroclaw" in proc.info["name"].lower():
                    zeroclaw_processes.append({
                        "pid": proc.info["pid"],
                        "name": proc.info["name"],
                        "cpu_percent": proc.info["cpu_percent"],
                        "memory_percent": proc.info["memory_percent"]
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        metrics = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cpu": {
                "percent": cpu_percent,
                "count": cpu_count
            },
            "memory": {
                "percent": memory_percent,
                "total_gb": round(memory_total, 2),
                "used_gb": round(memory_used, 2),
                "free_gb": round(memory_free, 2)
            },
            "disk": {
                "percent": disk_percent,
                "total_gb": round(disk_total, 2),
                "used_gb": round(disk_used, 2),
                "free_gb": round(disk_free, 2)
            },
            "network": {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv
            },
            "zeroclaw_processes": {
                "count": len(zeroclaw_processes),
                "processes": zeroclaw_processes
            }
        }
        
        # 保存指标
        try:
            ensure_dirs()
            with open(METRICS_FILE, "w") as f:
                json.dump(metrics, f, indent=2)
        except Exception as e:
            logger.warning(f"保存指标失败: {e}")
        
        return metrics
        
    except Exception as e:
        logger.error(f"获取系统指标异常: {e}")
        return {
            "error": str(e),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }


def monitor_node(
    state: MonitorInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> MonitorOutput:
    """
    title: 日志监控
    desc: 实时日志、日志查询和系统状态监控
    """
    ctx = runtime.context
    
    logger.info(f"监控操作: {state.sub_action}")
    
    success = False
    logs: List[str] = []
    status_info: Dict[str, Any] = {}
    metrics_info: Dict[str, Any] = {}
    message = ""
    
    if state.sub_action == "logs":
        # 查看日志
        if state.instance_name:
            # 查看实例日志
            success, logs = read_instance_logs(state.instance_name, state.lines, state.follow)
        else:
            # 查看网关日志
            success, logs = read_gateway_logs(state.lines, state.follow)
        
        message = f"读取日志成功: {len(logs)} 行"
    
    elif state.sub_action == "status":
        # 查看状态
        if state.instance_name:
            # 查看实例状态
            status_info = get_instance_status(state.instance_name)
            if status_info.get("exists"):
                success = True
                status_str = f"运行中" if status_info.get("running") else "已停止"
                message = f"实例 '{state.instance_name}' 状态: {status_str}"
            else:
                message = f"实例 '{state.instance_name}' 不存在"
        else:
            # 查看网关状态
            gateway_dir = os.path.join(
                os.getenv("COZE_WORKSPACE_PATH", "."),
                "data", "gateway"
            )
            pid_file = os.path.join(gateway_dir, "gateway.pid")
            
            if os.path.exists(pid_file):
                with open(pid_file, "r") as f:
                    pid = f.read().strip()
                status_info = {
                    "name": "gateway",
                    "exists": True,
                    "running": True,
                    "pid": pid
                }
                success = True
                message = f"网关运行中 (PID: {pid})"
            else:
                status_info = {
                    "name": "gateway",
                    "exists": True,
                    "running": False,
                    "pid": None
                }
                success = True
                message = "网关未运行"
    
    elif state.sub_action == "metrics":
        # 查看性能指标
        metrics_info = get_system_metrics()
        success = True
        message = "获取系统指标成功"
    
    elif state.sub_action == "tail":
        # 实时跟踪日志
        if state.instance_name:
            success, logs = read_instance_logs(state.instance_name, state.lines, True)
        else:
            success, logs = read_gateway_logs(state.lines, True)
        
        message = f"跟踪日志中... (最后 {len(logs)} 行)"
    
    else:
        message = f"不支持的操作: {state.sub_action}"
    
    return MonitorOutput(
        success=success,
        logs=logs,
        status=status_info,
        metrics=metrics_info,
        message=message
    )
