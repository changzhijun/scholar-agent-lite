import time

import json
import os
import yaml
from pathlib import Path
from src.util import console_view as console
from src.util.package_manager import activate_packages
from src.util.paths import app_root


ROOT_DIR = app_root()
DEFAULT_CONFIG_PATH = ROOT_DIR / "config.yaml"


def _load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def apply_runtime_environment(config):
    """Expose optional integration secrets to tools without embedding them.

    Environment variables supplied by the operator take precedence over the
    local config file, which makes container and service deployment easier.
    """
    bocha_key = config.get("integrations", {}).get("bocha_api_key", "")
    if bocha_key:
        os.environ.setdefault("BOCHA_API_KEY", str(bocha_key))


def load_config(path=DEFAULT_CONFIG_PATH):
    config = _load_yaml(path)
    from src.plugins.mcp_config import load_servers, migrate_legacy
    migrate_legacy(Path(path), config)
    config['mcp_servers'] = load_servers(Path(path).parent / 'MCP' / 'mcp.yaml')
    function_tools_cfg = config.get("function_tools", {})
    function_tools_cfg["enabled"] = function_tools_cfg.get("enabled", True)
    config["function_tools"] = function_tools_cfg
    apply_runtime_environment(config)

    return config





def cli_main():
    """Run the terminal client without coupling maintenance commands to it."""
    from src.agent.agent_engine import CAgentEngine
    console.configure_output_encoding()
    import sys
    if os.name == 'nt' and sys.stdin.isatty() and console.interactive() and '--cli' not in sys.argv:
        from src.util.tui import Workbench
        os.chdir(ROOT_DIR)
        Workbench(CAgentEngine, load_config()).run()
        return
    console.type_print(console.format_message("SYSTEM / 正在连接模型与工具…"))
    os.chdir(ROOT_DIR)

    # Agent construction initializes the model, tools, skills, and memory.
    config = load_config()
    agent = CAgentEngine(config)

    # The terminal and WebUI share this engine; only presentation differs.
    console.type_print(console.format_startup_banner(
        config,
        tool_count=len(agent.registry_tool._tools),
        skill_count=len(getattr(agent.skill_loader, "skills", [])),
    ), end="")


    console.type_print(console.paint("  READY ● 输入任务开始探索；/help 查看命令。\n", console.GREEN))
    try:
        while True:
            try:
                user_input = input(console.input_prompt()).strip()
            except (EOFError, KeyboardInterrupt):
                console.type_print("\n再见")
                break

            if user_input.lower() in ("exit", "quit"):
                console.type_print("再见")
                break
            if not user_input:
                continue
            if user_input == '/help':
                console.type_print(console.format_card('COMMAND CENTER',
                    '/tools                   查看工具\n/skills                  查看技能\n'
                    '/tool <名称> <JSON参数>   直接调用工具\n'
                    '/skill <名称> <任务>      指定技能\nexit / quit              退出程序'))
                continue
            if user_input == "/skills":
                skills = agent.skill_loader.list_for_selection()
                if not skills:
                    console.type_print("当前没有可用的 Skill。\n")
                else:
                    console.type_print("可用 Skills：\n")
                    for skill in skills:
                        console.type_print(f"- {skill['name']}: {skill.get('description', '')}\n")
                continue
            if user_input == "/tools":
                tools_text = agent.registry_tool.describe().strip()
                console.type_print(f"可用 Tools：\n{tools_text or '当前没有可用的 Tool。'}\n")
                continue
            if user_input.startswith("/tool "):
                command_parts = user_input.split(maxsplit=2)
                tool_name = command_parts[1]
                if tool_name not in agent.registry_tool._tools:
                    console.type_print(f"未知 Tool：{tool_name}。输入 /tools 查看可用工具。\n")
                    continue
                try:
                    tool_args = json.loads(command_parts[2]) if len(command_parts) > 2 else {}
                    if not isinstance(tool_args, dict):
                        raise ValueError("参数必须是 JSON 对象")
                except (json.JSONDecodeError, ValueError) as e:
                    console.type_print(f"Tool 参数错误：{e}\n用法：/tool <工具名> <JSON参数>\n")
                    continue
                console.type_print(console.format_execution_header(f'TOOL / {tool_name}', color=console.MAGENTA))
                started = time.monotonic()
                tool_result = agent.registry_tool.run(tool_name, tool_args)
                console.type_print(console.format_card(
                    f'Tool {tool_name} 执行结果 · {time.monotonic()-started:.1f}s', tool_result))
                continue
            forced_skill_name = None
            if user_input.startswith("/skill "):
                command_parts = user_input.split(maxsplit=2)
                if len(command_parts) < 3 or not command_parts[2].strip():
                    console.type_print("用法：/skill <Skill名称> <任务描述>\n")
                    continue
                forced_skill_name = command_parts[1]
                user_input = command_parts[2].strip()
            if user_input in ("/skill", "/tool"):
                suffix = "<任务描述>" if user_input == "/skill" else "<JSON参数>"
                console.type_print(f"用法：{user_input} <名称> {suffix}\n")
                continue
            # The WebUI consumes the same work through structured events;
            # terminal mode prints the yielded compatibility chunks directly.
            for chunk in agent.run_main_loop(user_input, forced_skill_name=forced_skill_name):
                console.type_print(chunk, end="")
            console.type_print("\n")  # 回复结束后换行
    finally:
        agent._close()  # Always close model and MCP network clients.
        console.type_print(console.format_message("🔌 Shutdown\nScholar Agent 已关闭"), end="")


def main():
    import sys
    activate_packages()
    if len(sys.argv) > 1 and sys.argv[1] == '--install-package':
        console.configure_output_encoding()
        if len(sys.argv) != 3:
            print('Usage: --install-package PACKAGE')
            raise SystemExit(2)
        from src.util.package_manager import run_installer
        try:
            code = run_installer(sys.argv[2])
        except Exception as error:
            print(f'安装失败: {type(error).__name__}: {error}')
            code = 1
        raise SystemExit(code)
    cli_main()


if __name__ == "__main__":
    main()
