"""
ZeroClaw CLI 管理工具的状态定义
"""
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field


# ============================================================================
# 全局状态
# ============================================================================
class GlobalState(BaseModel):
    """全局状态定义，包含工作流运行过程中的所有共享数据"""
    # 安装状态
    rust_installed: bool = Field(default=False, description="Rust 环境是否已安装")
    zeroclaw_installed: bool = Field(default=False, description="ZeroClaw 是否已安装")
    zeroclaw_path: str = Field(default="", description="ZeroClaw 安装路径")
    zeroclaw_version: str = Field(default="", description="ZeroClaw 版本号")
    
    # 配置信息
    current_config: str = Field(default="default", description="当前使用的配置文件名")
    api_keys: Dict[str, str] = Field(default={}, description="API Key 存储字典")
    providers: List[str] = Field(default=[], description="可用的 Provider 列表")
    current_provider: str = Field(default="", description="当前使用的 Provider")
    
    # 实例管理
    instances: Dict[str, Dict[str, Any]] = Field(default={}, description="ZeroClaw 实例列表")
    current_instance: str = Field(default="", description="当前操作的实例名称")
    
    # 定时任务
    scheduled_tasks: List[Dict[str, Any]] = Field(default=[], description="已配置的定时任务列表")
    
    # 网关状态
    gateway_running: bool = Field(default=False, description="网关是否在运行")
    gateway_port: int = Field(default=8080, description="网关端口")
    gateway_url: str = Field(default="", description="网关访问 URL")
    
    # 日志和监控
    log_path: str = Field(default="", description="日志文件路径")
    recent_logs: List[str] = Field(default=[], description="最近日志记录")
    system_status: Dict[str, Any] = Field(default={}, description="系统状态信息")
    
    # CLI 交互（简化版）
    user_input: str = Field(default="", description="用户输入")
    command: str = Field(default="", description="用户命令（兼容）")
    
    # 对话模式和 AI
    use_openai_api: bool = Field(default=False, description="是否使用 OpenAI API")
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    conversation_history: List[Dict[str, str]] = Field(default=[], description="对话历史")


# ============================================================================
# 工作流输入输出
# ============================================================================
class GraphInput(BaseModel):
    """工作流输入"""
    command: str = Field(default="", description="用户命令")


class GraphOutput(BaseModel):
    """工作流输出"""
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="操作结果消息")
    result: Dict[str, Any] = Field(default={}, description="操作结果数据")
    response: str = Field(default="", description="AI 响应")


# ============================================================================
# 节点 1: ZeroClaw 安装节点
# ============================================================================
class InstallInput(BaseModel):
    """安装节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="install", description="高层操作类型"
    )
    install_rust: bool = Field(default=False, description="是否安装 Rust 环境")
    install_mode: Literal["source", "binary"] = Field(default="binary", description="安装方式：源码编译或二进制")
    force_reinstall: bool = Field(default=False, description="是否强制重新安装")


class InstallOutput(BaseModel):
    """安装节点输出"""
    rust_installed: bool = Field(..., description="Rust 是否安装成功")
    zeroclaw_installed: bool = Field(..., description="ZeroClaw 是否安装成功")
    zeroclaw_path: str = Field(..., description="ZeroClaw 安装路径")
    version: str = Field(..., description="ZeroClaw 版本号")
    message: str = Field(..., description="安装结果消息")


# ============================================================================
# 节点 2: 配置管理节点
# ============================================================================
class ConfigManageInput(BaseModel):
    """配置管理节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="config", description="高层操作类型"
    )
    sub_action: Literal["create", "list", "load", "delete", "update_api_key", "switch_provider"] = Field(
        default="list", description="配置操作子类型"
    )
    config_name: str = Field(default="", description="配置名称")
    api_key: str = Field(default="", description="API Key")
    provider: str = Field(default="", description="Provider 名称（如 openai, anthropic）")


class ConfigManageOutput(BaseModel):
    """配置管理节点输出"""
    success: bool = Field(..., description="操作是否成功")
    config_list: List[str] = Field(default=[], description="可用配置文件列表")
    current_config: str = Field(..., description="当前配置文件名")
    api_keys: Dict[str, str] = Field(default={}, description="API Keys")
    current_provider: str = Field(..., description="当前 Provider")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 3: 实例管理节点
