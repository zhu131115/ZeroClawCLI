"""
配置管理节点
负责管理多个配置文件、API Keys 和 Provider 切换
"""
import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ConfigManageInput, ConfigManageOutput


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ZeroClaw 配置目录
ZEROCLAW_CONFIG_DIR = os.path.expanduser("~/.config/zeroclaw")
CLI_CONFIG_DIR = os.path.join(os.getenv("COZE_WORKSPACE_PATH", "."), "config", "zeroclaw_cli")
CLI_CONFIG_FILE = os.path.join(CLI_CONFIG_DIR, "configs.json")
CLI_API_KEYS_FILE = os.path.join(CLI_CONFIG_DIR, "api_keys.json")


def ensure_config_dirs() -> None:
    """确保配置目录存在"""
    os.makedirs(ZEROCLAW_CONFIG_DIR, exist_ok=True)
    os.makedirs(CLI_CONFIG_DIR, exist_ok=True)


def load_cli_configs() -> Dict[str, Any]:
    """加载 CLI 配置"""
    ensure_config_dirs()
    
    if os.path.exists(CLI_CONFIG_FILE):
        try:
            with open(CLI_CONFIG_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
    
    return {
        "configs": {},
        "current_config": "default",
        "providers": ["openai", "anthropic", "openrouter", "deepseek"],
        "default_provider": "openai"
    }


def save_cli_configs(configs: Dict[str, Any]) -> bool:
    """保存 CLI 配置"""
    ensure_config_dirs()
    
    try:
        with open(CLI_CONFIG_FILE, "w") as f:
            json.dump(configs, f, indent=2)
        logger.info("配置文件保存成功")
        return True
    except Exception as e:
        logger.error(f"保存配置文件失败: {e}")
        return False


def load_api_keys() -> Dict[str, str]:
    """加载 API Keys"""
    ensure_config_dirs()
    
    if os.path.exists(CLI_API_KEYS_FILE):
        try:
            with open(CLI_API_KEYS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载 API Keys 失败: {e}")
    
    return {}


def save_api_keys(api_keys: Dict[str, str]) -> bool:
    """保存 API Keys"""
    ensure_config_dirs()
    
    try:
        with open(CLI_API_KEYS_FILE, "w") as f:
            json.dump(api_keys, f, indent=2)
        logger.info("API Keys 保存成功")
        return True
    except Exception as e:
        logger.error(f"保存 API Keys 失败: {e}")
        return False


def create_zeroclaw_config(config_name: str, provider: str, api_key: str) -> tuple[bool, str]:
    """创建 ZeroClaw 配置文件"""
    ensure_config_dirs()
    
    config_path = os.path.join(ZEROCLAW_CONFIG_DIR, f"{config_name}.toml")
    
    # ZeroClaw 配置模板
    config_template = f"""
# ZeroClaw 配置文件: {config_name}

[agent]
name = "ZeroClaw Agent"
description = "AI 助手代理"

[model]
provider = "{provider}"
api_key = "{api_key}"
model = "default"
temperature = 0.7
max_tokens = 2000

[memory]
enabled = true
max_entries = 1000

[tools]
enabled = ["shell", "file", "browser"]

[security]
allowlist = []
restricted_paths = []
"""
    
    try:
        with open(config_path, "w") as f:
            f.write(config_template.strip())
        logger.info(f"创建 ZeroClaw 配置文件: {config_path}")
        return True, f"配置文件创建成功: {config_path}"
    except Exception as e:
        logger.error(f"创建配置文件失败: {e}")
        return False, str(e)


def list_configs() -> List[str]:
    """列出所有配置文件"""
    ensure_config_dirs()
    configs = load_cli_configs()
    return list(configs.get("configs", {}).keys())


def delete_config(config_name: str) -> tuple[bool, str]:
    """删除配置文件"""
    cli_configs = load_cli_configs()
    
    # 从 CLI 配置中删除
    if config_name in cli_configs.get("configs", {}):
        del cli_configs["configs"][config_name]
        save_cli_configs(cli_configs)
    
    # 删除 ZeroClaw 配置文件
    config_path = os.path.join(ZEROCLAW_CONFIG_DIR, f"{config_name}.toml")
    if os.path.exists(config_path):
        try:
            os.remove(config_path)
            logger.info(f"删除配置文件: {config_path}")
            return True, "配置文件删除成功"
        except Exception as e:
            return False, f"删除配置文件失败: {e}"
    
    return False, "配置文件不存在"


def update_provider(provider: str) -> tuple[bool, str]:
    """切换 Provider"""
    supported_providers = ["openai", "anthropic", "openrouter", "deepseek"]
    
    if provider not in supported_providers:
        return False, f"不支持的 Provider: {provider}，支持: {', '.join(supported_providers)}"
    
    cli_configs = load_cli_configs()
    cli_configs["default_provider"] = provider
    save_cli_configs(cli_configs)
    
    logger.info(f"切换 Provider 为: {provider}")
    return True, f"Provider 切换成功: {provider}"


def config_manage_node(
    state: ConfigManageInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ConfigManageOutput:
    """
    title: 配置管理
    desc: 管理配置文件、API Keys 和 Provider
    """
    ctx = runtime.context
    
    logger.info(f"配置管理操作: {state.sub_action}")
    
    cli_configs = load_cli_configs()
    api_keys = load_api_keys()
    success = False
    message = ""
    
    if state.sub_action == "create":
        # 创建新配置
        if not state.config_name:
            return ConfigManageOutput(
                success=False,
                config_list=list_configs(),
                current_config=cli_configs.get("current_config", ""),
                api_keys=api_keys,
                current_provider=cli_configs.get("default_provider", ""),
                message="配置名称不能为空"
            )
        
        provider = state.provider or cli_configs.get("default_provider", "openai")
        api_key = state.api_key or api_keys.get(provider, "")
        
        if not api_key:
            return ConfigManageOutput(
                success=False,
                config_list=list_configs(),
                current_config=cli_configs.get("current_config", ""),
                api_keys=api_keys,
                current_provider=cli_configs.get("default_provider", ""),
                message=f"Provider {provider} 的 API Key 未设置"
            )
        
        # 创建配置文件
        create_success, create_msg = create_zeroclaw_config(
            state.config_name, provider, api_key
        )
        
        if create_success:
            cli_configs["configs"][state.config_name] = {
                "provider": provider,
                "created_at": str(logger.handlers[0].formatter.formatTime(logger.handlers[0].formatter.converter())) if logger.handlers else ""
            }
            cli_configs["current_config"] = state.config_name
            save_cli_configs(cli_configs)
            success = True
            message = f"配置 '{state.config_name}' 创建成功"
        else:
            success = False
            message = f"配置创建失败: {create_msg}"
    
    elif state.sub_action == "list":
        # 列出所有配置
        config_list = list_configs()
        success = True
        message = f"找到 {len(config_list)} 个配置: {', '.join(config_list) if config_list else '无'}"
    
    elif state.sub_action == "load":
        # 加载指定配置
        if not state.config_name:
            return ConfigManageOutput(
                success=False,
                config_list=list_configs(),
                current_config=cli_configs.get("current_config", ""),
                api_keys=api_keys,
                current_provider=cli_configs.get("default_provider", ""),
                message="配置名称不能为空"
            )
        
        if state.config_name not in list_configs():
            return ConfigManageOutput(
                success=False,
                config_list=list_configs(),
                current_config=cli_configs.get("current_config", ""),
                api_keys=api_keys,
                current_provider=cli_configs.get("default_provider", ""),
                message=f"配置 '{state.config_name}' 不存在"
            )
        
        cli_configs["current_config"] = state.config_name
        save_cli_configs(cli_configs)
        success = True
        message = f"已加载配置: {state.config_name}"
    
    elif state.sub_action == "delete":
        # 删除配置
        if not state.config_name:
            return ConfigManageOutput(
                success=False,
                config_list=list_configs(),
                current_config=cli_configs.get("current_config", ""),
                api_keys=api_keys,
                current_provider=cli_configs.get("default_provider", ""),
                message="配置名称不能为空"
            )
        
        success, message = delete_config(state.config_name)
        
        # 如果删除的是当前配置，切换到默认
        if success and state.config_name == cli_configs.get("current_config"):
            configs = list_configs()
            if configs:
                cli_configs["current_config"] = configs[0]
                save_cli_configs(cli_configs)
    
    elif state.sub_action == "update_api_key":
        # 更新 API Key
        if not state.provider or not state.api_key:
            return ConfigManageOutput(
                success=False,
                config_list=list_configs(),
                current_config=cli_configs.get("current_config", ""),
                api_keys=api_keys,
                current_provider=cli_configs.get("default_provider", ""),
                message="Provider 和 API Key 都不能为空"
            )
        
        api_keys[state.provider] = state.api_key
        save_api_keys(api_keys)
        success = True
        message = f"API Key 更新成功: {state.provider}"
    
    elif state.sub_action == "switch_provider":
        # 切换 Provider
        success, message = update_provider(state.provider)
    
    else:
        message = f"不支持的操作: {state.sub_action}"
    
    return ConfigManageOutput(
        success=success,
        config_list=list_configs(),
        current_config=cli_configs.get("current_config", ""),
        api_keys=api_keys,
        current_provider=cli_configs.get("default_provider", ""),
        message=message
    )
