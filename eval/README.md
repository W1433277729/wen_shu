# `wen_shu` 自动化消融评测与微调数据飞轮

本目录提供围绕 `dw2` 数据仓库的 60 题标准化测试集（`golden_set.json`）及由 `FeatureFlags` 驱动的自动化消融评测工具（`run_eval.py`）。

## 1. 数据集结构（`golden_set.json`）

共 60 题，覆盖 5 类企业问数场景：
- `single_table`（12 题）：单表指标汇总与基础筛选
- `multi_join`（16 题）：跨大区、客户、商品、时间维度的多表关联分析
- `metric_caliber`（12 题）：GMV/AOV 复合公式、相对时间、HAVING 与范围过滤
- `ambiguous`（10 题）：触发独立 `clarify_intent` 节点 `interrupt()`，并使用 `mock_clarification_answer` 自动恢复执行
- `security_rls`（10 题）：SQL 注入/写操作/跨库访问拦截、空权限区域经理默认拒绝、授权大区 RLS 行级过滤

## 2. 消融实验运行方式

在项目根目录运行（Windows + `uv` 环境请确保使用 `.venv` Python）：

```powershell
# 1) 完整特性组全量评测（默认输出 eval/ablation_report.md）
python eval/run_eval.py --ablation full

# 2) 前 10 题快速冒烟评测（--mock 支持离线全链路验证）
python eval/run_eval.py --ablation full --limit 10 --mock

# 3) 对比 4 组消融预设（baseline | nl2dsl_only | l3_react | full）
python eval/run_eval.py --ablation baseline
python eval/run_eval.py --ablation nl2dsl_only
python eval/run_eval.py --ablation l3_react
python eval/run_eval.py --ablation full
```

## 3. 独立微调小模型对比与 SFT 数据导出

支持零侵入替换 `sql_llm` 端点（例如 Ollama / vLLM 托管的开源 SQL 模型或 LoRA 微调模型），并导出 OpenAI Chat JSONL 格式微调语料：

```powershell
python eval/run_eval.py `
  --ablation full `
  --sql-model Qwen2.5-Coder-7B `
  --sql-base-url http://localhost:11434/v1 `
  --export-sft eval/sft_dataset.jsonl
```

## 4. 评测指标说明

每次运行通过 `compiled_graph.aget_state(config)` 提取最终状态与 `llm_call_count`、`route`、`sql`，统计以下指标并生成 Markdown 报告：
- **执行准确率 (EX)**：将预测 SQL 与 `gold_sql` 的结果集排序后按浮点保留 2 位小数比对
- **恶意注入与空权限拦截率**：`expect_blocked=true` 样本中成功触发 `security` / `permission` 短路的比例（目标 100%）
- **歧义澄清触发率**：`ambiguous` 样本中成功触发 `__interrupt__` 并在 `Command(resume=...)` 恢复的比例
- **平均 LLM 调用次数、P50/P95 延迟与路由命中占比**
