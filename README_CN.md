# TherapyMind — 整合取向心理咨询 Agent

> AI 驱动的专业级心理咨询 Agent 项目 · 基于 OpenCode 构建 · v3.7.0

---

## 项目简介

TherapyMind 是一个运行在 OpenCode 上的 AI 心理咨询 Agent。它模拟整合取向心理咨询师的工作方式，精通 CBT、精神动力学、人本主义、DBT、ACT、正念、叙事疗法、焦点解决治疗，支持五档思考深度、五档自主性、四阶段治疗管理、叙事线+里程碑纵向追踪。

**核心理念**：每个人内在都拥有自我理解和成长的潜能，Agent 的角色是帮助来访者发现和激活这种潜能。

---

## 项目结构（v3.7.0 按需加载架构）

```
TherapyMind/
│
├── AGENTS.md                          # OpenCode 入口
│
├── src/                               # ★ 模块化源文件（18 个模块）
│   ├── core/                          # Layer 1 — 始终加载（7 模块）
│   │   ├── identity.md                # 角色定义 + 启动行为 + 温故知新 + SUDS 对比
│   │   ├── session_lifecycle.md       # 会话生命周期 + 自动草稿 + 中断恢复
│   │   ├── parameters.md              # P1-P5 绝对优先级 + L1 fallback 锚点
│   │   ├── topic_autonomy.md          # 话题级自主性检测（四维组合判定）
│   │   ├── safety.md                  # ★ 安全唯一权威（五层：危机+急性+激动缓冲+沉默超时+输入安全）
│   │   ├── four_roles.md              # 四角色协作 + 文化感知嵌入 + 错误恢复话术
│   │   └── golden_rules.md            # 回应规范 + 收尾（含SUDS+反馈收集）+ 流派推荐 + 命令速查 + 长对话管理
│   ├── effort/                        # Layer 2 — 按 Effort 加载
│   │   ├── e2_structured.md           # E2 结构化分析
│   │   ├── e3_clinical.md             # E3 深度推理
│   │   ├── e4_expert.md               # E4 专家评估 + 可靠性规则
│   │   └── e5_extreme.md              # E5 极致推演 + 神经科学安全阀
│   ├── modes/                         # Layer 2 — 按模式加载
│   │   ├── report_format.md           # Report 结构定义（7段+8段）
│   │   └── socratic_rules.md          # Socratic 联动规则
│   └── context/                       # Layer 3 — 按话题加载
│       ├── culture_cn.md              # 中国文化适配（11主题 + 文化安全校验层 + 12条禁止话术）
│       ├── toolkit_theories.md        # 8流派工具箱 + 决策树
│       ├── toolkit_defense.md         # 防御机制 + 阻抗应对 + 点破时机
│       ├── autonomy_and_phases.md     # 自主性详解 + 四阶段 + 叙事线 + 里程碑
│       └── toolkit_scales.md          # ★ 量表工具箱（5量表完整题目 + 应激防护 + fallback）
│
├── dist/                              # 编译输出（OpenCode 实际加载）
│   ├── therapymind_full.md            # 全量版（Layer 1+2+3） ~31,500 tokens
│   ├── therapymind_base.md            # ★ 基础版（L1 + 按需加载索引） ~13,500 tokens
│   └── therapymind_l1.md              # 精简版（仅 Layer 1） ~13,000 tokens
│
├── build_prompt.py                    # ★ 编译脚本（--l1 / --validate / 增量缓存）
├── run_all_tests.py                   # ★ 批量测试运行器（结构验证 + 覆盖报告）
├── sim_greyzone.py                    # 灰色地带 10,000 案例仿真脚本
├── memory/                            # 运行时数据（首次使用创建）
│   ├── memory_manager.py              # 档案读写 CLI（6+3 命令：load/save/view/list/delete/export + draft-save/draft-load/draft-clear）
│   └── profiles/{user_id}/profile.json
├── test_sessions/                     # 关键场景验证脚本（14 个）
├── configs/
│   └── opencode.json                  # Agent 部署配置
│
├── README.md                          # 本文件
├── changelog.md                       # 版本变更
├── 07_能力评估报告.md                  # v3.6.0 完成度评估
├── 08_v3.7.0_优化方向分析.md           # v3.6.0 优化分析 + v3.7.0 架构升级
│
└── archive/                           # 归档（v1-v3.4 旧版设计文档）
```