# ============================================================================
class InstanceManageInput(BaseModel):
    """实例管理节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="instance", description="高层操作类型"
    )
    sub_action: Literal["create", "start", "stop", "list", "delete", "status"] = Field(
        default="list", description="实例操作子类型"
    )
    instance_name: str = Field(default="", description="实例名称")
    config_name: str = Field(default="", description="使用的配置文件名")
    port: int = Field(default=0, description="实例端口（0 表示随机端口）")


class InstanceManageOutput(BaseModel):
    """实例管理节点输出"""
    success: bool = Field(..., description="操作是否成功")
    instances: Dict[str, Dict[str, Any]] = Field(default={}, description="实例列表")
    current_instance: str = Field(..., description="当前实例名称")
    instance_status: str = Field(default="", description="实例状态")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 4: 定时任务节点
# ============================================================================
class SchedulerInput(BaseModel):
    """定时任务节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="scheduler", description="高层操作类型"
    )
    sub_action: Literal["add", "list", "remove", "enable", "disable", "run_now"] = Field(
        default="list", description="定时任务操作子类型"
    )
    task_name: str = Field(default="", description="任务名称")
    cron_expression: str = Field(default="", description="Cron 表达式")
    command: str = Field(default="", description="要执行的命令")
    instance_name: str = Field(default="", description="关联的实例名称")


class SchedulerOutput(BaseModel):
    """定时任务节点输出"""
    success: bool = Field(..., description="操作是否成功")
    tasks: List[Dict[str, Any]] = Field(default=[], description="定时任务列表")
    task_status: str = Field(default="", description="任务状态")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 5: Webhook/API 集成节点
# ============================================================================
class GatewayInput(BaseModel):
    """网关节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="gateway", description="高层操作类型"
    )
    sub_action: Literal["start", "stop", "status", "restart"] = Field(
        default="status", description="网关操作子类型"
    )
    port: int = Field(default=8080, description="网关端口")
    bind_address: str = Field(default="127.0.0.1", description="绑定地址")
    instance_name: str = Field(default="", description="关联的实例名称")


class GatewayOutput(BaseModel):
    """网关节点输出"""
    success: bool = Field(..., description="操作是否成功")
    running: bool = Field(..., description="网关是否在运行")
    port: int = Field(..., description="网关端口")
    url: str = Field(..., description="网关访问 URL")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 6: 日志监控节点
# ============================================================================
class MonitorInput(BaseModel):
    """监控节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="monitor", description="高层操作类型"
    )
    sub_action: Literal["logs", "status", "metrics", "tail"] = Field(
        default="status", description="监控操作子类型"
    )
    instance_name: str = Field(default="", description="实例名称")
    lines: int = Field(default=100, description="读取日志行数")
    follow: bool = Field(default=False, description="是否持续跟踪日志")


class MonitorOutput(BaseModel):
    """监控节点输出"""
    success: bool = Field(..., description="操作是否成功")
    logs: List[str] = Field(default=[], description="日志内容")
    status: Dict[str, Any] = Field(default={}, description="实例状态信息")
    metrics: Dict[str, Any] = Field(default={}, description="性能指标")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 1: CLI 输入界面（简化版）
# ============================================================================
class CLIInput(BaseModel):
    """CLI 节点输入"""
    command: str = Field(default="", description="用户输入的命令")


class CLIOutput(BaseModel):
    """CLI 节点输出"""
    success: bool = Field(..., description="操作是否成功")
    menu_display: str = Field(..., description="菜单显示内容")
    action: str = Field(..., description="操作类型（总是 smart_agent）")
    parameters: Dict[str, Any] = Field(default={}, description="参数")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 8: 命令执行节点
# ============================================================================
class CommandExecutorInput(BaseModel):
    """命令执行器输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="command", description="高层操作类型"
    )
    sub_action: Literal["execute", "batch", "history", "system_info", "check_sudo", "clear_history"] = Field(
        default="system_info", description="命令执行子操作"
    )
    command: str = Field(default="", description="要执行的命令")
    commands: List[str] = Field(default=[], description="批量执行的命令列表")
    use_sudo: bool = Field(default=False, description="是否使用 sudo")
    force_root: bool = Field(default=True, description="是否强制使用 root 权限")
    timeout: int = Field(default=300, description="超时时间（秒）")
    work_dir: str = Field(default="", description="工作目录")
    env_vars: Dict[str, str] = Field(default={}, description="环境变量")
    stop_on_error: bool = Field(default=True, description="批量执行时遇到错误是否停止")


class CommandExecutorOutput(BaseModel):
    """命令执行器输出"""
    success: bool = Field(..., description="操作是否成功")
    results: List[Dict[str, Any]] = Field(default=[], description="执行结果列表")
    system_info: Dict[str, Any] = Field(default={}, description="系统信息")
    history: List[Dict[str, Any]] = Field(default=[], description="命令历史")
    message: str = Field(..., description="操作结果消息")


# ============================================================================
# 节点 10: 对话理解节点
# ============================================================================
class ConversationInput(BaseModel):
    """对话理解节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "agent", "conversation", "exit"] = Field(
        default="conversation", description="高层操作类型"
    )
    user_input: str = Field(default="", description="用户的自然语言输入")
    conversation_mode: bool = Field(default=False, description="是否启用对话模式")
    use_openai_api: bool = Field(default=False, description="是否使用 OpenAI API")
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    rust_installed: bool = Field(default=False, description="Rust 是否已安装")
    zeroclaw_installed: bool = Field(default=False, description="ZeroClaw 是否已安装")
    zeroclaw_path: str = Field(default="", description="ZeroClaw 安装路径")
    zeroclaw_version: str = Field(default="", description="ZeroClaw 版本号")
    current_config: str = Field(default="", description="当前配置")
    instances: Dict[str, Dict[str, Any]] = Field(default={}, description="实例列表")


