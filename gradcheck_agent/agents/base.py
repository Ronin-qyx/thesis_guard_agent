from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

TIn = TypeVar("TIn")
TOut = TypeVar("TOut")


class BaseAgent(ABC, Generic[TIn, TOut]):
    name: str = "base-agent"

    @abstractmethod
    def run(self, data: TIn) -> TOut:
        raise NotImplementedError
