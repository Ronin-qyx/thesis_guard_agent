from __future__ import annotations

from typing import Iterable, List, Optional, Set

from gradcheck_agent.agents.base import BaseAgent
from gradcheck_agent.models import AgentFinding, CodeProfile, Evidence, ThesisProfile


class ConsistencyAgent(BaseAgent[tuple[CodeProfile, Optional[ThesisProfile]], List[AgentFinding]]):
    """Compare code profile and thesis claims."""

    name = "consistency-agent"

    def run(self, data: tuple[CodeProfile, Optional[ThesisProfile]]) -> List[AgentFinding]:
        code, thesis = data
        findings: List[AgentFinding] = []
        findings.extend(self._check_code_basic(code))
        if thesis:
            findings.extend(self._check_thesis_basic(thesis))
            findings.extend(self._compare_algorithms(code, thesis))
            findings.extend(self._compare_frameworks(code, thesis))
            findings.extend(self._compare_endpoints(code, thesis))
            findings.extend(self._compare_tests(code, thesis))
            findings.extend(self._compare_metrics(code, thesis))
        else:
            findings.append(
                AgentFinding(
                    level="warning",
                    title="未提供论文文档",
                    message="当前只完成了代码扫描，无法判断论文描述与代码实现是否一致。",
                    suggestion="上传论文 docx、pdf、md 或 txt 后重新运行，可生成完整一致性报告。",
                )
            )
        return sorted(findings, key=lambda x: x.severity_score(), reverse=True)

    def _check_code_basic(self, code: CodeProfile) -> List[AgentFinding]:
        findings: List[AgentFinding] = []
        if code.files_count == 0:
            findings.append(
                AgentFinding(
                    level="error",
                    title="项目目录为空",
                    message="未扫描到任何文件，可能上传了错误的 zip 或项目根目录不正确。",
                    suggestion="确认 zip 中包含 main.py、app.py、requirements.txt、src 或 backend 等项目文件。",
                )
            )
            return findings
        if not code.dependencies:
            findings.append(
                AgentFinding(
                    level="warning",
                    title="缺少依赖说明文件",
                    message="未发现 requirements.txt、pyproject.toml 或 package.json。GitHub 项目会因此难以复现运行环境。",
                    suggestion="补充 requirements.txt 或 pyproject.toml，并在 README 中写清楚运行命令。",
                )
            )
        if not code.test_files:
            findings.append(
                AgentFinding(
                    level="warning",
                    title="未发现测试文件",
                    message="项目中没有明显的 test_*.py、*.test.js 或 tests 目录。论文若写到系统测试，需要补充实际测试材料。",
                    suggestion="至少补充接口测试、模型预测测试或核心函数单元测试，并把测试结果写入论文第 6 章。",
                )
            )
        if code.risk_notes:
            findings.append(
                AgentFinding(
                    level="warning",
                    title="代码中存在潜在提交风险",
                    message="扫描到 TODO、FIXME 或 debug=True 等标记，可能会影响答辩展示的完整性。",
                    evidence=[Evidence(source="code-scan", value=note) for note in code.risk_notes[:5]],
                    suggestion="提交前检查这些标记是否仍然需要保留。",
                )
            )
        return findings

    def _check_thesis_basic(self, thesis: ThesisProfile) -> List[AgentFinding]:
        findings: List[AgentFinding] = []
        if thesis.char_count < 1000:
            findings.append(
                AgentFinding(
                    level="warning",
                    title="论文文本较短",
                    message="当前文档解析出的文本较少，可能是文档内容为空、PDF 无法提取文字，或只上传了部分章节。",
                    suggestion="确认上传的是完整论文；若为扫描版 PDF，建议改用 docx 或可复制文字的 PDF。",
                )
            )
        if thesis.figures and len(set(thesis.figures)) != len(thesis.figures):
            findings.append(
                AgentFinding(
                    level="warning",
                    title="图编号可能重复",
                    message="论文中存在重复图号或相近图注，需要检查插图清单和正文交叉引用。",
                    suggestion="按正文出现顺序统一图号，例如 图4-1、图4-2。",
                )
            )
        return findings

    def _compare_algorithms(self, code: CodeProfile, thesis: ThesisProfile) -> List[AgentFinding]:
        findings: List[AgentFinding] = []
        c = set(code.algorithms)
        t = set(thesis.algorithms)
        missing_in_code = sorted(t - c)
        missing_in_thesis = sorted(c - t)

        # LightGBM++ usually depends on LightGBM, so do not force exact duplicate warning in that direction.
        if "LightGBM++" in c and "LightGBM" in t:
            missing_in_code = [x for x in missing_in_code if x != "LightGBM"]
        if "LightGBM" in c and "LightGBM++" in t:
            # Keep this as warning because thesis claiming ++ but code only LightGBM is important.
            pass

        if missing_in_code:
            findings.append(
                AgentFinding(
                    level="error",
                    title="论文算法描述在代码中未找到对应实现",
                    message="论文中提到了这些算法，但代码扫描结果中没有发现明显实现：" + "、".join(missing_in_code),
                    suggestion="要么补充对应代码和依赖，要么在论文中改成实际实现的模型，避免答辩时被追问。",
                )
            )
        if missing_in_thesis:
            findings.append(
                AgentFinding(
                    level="warning",
                    title="代码算法未在论文中充分说明",
                    message="代码中发现了这些算法或处理流程，但论文中没有明显提到：" + "、".join(missing_in_thesis),
                    suggestion="在相关技术、模型设计或系统实现章节补充说明，尤其是实际参与训练和预测的部分。",
                )
            )
        return findings

    def _compare_frameworks(self, code: CodeProfile, thesis: ThesisProfile) -> List[AgentFinding]:
        c = set(code.frameworks)
        t = set(thesis.frameworks)
        missing = sorted(t - c)
        if not missing:
            return []
        return [
            AgentFinding(
                level="warning",
                title="论文技术栈与代码依赖可能不一致",
                message="论文中提到但代码中没有明显依赖或使用痕迹：" + "、".join(missing),
                suggestion="检查论文技术栈描述是否沿用了旧版本内容，例如写了 Vue 但实际项目没有前端代码。",
            )
        ]

    def _endpoint_key(self, value: str) -> str:
        value = value.strip()
        if " " in value:
            value = value.split(" ", 1)[1]
        return value.strip().rstrip("/").lower()

    def _compare_endpoints(self, code: CodeProfile, thesis: ThesisProfile) -> List[AgentFinding]:
        if not thesis.endpoints:
            return []
        code_paths = {self._endpoint_key(e.value) for e in code.endpoints}
        missing = []
        for e in thesis.endpoints:
            k = self._endpoint_key(e.value)
            if len(k) <= 2:
                continue
            # allow dynamic path syntax differences
            loose = k.replace("{", "<").replace("}", ">")
            if k not in code_paths and loose not in code_paths:
                missing.append(e)
        if not missing:
            return []
        return [
            AgentFinding(
                level="warning",
                title="论文接口描述与代码路由不完全匹配",
                message="论文中出现了一些接口路径，但代码路由扫描没有找到完全一致的实现。",
                evidence=missing[:10],
                suggestion="逐个核对接口名和路径，确认是代码缺失、论文写错，还是路由由前端代理或蓝图统一加了前缀。",
            )
        ]

    def _compare_tests(self, code: CodeProfile, thesis: ThesisProfile) -> List[AgentFinding]:
        if not thesis.test_items:
            return []
        if code.test_files:
            return []
        return [
            AgentFinding(
                level="warning",
                title="论文写了测试内容，但代码仓库缺少测试材料",
                message="论文中提到了 " + "、".join(thesis.test_items) + "，但项目中没有扫描到测试文件。",
                suggestion="可以补充 tests 目录、接口请求脚本、测试结果截图，或在论文中说明测试采用手工方式完成。",
            )
        ]

    def _compare_metrics(self, code: CodeProfile, thesis: ThesisProfile) -> List[AgentFinding]:
        if not thesis.metrics:
            return []
        metric_keywords = {"roc_auc_score", "accuracy_score", "classification_report", "confusion_matrix", "f1_score", "recall_score", "precision_score"}
        key_files_text = " ".join(code.key_files + code.dependencies + code.algorithms)
        if any(metric in key_files_text for metric in metric_keywords):
            return []
        # This is intentionally low confidence, because metrics can be computed in notebooks or scripts not named clearly.
        return [
            AgentFinding(
                level="info",
                title="论文评价指标需要保留计算依据",
                message="论文中提到了 " + "、".join(thesis.metrics) + " 等指标，建议确保仓库中有训练日志、评估脚本或截图。",
                suggestion="答辩时老师可能会问 AUC、ROC 或准确率是如何计算的，最好准备一张模型评估结果图或表。",
            )
        ]
