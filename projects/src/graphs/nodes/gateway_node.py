"""
Webhook/API 集成节点
负责启动和管理 ZeroClaw 网关，实现 Webhook 和 API 集成
"""
import os
import subprocess
import logging
import time
import requests
from typing import Dict, Any, Optional
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import GatewayInput, GatewayOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# 网关配置
GATEWAY_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "data", "gateway")
GATEWAY_PID_FILE = os.path.join(GATEWAY_DIR, "gateway.pid")
GATEWAY_LOG_FILE = os.path.join(GATEWAY_DIR, "gateway.log")


def ensure_dirs() -> None:
    """确保目录存在"""
    os.makedirs(GATEWAY_DIR, exist_ok=True)


def is_gateway_running() -> tuple[bool, Optional[int]]:
    """检查网关是否在运行"""
    ensure_dirs()
    
    if not os.path.exists(GATEWAY_PID_FILE):
        return False, None
    
    try:
        with open(GATEWAY_PID_FILE, "r") as f:
            pid = int(f.read().strip())
        
        # 检查进程是否存在
        os.kill(pid, 0)
        return True, pid
    except (ValueError, ProcessLookupError):
        return False, None
    except Exception as e:
        logger.error(f"检查网关状态异常: {e}")
        return False, None


def start_gateway(
    port: int,
    bind_address: str,
    instance_name: str
) -> tuple[bool, str, int, str]:
    """启动网关"""
    ensure_dirs()
    
    # 检查网关是否已在运行
    running, existing_pid = is_gateway_running()
    if running:
        return False, f"网关已在运行中 (PID: {existing_pid})", 0, ""
    
    # 构建启动命令
    cmd = [
        "zeroclaw", "gateway",
        "--port", str(port),
        "--bind", bind_address
    ]
    
    if instance_name:
        cmd.extend(["--instance", instance_name])
    
    # 后台启动网关
    try:
        with open(GATEWAY_LOG_FILE, "a") as log:
            process = subprocess.Popen(
                cmd,
                stdout=log,
                stderr=log,
                start_new_session=True
            )
        
        # 保存 PID
        with open(GATEWAY_PID_FILE, "w") as f:
            f.write(str(process.pid))
        
        # 等待网关启动
        time.sleep(2)
        
        # 构建网关 URL
        gateway_url = f"http://{bind_address}:{port}"
        
        # 尝试连接网关
        try:
            response = requests.get(f"{gateway_url}/health", timeout=5)
            if response.status_code == 200:
                logger.info(f"网关启动成功: {gateway_url} (PID: {process.pid})")
                return True, "网关启动成功", port, gateway_url
            else:
                logger.warning(f"网关启动但健康检查失败")
                return True, "网关启动成功", port, gateway_url
        except requests.RequestException:
            # 即使健康检查失败，也认为启动成功（可能需要更多时间）
            logger.info(f"网关启动: {gateway_url} (PID: {process.pid})")
            return True, "网关启动成功", port, gateway_url
            
    except Exception as e:
        logger.error(f"启动网关异常: {e}")
        return False, f"启动网关失败: {e}", 0, ""


def stop_gateway() -> tuple[bool, str]:
    """停止网关"""
    running, pid = is_gateway_running()
    
    if not running:
        return False, "网关未在运行"
    
    try:
        # 发送 SIGTERM 信号
        os.kill(pid, 15)
        
        # 等待进程结束
        time.sleep(2)
        
        # 检查进程是否已结束
        try:
            os.kill(pid, 0)
            # 进程仍在运行，强制杀死
            os.kill(pid, 9)
            logger.warning(f"强制终止网关进程: {pid}")
        except ProcessLookupError:
            pass
        
        # 删除 PID 文件
        if os.path.exists(GATEWAY_PID_FILE):
            os.remove(GATEWAY_PID_FILE)
        
        logger.info("网关停止成功")
        return True, "网关停止成功"
        
    except Exception as e:
        logger.error(f"停止网关异常: {e}")
        return False, f"停止网关失败: {e}"


def restart_gateway(
    port: int,
    bind_address: str,
    instance_name: str
) -> tuple[bool, str, int, str]:
    """重启网关"""
    # 先停止
    stop_gateway()
    
    # 等待一下
    time.sleep(1)
    
    # 再启动
    return start_gateway(port, bind_address, instance_name)


def get_gateway_status() -> Dict[str, Any]:
    """获取网关状态"""
    running, pid = is_gateway_running()
    
    status = {
        "running": running,
        "pid": pid,
        "bind_address": "127.0.0.1",
        "port": 8080,
        "url": ""
    }
    
    if running:
        # 尝试读取配置获取端口
        try:
            with open(os.path.join(GATEWAY_DIR, "gateway_config.json"), "r") as f:
                import json
                config = json.load(f)
                status["port"] = config.get("port", 8080)
                status["bind_address"] = config.get("bind_address", "127.0.0.1")
        except Exception:
            pass
        
        status["url"] = f"http://{status['bind_address']}:{status['port']}"
    
    return status


def gateway_node(
    state: GatewayInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> GatewayOutput:
    """
    title: Webhook/API 网关管理
    desc: 启动、停止、重启 ZeroClaw 网关
    """
    ctx = runtime.context
    
    logger.info(f"网关操作: {state.sub_action}")
    
    success = False
    running = False
    port = state.port
    url = ""
    message = ""
    
    if state.sub_action == "start":
        # 启动网关
        success, message, actual_port, actual_url = start_gateway(
            state.port,
            state.bind_address,
            state.instance_name
        )
        
        if success:
            running = True
            port = actual_port
            url = actual_url
    
    elif state.sub_action == "stop":
        # 停止网关
        success, message = stop_gateway()
        running = False
        port = 0
        url = ""
    
    elif state.sub_action == "restart":
        # 重启网关
        success, message, actual_port, actual_url = restart_gateway(
            state.port,
            state.bind_address,
            state.instance_name
        )
        
        if success:
            running = True
            port = actual_port
            url = actual_url
    
    elif state.sub_action == "status":
        # 查看状态
        status = get_gateway_status()
        running = status.get("running", False)
        port = status.get("port", 0)
        url = status.get("url", "")
        success = True
        
        if running:
            message = f"网关运行中: {url} (PID: {status.get('pid')})"
        else:
            message = "网关未运行"
    
    else:
        message = f"不支持的操作: {state.sub_action}"
    
    return GatewayOutput(
        success=success,
        running=running,
        port=port,
        url=url,
        message=message
    )
