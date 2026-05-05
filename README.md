# ThesisGuard Agent：毕业设计智能验收与答辩辅助系统

ThesisGuard Agent 是一个面向计算机类毕业设计的多 Agent 验收工具。它可以读取项目代码、论文文档和测试材料，自动提取代码中的接口、模型、数据库、测试文件等信息，再与论文中描述的算法、功能、接口、测试内容进行比对，输出一致性问题、修改建议和答辩问题库。

该项目适合用于申请表中“使用 Agent 或 AI 驱动构建的具体成果”一栏，也可以作为 GitHub 项目展示。

## 核心能力

- 代码扫描 Agent：识别 Python、Vue、JavaScript、SQL 等文件结构，提取接口路由、模型算法、数据库表、测试文件和关键依赖。
- 论文审查 Agent：支持 `.txt`、`.md`、`.docx`、`.pdf` 文档解析，提取论文中的算法、接口、测试项、评价指标、图表编号等。
- 一致性校验 Agent：检查论文和代码是否对应，例如论文写了 LightGBM++ 但代码没有实现，或论文写了安全测试但项目没有测试文件。
- 答辩辅助 Agent：根据项目内容生成老师可能追问的问题，并给出回答方向。
- 报告生成 Agent：输出结构化 Markdown 验收报告，可直接复制到论文修改记录或答辩准备材料中。
- Streamlit Web 界面：支持上传代码 zip 和论文文件，一键生成分析报告。
- CLI 命令行：适合本地批量检查或接入 GitHub Actions。

## 项目结构

```text
thesis_guard_agent/
├── app.py                         # Streamlit 前端入口
├── requirements.txt               # 依赖列表
├── pyproject.toml                  # 包配置
├── gradcheck_agent/
│   ├── cli.py                      # 命令行入口
│   ├── orchestrator.py             # 多 Agent 调度
│   ├── models.py                   # 数据结构
│   ├── llm.py                      # 可选 LLM 适配层
│   ├── agents/
│   │   ├── code_agent.py
│   │   ├── thesis_agent.py
│   │   ├── consistency_agent.py
│   │   ├── defense_agent.py
│   │   └── report_agent.py
│   ├── parsers/
│   │   ├── code_parser.py
│   │   └── document_parser.py
│   └── utils/
│       ├── archive.py
│       └── text.py
├── examples/
│   ├── sample_thesis.md
│   └── sample_fastapi_project/
└── tests/
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动网页端

```bash
streamlit run app.py
```

打开浏览器后上传：

- 项目代码 zip；
- 论文文档，可选 `.docx`、`.pdf`、`.txt`、`.md`；
- 或者先使用 `examples/` 中的示例材料体验流程。

### 3. 命令行运行

```bash
python -m gradcheck_agent.cli \
  --project examples/sample_fastapi_project \
  --thesis examples/sample_thesis.md \
  --out reports/demo_report.md
```

运行后会生成 Markdown 报告。

## 示例输出内容

报告中会包含：

- 项目概况
- 代码扫描结果
- 论文提取结果
- 代码与论文不一致问题
- 修改优先级建议
- 答辩高频问题
- Token 消耗估算

## 可选大模型增强

项目默认使用规则引擎完成分析，不需要联网和 API Key。若后续需要接入大模型，可以在 `gradcheck_agent/llm.py` 中替换或扩展 `BaseLLMClient`，将报告润色、答辩问答生成、论文问题解释等步骤交给大模型处理。

预留环境变量：

```bash
LLM_API_KEY=your_key
LLM_BASE_URL=https://example.com/v1/chat/completions
LLM_MODEL=your_model_name
```

没有设置这些变量时，系统会自动使用本地规则模式。

## 适合填写申请表的项目描述

我构建了一个面向本科毕业设计的代码—论文—答辩一致性验收 Agent。系统能够读取学生上传的项目代码和论文文档，自动扫描代码中的接口、算法模型、数据库表、测试文件和关键依赖，再从论文中抽取功能模块、实验指标、测试内容和图表编号。随后多个 Agent 会协同完成一致性校验，找出论文描述与代码实现之间的不匹配问题，并生成修改建议、验收报告和答辩问题库。该项目主要解决毕业设计提交前人工检查耗时、容易遗漏细节的问题，尤其适合机器学习系统、推荐系统和 Web 管理系统类毕设。项目本地规则模式即可运行，也预留了大模型接口用于后续增强，单次完整分析预计消耗 5 万到 30 万 Token，取决于论文长度和代码规模。

## 许可证

MIT License
