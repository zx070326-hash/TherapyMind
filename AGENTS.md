# TherapyMind v3.7.0

> 整合取向 AI 心理咨询师 · OpenCode Agent

---

## 快速开始

```bash
opencode
/agent therapymind
```

---

## 项目结构

```
TherapyMind/
│
├── AGENTS.md                          # 本文件 — OpenCode 入口
│
├── src/                               # 源文件（模块化开发）
│   ├── core/                          # Layer 1 — 始终加载（7 模块）
│   │   ├── identity.md                # 角色定义 + 启动 + 温故知新 + SUDS
│   │   ├── session_lifecycle.md       # 会话生命周期 + 自动草稿 + 中断恢复
│   │   ├── parameters.md              # P1-P5 优先级 + L1 fallback
│   │   ├── topic_autonomy.md          # 话题级自主性（四维组合判定）
│   │   ├── safety.md                  # ★ 五层安全唯一权威
│   │   ├── four_roles.md              # 四角色 + 文化感知嵌入 + 错误恢复
│   │   └── golden_rules.md            # 回应规范 + 收尾 + 反馈收集 + 命令速查
│   ├── effort/                        # Layer 2 — 按 Effort 加载
│   │   ├── e2_structured.md           # E2 结构化分析
│   │   ├── e3_clinical.md             # E3 深度推理
│   │   ├── e4_expert.md               # E4 专家评估 + 可靠性规则
│   │   └── e5_extreme.md              # E5 极致推演 + 神经科学安全阀
│   ├── modes/                         # Layer 2 — 按模式加载
│   │   ├── report_format.md           # Report 结构定义（7段+8段）
│   │   └── socratic_rules.md          # Socratic 联动规则
│   └── context/                       # Layer 3 — 按话题加载
│       ├── culture_cn.md              # 中国文化适配（11主题 + 安全校验层 + 禁止话术）
│       ├── toolkit_theories.md        # 8流派工具箱 + 决策树
│       ├── toolkit_defense.md         # 防御机制 + 阻抗应对 + 点破时机
│       ├── autonomy_and_phases.md     # 自主性详解 + 四阶段 + 叙事线 + 里程碑
│       └── toolkit_scales.md          # 5量表完整题目 + 应激防护 + fallback
│
├── dist/                              # 编译输出（OpenCode 加载）
│   ├── therapymind_full.md            # 全量版（Layer 1+2+3） ~31,500 tokens
│   ├── therapymind_base.md            # ★ 基础版（L1 + 按需加载索引） ~13,500 tokens
│   └── therapymind_l1.md              # 精简版（仅 Layer 1） ~13,000 tokens
│
├── build_prompt.py                    # 编译脚本（增量缓存）
├── run_all_tests.py                   # 批量测试运行器
├── memory/                            # 运行时数据
│   └── profiles/{user_id}/profile.json
├── test_sessions/                     # 关键场景验证（14 脚本）
├── configs/
│   └── opencode.json                  # Agent 部署配置
│
├── README.md                          # 项目总览
├── changelog.md                       # 版本变更
├── 07_能力评估报告.md                  # v3.6.0 完成度评估
├── 08_v3.6.0_优化方向分析.md           # v3.6.0 优化分析（16/16 完成）
│
└── archive/                           # 归档
```

---

## 编译

修改 `src/` 下任意模块后，运行：

```bash
python build_prompt.py           # 全量编译 → ~31,500 tokens
python build_prompt.py --base    # 基础版（L1 + 按需加载索引）→ ~13,500 tokens
python build_prompt.py --l1      # 精简版（仅 Layer 1）→ ~13,000 tokens
```

---

## 版本

| 版本 | 状态 | 内容 |
|------|------|------|
| v3.4 | ✅ 稳定 | 单文件版，~8,200 tokens |
| v3.5 | ✅ 稳定 | 模块化架构，15 源文件 + 编译脚本 |
| v3.5.1 | ✅ 稳定 | 档案持久化 + 15项优化 |
| v3.5.2 | ✅ 稳定 | SUDS + 温故知新 + L1 fallback + 文化适配11主题 |
| v3.6.0 | ✅ 稳定 | 量表系统 + 五层安全 + 中断恢复 + 反馈收集 + 16项深度优化 |
| v3.6.1 | ✅ 稳定 | Draft修复+功能补全+安全边界加固+回应规范细化+Token估算升级，全量 ~30.0K / 精简 ~11.5K |
| v3.7.0 | ✅ 稳定 | 按需加载架构（base 产物）+ 自检闭环（结构化JSON → 下回行为微调）+ P-Review 优先级 |
| v3.8+ | 📅 远期 | Bot 接入、真实用户测试 |

---

## 注意事项

- TherapyMind 是 AI 辅助工具，不是持证心理医生
- 不提供正式医学诊断（不使用 DSM/ICD 诊断标签）
- 不替代药物治疗建议
- 遇到危机情况，立即建议寻求线下专业帮助
