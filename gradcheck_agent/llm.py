from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class LLMMessage:
    role: str
    content: str


class BaseLLMClient:
    """A minimal LLM interface. The project can run without any online model."""

    def complete(self, messages: List[LLMMessage], temperature: float = 0.2) -> str:
        raise NotImplementedError


class RuleBasedLLMClient(BaseLLMClient):
    """Offline fallback used by default."""

    def complete(self, messages: List[LLMMessage], temperature: float = 0.2) -> str:
        last = messages[-1].content if messages else ""
        return "本地规则模式已启用。以下内容基于代码扫描和论文文本抽取结果生成：\n" + last[:1000]


class OpenAICompatibleClient(BaseLLMClient):
    """Optional client for OpenAI-compatible chat-completion endpoints.

    Environment variables:
    - LLM_API_KEY
    - LLM_BASE_URL
    - LLM_MODEL
    """

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None) -> None:
        self.api_key = api_key or os.getenv("LLM_API_KEY")
        self.base_url = base_url or os.getenv("LLM_BASE_URL")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")
        if not self.api_key or not self.base_url:
            raise ValueError("LLM_API_KEY and LLM_BASE_URL are required for OpenAICompatibleClient")

    def complete(self, messages: List[LLMMessage], temperature: float = 0.2) -> str:
        payload = {
            "model": self.model,
            "messages": [m.__dict__ for m in messages],
            "temperature": temperature,
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.base_url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]


def get_default_llm() -> BaseLLMClient:
    if os.getenv("LLM_API_KEY") and os.getenv("LLM_BASE_URL"):
        return OpenAICompatibleClient()
    return RuleBasedLLMClient()
