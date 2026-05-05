from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from gradcheck_agent.models import Evidence, ThesisProfile
from gradcheck_agent.utils.text import normalize_name, unique_keep_order

ALGO_TERMS: List[Tuple[str, str]] = [
    ("LightGBM++", r"LightGBM\+\+|LGB\+\+|KGOSS|GOSS.*KNN"),
    ("LightGBM", r"\bLightGBM\b|\bLGBM\b"),
    ("XGBoost", r"\bXGBoost\b|\bXGB\b"),
    ("GBDT", r"\bGBDT\b|梯度提升决策树"),
    ("RandomForest", r"随机森林|Random\s*Forest"),
    ("LogisticRegression", r"逻辑回归|Logistic\s*Regression"),
    ("SVM", r"支持向量机|\bSVM\b"),
    ("TF-IDF", r"TF[-_ ]?IDF|词频逆文档频率"),
    ("CosineSimilarity", r"余弦相似度|cosine"),
]

FRAMEWORK_TERMS: List[Tuple[str, str]] = [
    ("FastAPI", r"FastAPI"),
    ("Flask", r"Flask"),
    ("Vue3", r"Vue3|Vue 3"),
    ("Vue", r"Vue"),
    ("MySQL", r"MySQL"),
    ("SQLAlchemy", r"SQLAlchemy"),
    ("scikit-learn", r"scikit[- ]learn|sklearn"),
    ("Pandas", r"Pandas"),
]

METRIC_TERMS = ["AUC", "ROC", "准确率", "召回率", "精确率", "F1", "响应时间", "训练时间", "推理时间", "RMSE", "MAE"]
TEST_TERMS = ["功能测试", "性能测试", "安全测试", "兼容性测试", "可靠性测试", "可用性测试", "接口测试", "模型测试", "压力测试"]


def _read_docx(path: Path) -> str:
    try:
        from docx import Document
    except Exception as exc:
        raise RuntimeError("读取 docx 需要安装 python-docx") from exc
    doc = Document(str(path))
    parts = []
    for p in doc.paragraphs:
        parts.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            parts.append("\t".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except Exception as exc:
        raise RuntimeError("读取 pdf 需要安装 pypdf") from exc
    reader = PdfReader(str(path))
    text = []
    for page in reader.pages:
        text.append(page.extract_text() or "")
    return "\n".join(text)


def read_document(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".docx":
        return _read_docx(path)
    if ext == ".pdf":
        return _read_pdf(path)
    return path.read_text(encoding="utf-8", errors="ignore")


def _extract_patterns(text: str, patterns: List[Tuple[str, str]]) -> List[str]:
    out = []
    for name, pattern in patterns:
        if re.search(pattern, text, flags=re.I | re.S):
            out.append(normalize_name(name))
    return unique_keep_order(out)


def _extract_endpoints(text: str) -> List[Evidence]:
    endpoints: List[Evidence] = []
    for m in re.finditer(r"(?:(GET|POST|PUT|DELETE|PATCH)\s+)?(/(?:api/|auth/|admin/|b/|user/|game/)?[A-Za-z0-9_{}\-/<>()]+)", text):
        value = f"{(m.group(1) or '').strip()} {m.group(2)}".strip()
        if len(value) <= 2:
            continue
        line = text.count("\n", 0, m.start()) + 1
        endpoints.append(Evidence(source="thesis", value=value, line=line))
    return endpoints


def _extract_sections(text: str) -> List[str]:
    sections = []
    for line in text.splitlines():
        line = line.strip()
        if re.match(r"^第[一二三四五六七八九十]+章\s*.+", line):
            sections.append(line)
        elif re.match(r"^\d+(?:\.\d+){0,2}\s+\S+", line):
            sections.append(line)
    return unique_keep_order(sections)[:50]


def parse_thesis(path: Path) -> ThesisProfile:
    text = read_document(path)
    profile = ThesisProfile(path=str(path), char_count=len(text), text_preview=text[:1200])
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    profile.title = lines[0][:80] if lines else path.stem
    profile.word_count = len(re.findall(r"[A-Za-z0-9_\-]+", text)) + len(re.findall(r"[\u4e00-\u9fff]", text))
    profile.algorithms = _extract_patterns(text, ALGO_TERMS)
    profile.frameworks = _extract_patterns(text, FRAMEWORK_TERMS)
    profile.endpoints = _extract_endpoints(text)
    profile.metrics = [term for term in METRIC_TERMS if re.search(re.escape(term), text, flags=re.I)]
    profile.test_items = [term for term in TEST_TERMS if term in text]
    profile.figures = unique_keep_order(re.findall(r"图\s*\d+[-—]\d+[^\n，。；;]{0,30}", text))
    profile.tables = unique_keep_order(re.findall(r"表\s*\d+[-—]\d+[^\n，。；;]{0,30}", text))
    profile.sections = _extract_sections(text)
    return profile
