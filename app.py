from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from gradcheck_agent.orchestrator import ThesisGuardOrchestrator
from gradcheck_agent.utils.archive import ArchiveError, extract_zip_safely

st.set_page_config(page_title="ThesisGuard Agent", page_icon="🧪", layout="wide")

st.title("ThesisGuard Agent：毕业设计智能验收与答辩辅助系统")
st.caption("上传代码 zip 和论文文档，自动检查代码、论文、接口、模型、测试内容是否一致。")

with st.sidebar:
    st.header("上传材料")
    code_zip = st.file_uploader("项目代码 zip", type=["zip"])
    thesis_file = st.file_uploader("论文文档（可选）", type=["docx", "pdf", "txt", "md"])
    max_size = st.slider("单个文件最大扫描大小 KB", min_value=64, max_value=2048, value=512, step=64)
    run = st.button("开始分析", type="primary", use_container_width=True)

st.markdown(
    """
### 功能说明

该工具由多个本地 Agent 组成：代码扫描 Agent、论文审查 Agent、一致性校验 Agent、答辩辅助 Agent 和报告生成 Agent。  
默认不需要 API Key，适合先做毕业设计验收、GitHub 项目展示和答辩前自查。
"""
)

if run:
    if not code_zip:
        st.error("请先上传项目代码 zip。")
        st.stop()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        zip_path = tmp_path / code_zip.name
        zip_path.write_bytes(code_zip.getbuffer())

        thesis_path = None
        if thesis_file:
            thesis_path = tmp_path / thesis_file.name
            thesis_path.write_bytes(thesis_file.getbuffer())

        try:
            project_root = extract_zip_safely(zip_path, tmp_path / "project")
        except ArchiveError as exc:
            st.error(f"zip 解压失败：{exc}")
            st.stop()
        except Exception as exc:
            st.error(f"无法读取 zip：{exc}")
            st.stop()

        orchestrator = ThesisGuardOrchestrator()
        with st.spinner("正在分析代码和论文，请稍等……"):
            try:
                report = orchestrator.analyze(project_root, thesis_path, max_file_size_kb=max_size)
            except Exception as exc:
                st.exception(exc)
                st.stop()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("扫描文件", report.code_profile.files_count)
        col2.metric("代码文件", report.code_profile.code_files_count)
        col3.metric("严重问题", len(report.errors()))
        col4.metric("提醒项", len(report.warnings()))

        tab1, tab2, tab3, tab4 = st.tabs(["报告", "代码概况", "论文概况", "答辩问题"])

        with tab1:
            st.download_button(
                "下载 Markdown 报告",
                data=report.markdown.encode("utf-8"),
                file_name="thesis_guard_report.md",
                mime="text/markdown",
            )
            st.markdown(report.markdown)

        with tab2:
            st.subheader("语言分布")
            st.json(report.code_profile.languages)
            st.subheader("技术栈")
            st.write(report.code_profile.frameworks or "未识别")
            st.subheader("算法/处理流程")
            st.write(report.code_profile.algorithms or "未识别")
            st.subheader("接口路由")
            if report.code_profile.endpoints:
                st.table([
                    {"文件": e.source, "行号": e.line or "", "接口": e.value}
                    for e in report.code_profile.endpoints[:100]
                ])
            else:
                st.info("未识别到接口路由。")

        with tab3:
            if report.thesis_profile:
                st.write("标题/首行：", report.thesis_profile.title)
                st.write("文本长度：", report.thesis_profile.char_count)
                st.write("论文提到的算法：", report.thesis_profile.algorithms or "未识别")
                st.write("论文提到的技术栈：", report.thesis_profile.frameworks or "未识别")
                st.write("评价指标：", report.thesis_profile.metrics or "未识别")
                st.write("测试项：", report.thesis_profile.test_items or "未识别")
                st.text_area("文本预览", report.thesis_profile.text_preview, height=220)
            else:
                st.info("未上传论文文档。")

        with tab4:
            for idx, q in enumerate(report.defense_questions, 1):
                st.write(f"{idx}. {q}")
else:
    st.info("也可以先运行命令行示例：`python -m gradcheck_agent.cli --project examples/sample_fastapi_project --thesis examples/sample_thesis.md --out reports/demo_report.md`")
