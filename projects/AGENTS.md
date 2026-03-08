# ZeroClaw 智能助手 - 项目文档

## 项目概述
- **名称**: ZeroClaw 智能助手
- **核心理念**: CLI 是外衣，ZeroClaw 是身体 🦊
- **功能**: 提供智能的 ZeroClaw 管理能力，通过自然语言交互

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 配置文件 |
|-------|---------|------|---------|---------|
| cli | `nodes/cli_node.py` | task | 纯输入界面，收集用户输入 | - |
| smart_agent | `nodes/smart_agent_node.py` | agent | 核心控制器，对话理解和执行 | `config/smart_agent_cfg.json` |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 架构设计

### 核心理念
```
CLI 节点（外衣）→ Smart Agent 节点（大脑）→ ZeroClaw 系统（身体）
```

### 各层职责
1. **CLI 节点**: 纯输入界面，不包含业务逻辑
2. **Smart Agent 节点**: 智能控制器，理解意图，执行操作
3. **ZeroClaw 系统**: 被控制对象，提供核心功能

## 智能助手功能

### 支持的操作
1. **install** - 安装 ZeroClaw
2. **config** - 配置管理
3. **instance** - 实例管理
4. **scheduler** - 定时任务
5. **gateway** - 网关管理
6. **monitor** - 监控
7. **command** - 执行命令
8. **system** - 系统信息

### 对话示例

#### 示例 1：查询状态
```
你: 系统怎么样？
助手: 我来查看系统状态...
     ZeroClaw: 未安装
     Rust 环境: 未安装
     需要我先为您安装 ZeroClaw 吗？(y/n)
```

#### 示例 2：创建实例
```
你: 帮我创建一个名为 test 的实例
助手: 好的，我将创建一个名为 test 的实例。需要我继续吗？(y/n)
你: y
助手: 正在创建实例 test... 创建成功！实例 PID: 12345
```

#### 示例 3：启动网关
```
你: 启动网关
助手: 好的，我将启动网关。默认端口 8080，需要修改吗？(y/n)
你: n
助手: 网关已在端口 8080 启动成功！
```

## 配置说明

### Smart Agent 配置
文件位置: `config/smart_agent_cfg.json`

```json
{
  "config": {
    "model": "doubao-seed-2-0-pro-260215",
    "temperature": 0.7,
    "top_p": 0.95,
    "max_completion_tokens": 4096,
    "thinking": "disabled"
  },
  "sp": "系统提示词...",
  "up": "用户提示词模板..."
}
```

### 使用自定义 OpenAI API
```python
# 在调用时传入 API Key
smart_agent_node(
    state=SmartAgentInput(
        user_input="创建实例",
        use_openai_api=True,
        openai_api_key="sk-..."
    ),
    ...
)
```

## 状态定义

### GlobalState
包含系统状态、配置、实例、网关等信息。

### SmartAgentInput
- user_input: 用户输入
- use_openai_api: 是否使用 OpenAI API
- openai_api_key: API Key
- 系统状态字段（rust_installed, zeroclaw_installed, instances 等）

### SmartAgentOutput
- intent: 用户意图
- action: 执行的操作
- parameters: 操作参数
- response: AI 响应
- need_confirmation: 是否需要确认
- should_execute: 是否执行
- executed: 是否已执行
- execution_result: 执行结果

## 数据存储结构
```
├── config/
│   └── smart_agent_cfg.json   # 智能助手配置
├── data/
│   └── ai_agent/
│       └── tasks.json         # 任务历史
└── logs/                       # 日志文件
```

## 使用示例

### 基础使用
```python
from graphs.graph import main_graph

# 调用工作流
result = main_graph.invoke({
    "command": "查看系统状态"
})

print(result["response"])
```

### 交互式使用
```python
from graphs.graph import main_graph

print("欢迎使用 ZeroClaw 智能助手！")

while True:
    user_input = input("\n您: ")
    if user_input.lower() in ["exit", "quit", "退出"]:
        break
    
    result = main_graph.invoke({"command": user_input})
    print(f"\n助手: {result['response']}")
```

## 测试

### 测试用例
1. ✅ 查询状态 - "系统怎么样？"
2. ✅ 创建实例 - "创建一个名为 test 的实例"
3. ✅ 退出 - "exit"

### 测试结果
所有测试通过 ✅

## 扩展开发

### 添加新操作
1. 在 `smart_agent_node.py` 的 `execute_action` 中添加
2. 更新 `smart_agent_cfg.json` 的系统提示词
3. 更新状态定义（如需要）

### 增强对话能力
1. 优化系统提示词
2. 添加更多示例
3. 增强上下文理解

## 文档

- `docs/architecture.md` - 架构设计说明
- `docs/conversation_mode.md` - 对话模式说明（旧版）

## 版本历史

### v2.0 (当前版本)
- ✨ 重构架构：Smart Agent 成为核心控制器
- ✨ CLI 改为纯输入界面
- ✨ 融合对话理解和执行
- ✨ 支持自定义 OpenAI API

### v1.0
- ✨ 初始版本
- ✨ 基础 CLI 功能
- ✨ AI Agent 独立工具

## 相关链接
- ZeroClaw 官网: https://zeroclaw.ai
- LangGraph 文档: https://langchain-ai.github.io/langgraph/
