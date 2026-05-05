from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from gradcheck_agent.models import CodeProfile, Evidence
from gradcheck_agent.utils.archive import list_files
from gradcheck_agent.utils.text import normalize_name, safe_read_text, unique_keep_order

SKIP_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "dist",
    "build",
    "venv",
    ".venv",
    "env",
    "target",
}

LANG_EXT = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".vue": "Vue",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".sql": "SQL",
    ".html": "HTML",
    ".css": "CSS",
    ".md": "Markdown",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".ipynb": "Notebook",
}

ALGORITHM_PATTERNS: List[Tuple[str, str]] = [
    ("LightGBM++", r"LightGBM\+\+|LGB\+\+|GossKnnSampler|KGOSS"),
    ("LightGBM", r"\bLGBMClassifier\b|\blightgbm\b|\bLGBMRegressor\b"),
    ("XGBoost", r"\bXGBClassifier\b|\bxgboost\b|\bXGBRegressor\b"),
    ("GBDT", r"GradientBoostingClassifier|GradientBoostingRegressor|\bGBDT\b"),
    ("RandomForest", r"RandomForestClassifier|RandomForestRegressor|随机森林"),
    ("LogisticRegression", r"LogisticRegression|逻辑回归"),
    ("SVM", r"\bSVC\b|\bSVR\b|support vector|支持向量机|\bSVM\b"),
    ("KNN", r"KNeighborsClassifier|KNeighborsRegressor|\bKNN\b|K近邻"),
    ("NaiveBayes", r"GaussianNB|MultinomialNB|朴素贝叶斯"),
    ("TF-IDF", r"TfidfVectorizer|TF[-_ ]?IDF|tfidf"),
    ("CosineSimilarity", r"cosine_similarity|余弦相似度"),
    ("Pipeline", r"\bPipeline\(|make_pipeline|管道"),
]

FRAMEWORK_PATTERNS: List[Tuple[str, str]] = [
    ("FastAPI", r"from\s+fastapi\s+import|FastAPI\("),
    ("Flask", r"from\s+flask\s+import|Flask\("),
    ("Django", r"django"),
    ("Vue3", r"createApp\(|@vitejs/plugin-vue|vue-router|pinia"),
    ("Vue", r"\.vue\b|new Vue\("),
    ("React", r"react|ReactDOM"),
    ("SQLAlchemy", r"SQLAlchemy|sqlalchemy|db\.Model"),
    ("MySQL", r"mysql|pymysql|mysqlclient"),
    ("scikit-learn", r"sklearn|scikit-learn"),
    ("Pandas", r"import\s+pandas|from\s+pandas"),
    ("Streamlit", r"streamlit"),
]

DEPENDENCY_FILES = {
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "Pipfile",
    "poetry.lock",
    "environment.yml",
}

KEY_FILE_NAMES = {
    "main.py",
    "app.py",
    "run.py",
    "manage.py",
    "train.py",
    "predict.py",
    "models.py",
    "database.py",
    "requirements.txt",
    "package.json",
    "pyproject.toml",
}


