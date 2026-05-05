from __future__ import annotations

from typing import List, Optional

from gradcheck_agent.agents.base import BaseAgent
from gradcheck_agent.models import AgentFinding, CodeProfile, ThesisProfile


class DefenseAgent(BaseAgent[tuple[CodeProfile, Optional[ThesisProfile], List[AgentFinding]], List[str]]):
    """Generate defense questions based on detected project profile and risks."""

    name = "defense-agent"

    def run(self, data: tuple[CodeProfile, Optional[ThesisProfile], List[AgentFinding]]) -> List[str]:
        code, thesis, findings = data
        questions: List[str] = []

        if code.algorithms:
            for algo in code.algorithms[:5]:
                questions.append(f"你为什么在系统中选择 {algo}，它相比其他方法的优势体现在哪里？")
        if thesis and thesis.metrics:
            for metric in thesis.metrics[:3]:
                questions.append(f"论文中提到的 {metric} 指标具体是怎么计算的，它说明了模型哪方面能力？")
        if code.endpoints:
            questions.append("系统从前端提交请求到后端返回结果，中间经过了哪些接口和处理步骤？")
        if code.db_tables:
            questions.append("数据库表之间是什么关系，哪些字段与预测、收藏、日志或用户管理有关？")
        if any(f.level == "error" for f in findings):
            questions.append("如果老师指出论文描述和代码实现不一致，你准备如何解释和修改？")
        if not code.test_files:
            questions.append("你的系统测试是如何完成的？如果没有自动化测试，如何证明功能确实可用？")

        questions.extend(
            [
                "项目目前最大的不足是什么，后续优化会优先从哪一部分开始？",
                "如果数据规模继续增大，系统在性能上可能会遇到哪些问题？",
                "如果用户输入异常数据，系统如何避免报错或给出错误结果？",
            ]
        )
        return self._deduplicate(questions)[:12]

    def _deduplicate(self, values: List[str]) -> List[str]:
        seen = set()
        out = []
        for value in values:
            if value not in seen:
                seen.add(value)
                out.append(value)
        return out
