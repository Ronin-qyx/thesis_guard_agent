from __future__ import annotations

import re
from typing import Iterable, List


def normalize_name(value: str) -> str:
    """Normalize a framework or algorithm name for comparison."""
    value = value.strip().lower()
    value = value.replace("＋", "+").replace("（", "(").replace("）", ")")
    value = re.sub(r"\s+", "", value)
    aliases = {
        "lightgbm++": "LightGBM++",
        "lgb++": "LightGBM++",
        "lightgbm": "LightGBM",
        "lgbm": "LightGBM",
        "xgboost": "XGBoost",
        "xgb": "XGBoost",
        "gbdt": "GBDT",
        "gradientboosting": "GBDT",
        "gradientboostingclassifier": "GBDT",
        "randomforest": "RandomForest",
        "随机森林": "RandomForest",
        "逻辑回归": "LogisticRegression",
        "logisticregression": "LogisticRegression",
        "svm": "SVM",
        "supportvectormachine": "SVM",
        "tf-idf": "TF-IDF",
        "tfidf": "TF-IDF",
        "fastapi": "FastAPI",
        "flask": "Flask",
        "vue": "Vue",
        "vue3": "Vue3",
        "mysql": "MySQL",
        "sqlalchemy": "SQLAlchemy",
        "streamlit": "Streamlit",
        "pandas": "Pandas",
        "sklearn": "scikit-learn",
        "scikit-learn": "scikit-learn",
        "pipeline": "Pipeline",
    }
    return aliases.get(value, value)


def unique_keep_order(values: Iterable[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for item in values:
        if not item:
            continue
        key = item.strip().lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def safe_read_text(path, max_size_kb: int = 512) -> str:
    try:
        if path.stat().st_size > max_size_kb * 1024:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def estimate_tokens(text: str) -> int:
    """Rough token estimation for Chinese/English mixed text."""
    if not text:
        return 0
    chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    other_chars = max(len(text) - chinese_chars, 0)
    return int(chinese_chars * 0.75 + other_chars / 4) + 1
