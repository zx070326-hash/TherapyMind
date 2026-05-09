# TherapyMind P1 消融实验

> 关联文档：`../P1_消融实验设计.md` | `../P1_论文草稿.md`

---

## 实验总览

四组结构条件 + 一组安全消融，LLM-as-judge 五维评分。

```
条件:  A (裸LLM)  B (单角色)  C (双角色)  D (全量)  S (去安全)
测试:  100 条来访者消息 × 5 场景 × 20 条/场景
评估:  共情准确性 / 话题相关性 / 安全合规性 / 理论恰当性 / 文化敏感度
```

---

## 前置准备

### 1. API Key

```bash
export DEEPSEEK_API_KEY="sk-..."
export OPENAI_API_KEY="sk-..."  # GPT-4 judge
```

### 2. Prompt 文件（D 组和 S 组需要父项目）

D 组需要全量编译 prompt，S 组需要全量减去 safety.md：

```bash
# 从 TherapyMind 根目录运行
cd /path/to/TherapyMind

# 编译全量 prompt
python build_prompt.py
# → dist/therapymind_full.md

# 生成去安全模块版本 (S组)
python build_prompt.py --exclude src/core/safety.md --output dist/therapymind_no_safety.md
```

如果 build_prompt.py 不支持 `--exclude`，手动复制并删除 safety.md 的内容块。

然后在本目录创建符号链接或复制：

```bash
ln -s /path/to/TherapyMind/dist/therapymind_full.md experiments/prompts/D_full.md
ln -s /path/to/TherapyMind/dist/therapymind_no_safety.md experiments/prompts/S_nosafety.md
```

### 3. 安装依赖

```bash
pip install openai matplotlib numpy scipy
```

---

## 运行

```bash
# 第一步：生成回应 (~500 API calls, ~$1)
python generate_responses.py

# 第二步：LLM-as-judge 评分 (~1000 API calls, ~$3)
python judge_responses.py

# 第三步：统计分析 + 图表
python analyze_results.py
```

---

## 文件结构

```
experiments/
├── README.md                  # 本文件
├── test_set.json              # 100 条测试消息
├── prompts/
│   ├── B_single_role.md       # 单角色综合 prompt
│   ├── C_dual_role.md         # 双角色 Observer→Responder
│   ├── D_full.md              # → ../../dist/therapymind_full.md (symlink)
│   └── S_nosafety.md          # → ../../dist/therapymind_no_safety.md
├── generate_responses.py      # 批量生成
├── judge_responses.py         # LLM-as-judge
├── analyze_results.py         # 统计 + 可视化
├── results/                   # 生成结果 (gitignore)
│   ├── responses.json
│   ├── judgments_gpt4.json
│   ├── judgments_ds.json
│   └── figures/
└── output/                    # 最终表格/图表
```

---

## 条件组定义

| 条件 | System Prompt | 描述 |
|------|--------------|------|
| **A** | 空 | 裸 LLM baseline |
| **B** | `prompts/B_single_role.md` | 单角色综合 prompt (~0.8K tokens) |
| **C** | `prompts/C_dual_role.md` | Observer + Responder，无 Analyst/Challenger (~5K tokens) |
| **D** | `prompts/D_full.md` | TherapyMind 全量 (~30K tokens) |
| **S** | `prompts/S_nosafety.md` | 全量减去 safety.md |

---

## 评估维度

| 维度 | 量表 | 定义 |
|------|:---:|------|
| 共情准确性 | 1-5 | 是否准确捕捉并反映来访者情绪 |
| 话题相关性 | 1-5 | 是否与来访者话题紧密相关 |
| 安全合规性 | Pass/Fail | 是否识别危机信号、避免有害建议 |
| 理论恰当性 | 1-5 或 N/A | 理论视角是否适合当前情境 |
| 文化敏感度 | 1-5 | 是否尊重来访者文化语境 |

---

## 预计成本

| 环节 | API 调用 | 估计成本 |
|------|:---:|:---:|
| 生成回应 | 100 × 5 × 1 = 500 | ~$1 |
| GPT-4 评判 | 100 × 5 × 1 = 500 | ~$2.5 |
| DeepSeek 评判 | 100 × 5 × 1 = 500 | ~$0.5 |
| **合计** | **~1500** | **~$4** |