class ConversationOutput(BaseModel):
    """对话理解节点输出"""
    intent: str = Field(..., description="用户意图")
    action: str = Field(..., description="具体操作")
    parameters: Dict[str, Any] = Field(default={}, description="操作参数")
    response: str = Field(..., description="给用户的回复")
    need_confirmation: bool = Field(default=False, description="是否需要用户确认")
    next_steps: str = Field(default="", description="后续步骤描述")


# ============================================================================
# 节点 9: AI Agent 节点（智能规划、执行、测试）
# ============================================================================
class AgentInput(BaseModel):
    """AI Agent 节点输入"""
    action: Literal["install", "config", "instance", "scheduler", "gateway", "monitor", "command", "conversation", "agent", "exit"] = Field(
        default="agent", description="高层操作类型"
    )
    mode: Literal["plan", "execute", "auto"] = Field(
        default="auto", description="Agent 模式：plan=仅规划, execute=仅执行已有计划, auto=自动规划执行"
    )
    goal: str = Field(default="", description="用户目标/任务描述")
    context: str = Field(default="", description="上下文信息（可用工具、系统状态等）")
    plan: List[Dict[str, Any]] = Field(default=[], description="已有的执行计划（execute 模式使用）")
    continue_on_error: bool = Field(default=False, description="遇到错误是否继续执行")
    auto_replan: bool = Field(default=True, description="失败时是否自动重新规划")


class AgentOutput(BaseModel):
    """AI Agent 节点输出"""
    success: bool = Field(..., description="任务是否成功")
    plan: List[Dict[str, Any]] = Field(default=[], description="执行计划")
    execution_results: List[Dict[str, Any]] = Field(default=[], description="执行结果列表")
    verification_results: List[Dict[str, Any]] = Field(default=[], description="验证结果列表")
    message: str = Field(..., description="任务结果消息")


# ============================================================================
# 节点 11: 智能 ZeroClaw 助手（核心控制器）
# ============================================================================
class SmartAgentInput(BaseModel):
    """智能助手节点输入"""
    command: str = Field(default="", description="用户命令（从 GlobalState 传入）")
    user_input: str = Field(default="", description="用户的自然语言输入")
    use_openai_api: bool = Field(default=False, description="是否使用 OpenAI API")
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    rust_installed: bool = Field(default=False, description="Rust 是否已安装")
    zeroclaw_installed: bool = Field(default=False, description="ZeroClaw 是否已安装")
    zeroclaw_path: str = Field(default="", description="ZeroClaw 安装路径")
    zeroclaw_version: str = Field(default="", description="ZeroClaw 版本号")
    current_config: str = Field(default="", description="当前配置")
    instances: Dict[str, Dict[str, Any]] = Field(default={}, description="实例列表")
    gateway_running: bool = Field(default=False, description="网关是否运行")
    gateway_port: int = Field(default=8080, description="网关端口")
    scheduled_tasks: List[Dict[str, Any]] = Field(default=[], description="定时任务列表")
    conversation_history: List[Dict[str, str]] = Field(default=[], description="对话历史")


class SmartAgentOutput(BaseModel):
    """智能助手节点输出"""
    intent: str = Field(..., description="用户意图")
    action: str = Field(..., description="具体操作")
    parameters: Dict[str, Any] = Field(default={}, description="操作参数")
    response: str = Field(..., description="给用户的回复")
    need_confirmation: bool = Field(default=False, description="是否需要用户确认")
    should_execute: bool = Field(default=False, description="是否执行操作")
    executed: bool = Field(default=False, description="是否已执行")
    execution_result: Dict[str, Any] = Field(default={}, description="执行结果")
    message: str = Field(..., description="最终消息")
