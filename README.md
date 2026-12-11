# Scholar Agent Lite

从 Scholar Agent 提取的命令行核心版本，支持兼容 OpenAI Chat Completions 的模型、流式输出、生成与评价循环、任务状态、记忆、本地工具、Skill 与 Streamable HTTP MCP。

不包含 WebUI、桌面打包、个人配置、历史会话、数据库或用户工作区。保留核心内部模块及其文档工具兼容资源，避免抽取时破坏执行依赖。

## 快速开始

需要 Python 3.10 或更新版本。模型须支持流式 Chat Completions 和 JSON 输出。

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell 使用：.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

将 `config.example.yaml` 复制为 `config.yaml`，填写自己的模型名称、base_url 与 api_key。base_url 包含接口前缀（通常为 /v1），不要包含 /chat/completions。然后运行：

```bash
python application.py --cli
```

输入 `/tools` 查看工具，`/skills` 查看技能，`/skill example-summary 待摘要的文本` 使用示例技能，`exit` 退出。

## 目录

- `application.py`：命令行入口。
- `src/agent`：模型客户端、执行与评价、记忆和状态管理。
- `src/plugins`：本地工具与 MCP 客户端。
- `src/skills`：技能发现、加载和包内工具。
- `src/util`：路径、上下文、文档等共享模块。
- `SKILLS`：仅包含一个无个人信息的示例技能。
- `MCP/mcp.yaml`：默认空服务列表，可填写 id、name、enabled、transport: streamable_http、url、timeout 和 headers。

基础对话无需 Office。Word/PPT 转换等可选工具需要 LibreOffice 和中文字体；Windows 的 PowerPoint 自动化需要安装 Microsoft PowerPoint。网页浏览工具可能需要本机浏览器。缺少外部软件时不要将这些可选工具视为已验证可用。

## 数据与发布

执行会生成工作区、记忆或诊断资料，部分沿用 `webui/state` 路径；这只是存储目录，本版本不包含 Web 服务。上述运行数据已加入 .gitignore。工具能够读取文件、访问网络和安装依赖，请在可信的隔离环境中执行任务。

本目录是 GitHub 仓库的根目录内容，可单独初始化仓库后提交。不要提交填写后的 config.yaml、MCP 凭据或运行数据。未附加开源许可证：发布者应确认代码和资源权属后选择许可证。本次整理不代表已上传 GitHub。

## 验证范围

交付前检查 Python 语法、配置解析、核心引擎初始化、示例技能加载和命令行启动退出。不使用私人 API Key，不进行付费模型请求；真实模型输出与可选外部工具需要部署者配置后验证。
