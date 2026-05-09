# TherapyMind — Modular AI Counseling Agent for Culturally-Grounded Mental Health Support

> **Research Prototype** · v3.7.0 · Created by **[YOUR_NAME]** · **[YOUR_UNIVERSITY]**, China  
> Project started: May 2026 · Actively maintained

---

## Overview

TherapyMind is an integrative-approach AI counseling agent built on top of LLMs via modular prompt compilation. Unlike fine-tuning-based systems (SoulChat, MeChat, CPsyCoun), TherapyMind achieves clinical depth through a **compiled prompt architecture**: 18 source modules are organized into 3 layers and compiled into a single system prompt, enabling rapid iteration without retraining.

**Core innovations:**

- **3-Layer Modular Compilation**: 18 source files → 3 compilation targets (full ~31.5K / base ~13.5K / lite ~13K tokens)
- **4-Role Internal Review Chain (4R-IRC)**: Observer → Analyst → Challenger → Responder, with cultural awareness embedded at every stage
- **5-Layer Safety System**: Crisis protocol → Acute emotion protection → Agitation buffer → Silence timeout → Input security
- **Chinese Cultural Adaptation**: 11 cultural themes + 12 prohibited phrases + cultural rollback protocol
- **Self-Check Closed Loop**: Structured JSON self-evaluation → next-session behavioral adjustment via P-Review

## Why This Approach?

| Dimension | Fine-tuning (SoulChat, MeChat) | TherapyMind (Prompt Compilation) |
|-----------|-------------------------------|----------------------------------|
| Iteration speed | Hours–days (retrain) | Seconds (recompile) |
| Model flexibility | Locked to base model | Any LLM (DeepSeek, Claude, GPT-4) |
| Transparency | Weights are opaque | Full prompt is inspectable |
| Cultural adaptation | Requires new training data | Edit `culture_cn.md`, recompile |
| Multi-school integration | Hard to mix in training | 8 schools coexist in prompt |

## Architecture

```
src/
├── core/           # Layer 1 — Always loaded (7 modules)
│   ├── identity.md
│   ├── session_lifecycle.md
│   ├── parameters.md
│   ├── topic_autonomy.md
│   ├── safety.md           # ★ Single source of truth for safety
│   ├── four_roles.md        # 4R-IRC + cultural awareness
│   └── golden_rules.md
├── effort/         # Layer 2 — Loaded by Effort level
│   ├── e2_structured.md
│   ├── e3_clinical.md
│   ├── e4_expert.md
│   └── e5_extreme.md
├── modes/          # Layer 2 — Loaded by mode
│   ├── report_format.md
│   └── socratic_rules.md
└── context/        # Layer 3 — Loaded by topic
    ├── culture_cn.md        # 11 themes + safety checks
    ├── toolkit_theories.md  # 8 schools + decision tree
    ├── toolkit_defense.md   # Defense mechanisms + resistance
    ├── autonomy_and_phases.md
    └── toolkit_scales.md    # PHQ-9, GAD-7, DASS-21, PHQ-15, CORE-10
```

**Compilation:**
```bash
python build_prompt.py           # Full: ~31,500 tokens
python build_prompt.py --base    # Base (L1 + on-demand index): ~13,500 tokens
python build_prompt.py --l1      # Lite (L1 only): ~13,000 tokens
```

## Features

### Therapeutic Capabilities
- **5-Level Effort**: E1 (quick empathy) → E5 (expert-level analysis with neuroscience)
- **5-Level Autonomy**: Fully following → Plan-driven, with topic-level override
- **8 Therapeutic Schools**: CBT, Psychodynamic, Humanistic, DBT, ACT, Mindfulness, Narrative, SFBT
- **4-Phase Treatment**: Assessment → Working → Consolidation → Termination
- **Narrative Tracking**: Story arcs + milestones (named by the client)
- **Scale Administration**: PHQ-9, GAD-7, DASS-21, PHQ-15, CORE-10 with stress protection

### Safety
- P1: Crisis protocol (suicide/self-harm/psychosis → hotline + referral)
- P2: Acute emotion protection (forced E1, suspend analysis)
- Agitation buffer, silence timeout, input security (prompt injection defense)

### Chinese Cultural Adaptation
- 11 themes: somatization, family dynamics, shame/face, indirect expression, intergenerational trauma, help-seeking shame, authority expectations, involution/education pressure, internet subculture vocabulary, only-child psychology, gender role expectations
- 12 prohibited phrases with alternatives
- 4-role cultural awareness pipeline (Observer → Analyst → Challenger → Responder)

## Engineering

- **14 test scripts** covering safety, cultural adaptation, boundary cases
- **10,000-case grey-zone simulation** (`sim_greyzone.py`)
- **Profile persistence** via `memory_manager.py` (9 CLI commands, atomic writes, auto-backup)
- **Session recovery**: Auto-draft every 5 turns + 24h expiry

## Important Disclaimers

- **TherapyMind is a research prototype, NOT a licensed therapist**
- Does not provide formal medical diagnosis (no DSM/ICD labels)
- Does not replace medication advice
- For crisis situations, immediately seek professional help
- Built-in China crisis hotline: 400-161-9995

## Version History

| Version | Date | Highlights |
|---------|------|-----------|
| v1.0 | 2026-05-05 | Initial design: 3 depths + 3 outputs + 8 schools |
| v3.0 | 2026-05-05 | 5-level Effort + 4-role review chain + cultural adaptation |
| v3.5 | 2026-05-06 | Modular architecture: 15 source files + compilation |
| v3.6.0 | 2026-06 | Scale system + 5-layer safety + session recovery |
| v3.7.0 | 2026-06 | On-demand loading + self-check closed loop + P-Review |

See [changelog.md](changelog.md) for full history.

## Citation

If you use TherapyMind in your research, please cite:

```bibtex
@misc{therapymind2026,
  title={TherapyMind: A Modular Prompt Compilation Architecture for Culturally-Grounded AI Counseling Agents},
  author={[YOUR_NAME]},
  year={2026},
  note={GitHub repository: https://github.com/[YOUR_GITHUB]/TherapyMind}
}
```

(arXiv preprint coming soon — BibTeX will be updated)

## License

This project is for research and personal use. See [LICENSE](LICENSE) for details.

## Contact

- **Author**: [YOUR_NAME]
- **Affiliation**: [YOUR_UNIVERSITY], China
- **Email**: [YOUR_EMAIL]
- **GitHub**: [YOUR_GITHUB]
