import json
import os

from openai import OpenAI


class TextBlock:
    """Текстовый блок — аналог anthropic TextBlock."""

    def __init__(self, text: str):
        self.type = "text"
        self.text = text


class ToolUseBlock:
    """Блок вызова инструмента — аналог anthropic ToolUseBlock."""

    def __init__(self, tool_call_id: str, name: str, arguments: str):
        self.type = "tool_use"
        self.id = tool_call_id
        self.name = name
        self.input = json.loads(arguments) if arguments else {}


class Message:
    """Ответ модели — аналог anthropic Message."""

    def __init__(self, content: list, stop_reason: str = "end_turn"):
        self.content = content
        self.stop_reason = stop_reason


class DeepSeek:
    """Обёртка над DeepSeek API с тем же интерфейсом, что у Claude."""

    def __init__(self, model: str):
        self.client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY", ""),
            base_url="https://api.deepseek.com",
        )
        self.model = model

    def add_user_message(self, messages: list, message):
        user_message = {
            "role": "user",
            "content": message.content
            if isinstance(message, Message)
            else message,
        }
        messages.append(user_message)

    def add_assistant_message(self, messages: list, message):
        if isinstance(message, Message):
            content = []
            for block in message.content:
                if block.type == "text":
                    content.append({"type": "text", "text": block.text})
                elif block.type == "tool_use":
                    content.append(
                        {
                            "type": "tool_use",
                            "id": block.id,
                            "name": block.name,
                            "input": block.input,
                        }
                    )
            messages.append({"role": "assistant", "content": content})
        else:
            messages.append({"role": "assistant", "content": message})

    def text_from_message(self, message: Message):
        return "\n".join(
            [block.text for block in message.content if block.type == "text"]
        )

    def _convert_history(self, messages: list, system=None) -> list:
        """Переводит историю в формате Anthropic в формат OpenAI/DeepSeek."""
        openai_messages = []
        if system:
            openai_messages.append({"role": "system", "content": system})

        for msg in messages:
            role = msg["role"]
            content = msg["content"]

            if role == "user":
                if isinstance(content, str):
                    openai_messages.append({"role": "user", "content": content})
                elif isinstance(content, list):
                    for block in content:
                        if (
                            isinstance(block, dict)
                            and block.get("type") == "tool_result"
                        ):
                            openai_messages.append(
                                {
                                    "role": "tool",
                                    "tool_call_id": block["tool_use_id"],
                                    "content": block.get("content", ""),
                                }
                            )
                        else:
                            text = (
                                block["text"]
                                if isinstance(block, dict)
                                else block.text
                            )
                            openai_messages.append(
                                {"role": "user", "content": text}
                            )
                else:
                    openai_messages.append(
                        {"role": "user", "content": str(content)}
                    )

            elif role == "assistant":
                if isinstance(content, str):
                    openai_messages.append(
                        {"role": "assistant", "content": content}
                    )
                else:
                    text_parts = []
                    tool_calls = []
                    for block in content:
                        if block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                        elif block.get("type") == "tool_use":
                            tool_calls.append(
                                {
                                    "id": block["id"],
                                    "type": "function",
                                    "function": {
                                        "name": block["name"],
                                        "arguments": json.dumps(
                                            block.get("input", {}),
                                            ensure_ascii=False,
                                        ),
                                    },
                                }
                            )
                    assistant_message = {
                        "role": "assistant",
                        "content": "\n".join(text_parts) or None,
                    }
                    if tool_calls:
                        assistant_message["tool_calls"] = tool_calls
                    openai_messages.append(assistant_message)

        return openai_messages

    def chat(
        self,
        messages,
        system=None,
        temperature=1.0,
        stop_sequences=[],
        tools=None,
        thinking=False,
        thinking_budget=1024,
    ):
        params = {
            "model": self.model,
            "max_tokens": 8000,
            "messages": self._convert_history(messages, system=system),
            "temperature": temperature,
        }

        if stop_sequences:
            params["stop"] = stop_sequences

        if tools:
            params["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool.get("description") or "",
                        "parameters": tool.get("input_schema")
                        or {"type": "object", "properties": {}},
                    },
                }
                for tool in tools
            ]

        response = self.client.chat.completions.create(**params)
        choice = response.choices[0]
        message = choice.message

        content_blocks = []
        if message.content:
            content_blocks.append(TextBlock(message.content))
        for tool_call in message.tool_calls or []:
            content_blocks.append(
                ToolUseBlock(
                    tool_call.id,
                    tool_call.function.name,
                    tool_call.function.arguments,
                )
            )

        stop_reason = (
            "tool_use" if choice.finish_reason == "tool_calls" else "end_turn"
        )

        return Message(content_blocks, stop_reason)
