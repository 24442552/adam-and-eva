#!/usr/bin/env python3
"""
Claude 思考链查看器 (官方 Extended / Adaptive Thinking)

功能:
  - 通过官方 API 开启思考链, 实时流式打印「思考过程」和「最终回答」
  - 自动适配新旧模型: 新模型走 adaptive thinking + effort, 旧模型走 budget_tokens
  - 多轮对话: 交互模式下自动携带上下文
  - --raw: 额外输出完整 JSON 响应

用法:
  1. pip install -r requirements.txt
  2. cp .env.example .env  然后在 .env 里填入 ANTHROPIC_API_KEY
  3. python view_thinking.py                      # 进入交互模式 (多轮上下文)
     python view_thinking.py "你的问题"            # 单次提问
     python view_thinking.py -m claude-opus-4-5 -e max "你的问题"
     python view_thinking.py --raw "你的问题"      # 附带完整 JSON

交互模式内命令:
  clear   清空上下文 (开始新会话)
  q/exit  退出

注意:
  - Claude 4+ 返回的思考是「摘要版」, 并非逐字原始思考。
  - 计费按内部完整思考 token 计算, 即使只返回摘要。
  - 多轮上下文只回传「回答文本」, 不回传思考块 (避免签名校验问题)。
"""

import argparse
import os
import sys

from dotenv import load_dotenv

try:
    from anthropic import Anthropic
except ImportError:
    sys.exit("缺少依赖, 请先运行: pip install -r requirements.txt")


# 使用 budget_tokens (手动扩展思考) 的旧模型前缀。其余模型默认走 adaptive。
LEGACY_BUDGET_MODELS = (
    "claude-3-7-sonnet",
    "claude-opus-4-0",
    "claude-opus-4-1",
    "claude-opus-4-5",
    "claude-sonnet-4-0",
    "claude-sonnet-4-5",
    "claude-haiku-4-5",
)

DEFAULT_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-4-8")


def uses_legacy_budget(model: str) -> bool:
    return any(model.startswith(prefix) for prefix in LEGACY_BUDGET_MODELS)


def build_kwargs(model: str, effort: str, budget: int, messages: list) -> dict:
    kwargs = {
        "model": model,
        "max_tokens": 16000,
        "messages": messages,
    }
    if uses_legacy_budget(model):
        # 旧模型: 手动预算式扩展思考
        kwargs["thinking"] = {"type": "enabled", "budget_tokens": budget}
    else:
        # 新模型: 自适应思考 + effort (effort 必须在 output_config 内)
        kwargs["thinking"] = {"type": "adaptive"}
        kwargs["output_config"] = {"effort": effort}
    return kwargs


def ask(
    client: Anthropic,
    model: str,
    effort: str,
    budget: int,
    messages: list,
    prompt: str,
    raw: bool = False,
) -> None:
    """发送一轮提问。messages 会被就地更新以维持多轮上下文。"""
    messages.append({"role": "user", "content": prompt})
    kwargs = build_kwargs(model, effort, budget, messages)

    mode = "budget_tokens" if uses_legacy_budget(model) else f"adaptive/effort={effort}"
    print(f"\n{'=' * 60}\n模型: {model}  |  思考模式: {mode}  |  轮次: {len(messages) // 2 + 1}\n{'=' * 60}")

    thinking_started = False
    final_message = None

    try:
        with client.messages.stream(**kwargs) as stream:
            for event in stream:
                if event.type == "content_block_start":
                    block_type = getattr(event.content_block, "type", None)
                    if block_type == "thinking":
                        print("\n【思考链】\n", flush=True)
                        thinking_started = True
                    elif block_type == "text":
                        print("\n\n【回答】\n", flush=True)
                elif event.type == "content_block_delta":
                    delta = event.delta
                    if getattr(delta, "type", None) == "thinking_delta":
                        print(delta.thinking, end="", flush=True)
                    elif getattr(delta, "type", None) == "text_delta":
                        print(delta.text, end="", flush=True)
            final_message = stream.get_final_message()
    except Exception as exc:  # noqa: BLE001
        print(f"\n[错误] 调用失败: {exc}")
        if not uses_legacy_budget(model):
            print("提示: 若该模型不支持 adaptive, 试试旧模型, 例如 -m claude-opus-4-5")
        messages.pop()  # 回滚失败的这轮 user 消息, 保持上下文干净
        return

    if not thinking_started:
        print("\n[提示] 本次未返回思考块 (可能被判定为简单问题, 可调高 effort 或换复杂问题)。")

    # 提取纯文本回答, 作为上下文回传 (不回传 thinking 块)
    answer_text = "".join(
        block.text for block in final_message.content if block.type == "text"
    )
    messages.append({"role": "assistant", "content": answer_text})

    if raw:
        print(f"\n\n{'-' * 60}\n【完整 JSON 响应】\n{'-' * 60}")
        print(final_message.model_dump_json(indent=2))

    print("\n")


def main() -> None:
    load_dotenv()
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("未找到 ANTHROPIC_API_KEY, 请复制 .env.example 为 .env 并填入 Key。")

    parser = argparse.ArgumentParser(description="查看 Claude 官方思考链")
    parser.add_argument("prompt", nargs="*", help="要提问的内容 (留空进入交互模式)")
    parser.add_argument("-m", "--model", default=DEFAULT_MODEL, help=f"模型 (默认 {DEFAULT_MODEL})")
    parser.add_argument(
        "-e", "--effort",
        default="high",
        choices=["low", "medium", "high", "xhigh", "max"],
        help="adaptive 思考强度 (仅新模型, 默认 high)",
    )
    parser.add_argument("-b", "--budget", type=int, default=10000, help="budget_tokens (仅旧模型, 默认 10000)")
    parser.add_argument("--raw", action="store_true", help="额外输出完整 JSON 响应")
    args = parser.parse_args()

    client = Anthropic()
    messages: list = []

    if args.prompt:
        ask(client, args.model, args.effort, args.budget, messages, " ".join(args.prompt), args.raw)
        return

    print("交互模式 (多轮上下文): 输入问题查看思考链; clear 清空上下文; q/exit 退出。")
    while True:
        try:
            prompt = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break
        low = prompt.lower()
        if low in {"q", "exit", "quit"}:
            print("再见。")
            break
        if low == "clear":
            messages.clear()
            print("[已清空上下文, 开始新会话]")
            continue
        if prompt:
            ask(client, args.model, args.effort, args.budget, messages, prompt, args.raw)


if __name__ == "__main__":
    main()