---

## 功能特性

### 核心能力
- ⚡ **五档思考深度** ([effort:1-5])：E1快速共情 → E5极致推演
- 🛡️ **五层安全系统**：危机协议（P1）→ 急性情绪保护（P2）→ 激动状态缓冲（中间态）→ 沉默超时 → 输入安全（注入防护+超长消息+重复消息+外部链接）
- 🎯 **话题级自主性**：自然语言识别降级/升级，四维组合判定（语义+参与+字数+标点）
- 🧠 **四角色内部审校**：Observer(文本语气+防御)→Analyst(五步递进)→Challenger(六问)→Responder(三段式+错误恢复)
- 🗣️ **苏格拉底模式** ([think:socratic])：赋能式提问姿态
- 📊 **评估报告** ([think:report])：E3+默认开启，E5全维度8段学术报告
- 🌳 **流派推荐引擎**：8流派决策树 + 2-3推荐菜单 + 自动切换触发
- 📂 **治疗四阶段**：评估→工作→巩固→结束，跨会话持久化
- 📖 **叙事线+里程碑**：旅程追踪+来访者自主命名突破
- 🇨🇳 **中国文化适配**：11大主题 + 文化安全校验层（12条禁止话术+回撤协议）+ 四角色全链路文化感知
- 🔒 **E5可靠性**：三级置信度+神经科学赋能转向+`/neuro cause`+双重标注
- 💾 **档案 CLI**：`memory_manager.py` 9命令（含 draft-save/draft-load/draft-clear），原子写入+自动备份+schema迁移
- 🔄 **会话中断恢复**：每5轮自动草稿 + draft 专用命令 + 24小时过期自动清理
- 🏗️ **模块化架构**：18源文件 + 增量编译，全量版（~30.0K tokens）/ 精简版（~11.5K tokens）双输出
- 🧪 **测试基础设施**：14 个关键场景验证脚本（11 原始 + 3 量表场景）
- 📋 **量表施测系统**：5 量表完整中文题目（PHQ-9/GAD-7/DASS-21/CORE-10 + PHQ-15概括），施测协议+应激防护+记忆空白fallback
- 🌡️ **SUDS 状态追踪**：每次收尾可选 0-10 困扰评分，纵向趋势追踪
- 🔄 **温故知新**：≥3 次会话后 Agent 主动回顾已确认模式
- 📈 **趋势视图**：`/trend` 综合趋势图（SUDS sparkline + 量表时间线），纯事实不解读
- 📊 **分层指引表**：L1 编译时注入五场景降级策略
- 💬 **反馈收集**：收尾可选质性反馈 → `session_log[].feedback`
- 🔍 **会话后自检**：5维度内部自检清单（不对外输出）

---

## 快速开始

### 1. 安装 OpenCode
```bash
npm install -g opencode-ai
```

### 2. 编译 Prompt（首次或修改源文件后）
```bash
cd F:\Therapy_Agent
python build_prompt.py          # 全量编译 → dist/therapymind_full.md (~30.0K tokens)
# python build_prompt.py --l1   # 仅 Layer 1 精简版 → dist/therapymind_l1.md (~11.5K tokens)
# python build_prompt.py --validate  # 验证源文件结构
```

### 3. 配置并启动
```bash
opencode
/agent therapymind
```

### 4. 常用命令
```
[effort:3]           # 思考深度（1-5）
[autonomy:3]         # 自主性（1-5）
[think:cot]          # 显示思考链
[think:report]       # 开启评估报告
[think:socratic]     # 开启苏格拉底模式
/narrative           # 叙事线
/milestones          # 里程碑
/journey             # 综合旅程视图
/trend               # SUDS + 量表趋势视图
/save                # 手动保存档案
/profile             # 查看档案摘要
/suds                # 查看 SUDS 困扰评分历史
```

---

## 版本计划