def _relative(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _line_number(text: str, start_index: int) -> int:
    return text.count("\n", 0, start_index) + 1


def _scan_dependencies(root: Path) -> List[str]:
    deps: List[str] = []
    for dep_file in DEPENDENCY_FILES:
        p = root / dep_file
        if not p.exists():
            continue
        text = safe_read_text(p, max_size_kb=256)
        if dep_file == "requirements.txt":
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                deps.append(re.split(r"[<>=~!;\[]", line)[0].strip())
        elif dep_file == "package.json":
            for match in re.finditer(r'"([@\w\-/]+)"\s*:', text):
                deps.append(match.group(1))
        else:
            for match in re.finditer(r"(?:name|module|package)\s*=\s*['\"]?([\w\-_.]+)", text):
                deps.append(match.group(1))
    return unique_keep_order(deps)


def _detect_routes(text: str, rel: str) -> List[Evidence]:
    routes: List[Evidence] = []
    patterns = [
        r"@\w+\.(get|post|put|delete|patch)\(\s*[rRuUbBfF]*['\"]([^'\"]+)['\"]",
        r"@\w+\.route\(\s*[rRuUbBfF]*['\"]([^'\"]+)['\"](?:[^\)]*methods\s*=\s*\[([^\]]+)\])?",
        r"app\.(get|post|put|delete|patch)\(\s*[rRuUbBfF]*['\"]([^'\"]+)['\"]",
    ]
    for pattern in patterns:
        for m in re.finditer(pattern, text):
            if "route" in pattern:
                path = m.group(1)
                methods_raw = m.group(2) or "GET"
                methods = "/".join(re.findall(r"GET|POST|PUT|DELETE|PATCH", methods_raw.upper())) or "GET"
                value = f"{methods} {path}"
            else:
                method = m.group(1).upper()
                path = m.group(2)
                value = f"{method} {path}"
            routes.append(Evidence(source=rel, value=value, line=_line_number(text, m.start())))
    unique = []
    seen = set()
    for route in routes:
        key = (route.source, route.value)
        if key not in seen:
            seen.add(key)
            unique.append(route)
    return unique


def _detect_db_tables(text: str, rel: str) -> List[Evidence]:
    tables: List[Evidence] = []
    for m in re.finditer(r"__tablename__\s*=\s*['\"]([^'\"]+)['\"]", text):
        tables.append(Evidence(source=rel, value=m.group(1), line=_line_number(text, m.start()), detail="SQLAlchemy table"))
    for m in re.finditer(r"class\s+(\w+)\s*\([^\)]*db\.Model[^\)]*\)", text):
        tables.append(Evidence(source=rel, value=m.group(1), line=_line_number(text, m.start()), detail="Flask-SQLAlchemy model"))
    for m in re.finditer(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"]?([\w_]+)[`\"]?", text, flags=re.I):
        tables.append(Evidence(source=rel, value=m.group(1), line=_line_number(text, m.start()), detail="SQL DDL"))
    return tables


def _detect_from_patterns(text: str, patterns: List[Tuple[str, str]]) -> List[str]:
    found: List[str] = []
    for name, pattern in patterns:
        if re.search(pattern, text, flags=re.I):
            found.append(normalize_name(name))
    return found


def scan_project(root: Path, max_file_size_kb: int = 512) -> CodeProfile:
    root = root.resolve()
    profile = CodeProfile(root=str(root))
    all_files = list(list_files(root, SKIP_DIRS))
    profile.files_count = len(all_files)
    profile.dependencies = _scan_dependencies(root)

    found_algorithms: List[str] = []
    found_frameworks: List[str] = []

    for path in all_files:
        rel = _relative(root, path)
        ext = path.suffix.lower()
        lang = LANG_EXT.get(ext)
        if lang:
            profile.languages[lang] = profile.languages.get(lang, 0) + 1
            if lang not in {"Markdown", "JSON", "YAML"}:
                profile.code_files_count += 1

        if path.name in KEY_FILE_NAMES or any(part in {"routes", "router", "api", "model", "models", "services"} for part in path.parts):
            profile.key_files.append(rel)

        if "test" in path.name.lower() or "tests" in path.parts:
            if ext in {".py", ".js", ".ts"}:
                profile.test_files.append(rel)

        if ext not in {".py", ".js", ".ts", ".vue", ".sql", ".json", ".md", ".txt", ".toml", ".yml", ".yaml"}:
            continue

        text = safe_read_text(path, max_size_kb=max_file_size_kb)
        if not text:
            continue

        found_algorithms.extend(_detect_from_patterns(text, ALGORITHM_PATTERNS))
        found_frameworks.extend(_detect_from_patterns(text, FRAMEWORK_PATTERNS))
        profile.endpoints.extend(_detect_routes(text, rel))
        profile.db_tables.extend(_detect_db_tables(text, rel))

        if "TODO" in text or "FIXME" in text:
            profile.risk_notes.append(f"{rel} 中存在 TODO/FIXME，提交前需要确认是否为未完成内容。")
        if "debug=True" in text or "DEBUG = True" in text:
            profile.risk_notes.append(f"{rel} 中存在 debug=True，部署或答辩演示前建议关闭。")

    found_frameworks.extend([normalize_name(dep) for dep in profile.dependencies])
    profile.algorithms = unique_keep_order(found_algorithms)
    profile.frameworks = unique_keep_order(found_frameworks)
    profile.key_files = unique_keep_order(profile.key_files)[:30]
    profile.test_files = unique_keep_order(profile.test_files)
    return profile
