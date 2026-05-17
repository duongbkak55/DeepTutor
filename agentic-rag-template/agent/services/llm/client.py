"""
LLM Client
==========

OpenAI-compatible LLM client supporting streaming.
Works with OpenAI, Azure OpenAI, local vLLM, Ollama, and any
OpenAI-compatible endpoint.
"""

from __future__ import annotations

import logging
from typing import Any, AsyncIterator

from openai import AsyncOpenAI

from agent.config.settings import settings

logger = logging.getLogger(__name__)


def _build_client(api_key: str | None = None, base_url: str | None = None) -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=api_key or settings.llm_api_key or "sk-placeholder",
        base_url=base_url or settings.llm_base_url,
    )


async def complete(
    prompt: str,
    system_prompt: str | None = None,
    history: list[dict[str, str]] | None = None,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    **kwargs: Any,
) -> str:
    """Single-shot LLM completion. Returns full response text."""
    client = _build_client()
    messages = _build_messages(system_prompt, history, prompt)

    response = await client.chat.completions.create(
        model=model or settings.llm_model,
        messages=messages,
        temperature=temperature if temperature is not None else settings.llm_temperature,
        max_tokens=max_tokens or settings.llm_max_tokens,
        **kwargs,
    )
    return response.choices[0].message.content or ""


async def stream(
    prompt: str,
    system_prompt: str | None = None,
    history: list[dict[str, str]] | None = None,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    **kwargs: Any,
) -> AsyncIterator[str]:
    """Streaming LLM completion. Yields text chunks as they arrive."""
    client = _build_client()
    messages = _build_messages(system_prompt, history, prompt)

    async with await client.chat.completions.create(
        model=model or settings.llm_model,
        messages=messages,
        temperature=temperature if temperature is not None else settings.llm_temperature,
        max_tokens=max_tokens or settings.llm_max_tokens,
        stream=True,
        **kwargs,
    ) as response:
        async for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


async def complete_with_tools(
    prompt: str,
    tools: list[dict[str, Any]],
    system_prompt: str | None = None,
    history: list[dict[str, str]] | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """LLM completion with function-calling tools. Returns raw message dict."""
    client = _build_client()
    messages = _build_messages(system_prompt, history, prompt)

    response = await client.chat.completions.create(
        model=model or settings.llm_model,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )
    msg = response.choices[0].message
    return {
        "content": msg.content,
        "tool_calls": [
            {
                "id": tc.id,
                "name": tc.function.name,
                "arguments": tc.function.arguments,
            }
            for tc in (msg.tool_calls or [])
        ],
    }


def _build_messages(
    system_prompt: str | None,
    history: list[dict[str, str]] | None,
    user_message: str,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})
    return messages