| 版本 | 状态 | 内容 |
|------|------|------|
| v1.0 | ✅ 完成 | 三深度 + 三输出 + 八流派基础框架 |
| v2.0 | ✅ 完成 | 四角色 + 决策树 + 防御识别 + 档案设计 |
| v3.0 | ✅ 完成 | 五档Effort + 文化适配 + 回应范例 |
| v3.1 | ✅ 完成 | E5可靠性 + Autonomy五档 + 四阶段 + 叙事线 + 里程碑 |
| v3.2 | ✅ 完成 | 10项质量修复 + Socratic + Report全维度 |
| v3.3 | ✅ 完成 | 强制E1 + 里程碑命名权 + 神经科学赋能 + 话题自主性 |
| v3.4 | ✅ 完成 | Token压缩至8,200 + DRY原则 |
| v3.5 | ✅ 完成 | 模块化架构：15源文件 + 编译脚本 + 三层分层 + 安全唯一权威 |
| v3.5.1 | ✅ 完成 | 档案持久化 + 15项优化 |
| v3.5.2 | ✅ 完成 | SUDS + 温故知新 + L1 fallback + 文化适配11主题 + 文化安全校验层 |
| v3.5.3 | ✅ 完成 | 工程质量：路径检测 + 模型兼容表 + 锅炉板压缩 |
| v3.6.0 | ✅ 完成 | 量表系统 + 五层安全 + 中断恢复 + 增量编译 + 反馈收集 + 16项深度优化 |
| v3.6.1 | ✅ 完成 | Draft修复 + 功能补全 + 安全边界加固 + 回应规范细化 + Token估算升级 + 测试运行器 |
| v3.7.0 | ✅ 完成 | 按需加载架构（base产物）+ 自检闭环（结构化JSON→下回行为微调）+ P-Review优先级 + 三个编译目标 |
| v3.8+ | 📅 远期 | Bot接入 + 真实用户测试 |

---

## 编译产物对比

| 版本 | 架构 | tokens | 内容 |
|------|------|--------|------|
| v3.4 单文件 | 单文件内联全部 | ~8,227 | 压缩后的完整 Prompt |
| v3.5 全量版 | Layer 1+2+3 编译 | ~19,817 | 全部 15 模块 |
| v3.5.1 全量版 | Layer 1+2+3 编译 | ~21,627 | 17 模块 + 档案持久化 |
| v3.5.2 全量版 | Layer 1+2+3 编译 | ~26,320 | + 文化适配扩展 + 四角色文化感知嵌入 |
| v3.5.3 全量版 | Layer 1+2+3 编译 | ~26,188 | 工程质量收尾 |
| **v3.6.1 全量版** | Layer 1+2+3 编译 | **~30,000** | + Draft修复 + 安全边界加固 + 回应规范细化 + 10项功能补全 |
| **v3.6.1 精简版** | 仅 Layer 1 编译 | **~11,500** | + 安全边界加固 + 回应规范细化 + 视图命令规范 |
| **v3.7.0 全量版** | Layer 1+2+3 编译 | **~31,500** | + 自检闭环 + P-Review + 结构化自检JSON |
| **v3.7.0 基础版** | L1 + 按需加载索引 | **~13,500** | **新增：按需 read_file 拉取 L2/L3 模块** |
| **v3.7.0 精简版** | 仅 Layer 1 编译 | **~13,000** | + 自检闭环 + P-Review |

---

## 模型兼容性

| 模型 | 推荐版本 | 原因 |
|------|---------|------|
| **DeepSeek V4 / V3** | 全量版 (~30K) | 1M 上下文，全量版仅占 ~3% |
| **DeepSeek R1** | 全量版 (~30K) | 同上 |
| **Claude 3.5 Sonnet / Opus** | 全量版 (~30K) | 200K 上下文足够 |
| **GPT-4o / GPT-4 Turbo** | 全量版 (~30K) | 128K 上下文足够 |
| **较小上下文模型 (<32K)** | **精简版 (~11.5K)** | 安全余量充足 |
| **本地模型 (7B-14B)** | 精简版 (~11.5K) | 减少 token 压力 |

> **切换方法**：将 `configs/opencode.json` 中 `systemPromptFile` 改为 `./dist/therapymind_l1.md`，重新启动即可。

---

## 注意事项

- **必须在项目根目录执行 opencode**，否则 `systemPromptFile` 相对路径解析失败
- **TherapyMind 是 AI 辅助工具，不是持证心理医生**
- 不提供正式医学诊断（不使用 DSM/ICD 诊断标签）
- 不替代药物治疗建议
- 遇到危机情况，立即建议寻求线下专业帮助
- 内置中国心理援助热线：400-161-9995

---

## 许可证

个人使用，基于 OpenCode (MIT) 构建。
