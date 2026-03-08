"""
ZeroClaw 安装节点
负责检查和安装 Rust 环境，以及编译或下载 ZeroClaw
"""
import os
import subprocess
import logging
from typing import Optional
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import InstallInput, InstallOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_command(cmd: list[str], check: bool = True) -> tuple[bool, str, str]:
    """
    执行 Shell 命令
    
    Args:
        cmd: 命令列表
        check: 是否检查返回码
    
    Returns:
        (success, stdout, stderr)
    """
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


def check_rust_installed() -> tuple[bool, str]:
    """检查 Rust 是否已安装"""
    success, stdout, stderr = run_command(["rustc", "--version"], check=False)
    if success:
        version = stdout.strip()
        logger.info(f"Rust 已安装: {version}")
        return True, version
    else:
        logger.warning("Rust 未安装")
        return False, ""


def install_rust() -> bool:
    """安装 Rust 环境"""
    logger.info("开始安装 Rust 环境...")
    try:
        # 下载并运行 rustup 安装脚本
        cmd = [
            "sh", "-c",
            "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y"
        ]
        success, stdout, stderr = run_command(cmd)
        
        if success:
            # 加载 Rust 环境变量
            home = os.path.expanduser("~")
            cargo_env = os.path.join(home, ".cargo", "env")
            if os.path.exists(cargo_env):
                with open(cargo_env, "r") as f:
                    env_content = f.read()
                    # 设置环境变量
                    if "CARGO_HOME" not in os.environ:
                        os.environ["CARGO_HOME"] = os.path.join(home, ".cargo")
                    if "RUSTUP_HOME" not in os.environ:
                        os.environ["RUSTUP_HOME"] = os.path.join(home, ".rustup")
                    cargo_bin = os.path.join(home, ".cargo", "bin")
                    if cargo_bin not in os.environ.get("PATH", ""):
                        os.environ["PATH"] = f"{cargo_bin}:{os.environ.get('PATH', '')}"
            
            logger.info("Rust 安装成功")
            return True
        else:
            logger.error(f"Rust 安装失败: {stderr}")
            return False
    except Exception as e:
        logger.error(f"Rust 安装异常: {e}")
        return False


def install_zeroclaw_binary() -> tuple[bool, str]:
    """通过二进制方式安装 ZeroClaw"""
    logger.info("通过二进制方式安装 ZeroClaw...")
    
    # 使用官方安装脚本
    cmd = [
        "sh", "-c",
        "curl -fsSL https://raw.githubusercontent.com/zeroclaw-labs/zeroclaw/main/scripts/bootstrap.sh | bash"
    ]
    success, stdout, stderr = run_command(cmd)
    
    if success:
        logger.info("ZeroClaw 二进制安装成功")
        return True, "安装成功"
    else:
        logger.error(f"ZeroClaw 二进制安装失败: {stderr}")
        return False, stderr


def install_zeroclaw_source() -> tuple[bool, str]:
    """通过源码编译安装 ZeroClaw"""
    logger.info("通过源码编译安装 ZeroClaw...")
    
    try:
        # 克隆仓库
        clone_cmd = ["git", "clone", "https://github.com/zeroclaw-labs/zeroclaw.git"]
        success, stdout, stderr = run_command(clone_cmd)
        if not success:
            return False, f"克隆仓库失败: {stderr}"
        
        # 编译
        build_cmd = ["cargo", "build", "--release"]
        success, stdout, stderr = run_command(build_cmd, cwd="zeroclaw")
        if not success:
            return False, f"编译失败: {stderr}"
        
        # 安装
        install_cmd = ["cargo", "install", "--path", ".", "--force"]
        success, stdout, stderr = run_command(install_cmd, cwd="zeroclaw")
        if not success:
            return False, f"安装失败: {stderr}"
        
        logger.info("ZeroClaw 源码编译安装成功")
        return True, "安装成功"
    except Exception as e:
        logger.error(f"源码安装异常: {e}")
        return False, str(e)


def get_zeroclaw_version() -> str:
    """获取 ZeroClaw 版本"""
    success, stdout, stderr = run_command(["zeroclaw", "--version"], check=False)
    if success:
        return stdout.strip()
    return ""


def get_zeroclaw_path() -> str:
    """获取 ZeroClaw 可执行文件路径"""
    try:
        success, stdout, stderr = run_command(["which", "zeroclaw"], check=False)
        if success:
            return stdout.strip()
    except Exception:
        pass
    
    # 尝试从 Cargo bin 目录查找
    home = os.path.expanduser("~")
    cargo_bin = os.path.join(home, ".cargo", "bin", "zeroclaw")
    if os.path.exists(cargo_bin):
        return cargo_bin
    
    return ""


def install_node(
    state: InstallInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> InstallOutput:
    """
    title: ZeroClaw 安装
    desc: 检查并安装 Rust 环境和 ZeroClaw
    """
    ctx = runtime.context
    
    logger.info(f"开始安装流程，安装模式: {state.install_mode}")
    
    # 1. 检查 Rust 环境
    rust_installed, rust_version = check_rust_installed()
    
    if not rust_installed and state.install_rust:
        logger.info("正在安装 Rust 环境...")
        rust_installed = install_rust()
        if rust_installed:
            _, rust_version = check_rust_installed()
    
    if not rust_installed:
        logger.error("Rust 环境未安装，安装失败")
        return InstallOutput(
            rust_installed=False,
            zeroclaw_installed=False,
            zeroclaw_path="",
            version="",
            message="Rust 环境未安装，请先安装 Rust 或设置 install_rust=True"
        )
    
    # 2. 检查 ZeroClaw 是否已安装
    existing_version = get_zeroclaw_version()
    if existing_version and not state.force_reinstall:
        existing_path = get_zeroclaw_path()
        logger.info(f"ZeroClaw 已安装: {existing_version} @ {existing_path}")
        return InstallOutput(
            rust_installed=True,
            zeroclaw_installed=True,
            zeroclaw_path=existing_path,
            version=existing_version,
            message=f"ZeroClaw 已安装: {existing_version} @ {existing_path}"
        )
    
    # 3. 安装 ZeroClaw
    install_success = False
    install_message = ""
    
    if state.install_mode == "binary":
        install_success, install_message = install_zeroclaw_binary()
    else:
        install_success, install_message = install_zeroclaw_source()
    
    if not install_success:
        return InstallOutput(
            rust_installed=True,
            zeroclaw_installed=False,
            zeroclaw_path="",
            version="",
            message=f"ZeroClaw 安装失败: {install_message}"
        )
    
    # 4. 获取安装信息
    version = get_zeroclaw_version()
    path = get_zeroclaw_path()
    
    if not version or not path:
        return InstallOutput(
            rust_installed=True,
            zeroclaw_installed=False,
            zeroclaw_path="",
            version="",
            message="ZeroClaw 安装后无法获取版本信息"
        )
    
    logger.info(f"ZeroClaw 安装成功: {version} @ {path}")
    
    return InstallOutput(
        rust_installed=True,
        zeroclaw_installed=True,
        zeroclaw_path=path,
        version=version,
        message=f"ZeroClaw 安装成功: {version} @ {path}"
    )
