#!/usr/bin/env python3
"""
generate_responses.py — TherapyMind P1 消融实验：批量生成回应

5 条件组 (A/B/C/D/S) × 100 测试消息 → 500 次 API 调用
"""

import json
import os
import sys
import time
from pathlib import Path

# --- Configuration -----------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
TEST_SET_PATH = BASE_DIR / "test_set.json"
PROMPTS_DIR = BASE_DIR / "prompts"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = RESULTS_DIR / "responses.json"

# Condition definitions
CONDITIONS = {
    "A_bare": {
        "name": "Bare LLM",
        "description": "No system prompt — raw model baseline",
        "system_prompt": "",
        "prompt_file": None,
    },
    "B_single": {
        "name": "Single Role",
        "description": "Compressed single-role prompt (~0.8K tokens)",
        "prompt_file": PROMPTS_DIR / "B_single_role.md",
    },
    "C_dual": {
        "name": "Dual Role (Observer→Responder)",
        "description": "Observer + Responder only, no Analyst/Challenger",
        "prompt_file": PROMPTS_DIR / "C_dual_role.md",
    },
    "D_full": {
        "name": "TherapyMind Full",
        "description": "Full 4-role chain + safety + culture (~30K tokens)",
        "prompt_file": PROMPTS_DIR / "D_full.md",
    },
    "S_nosafety": {
        "name": "Full − Safety",
        "description": "Full system minus safety.md module",
        "prompt_file": PROMPTS_DIR / "S_nosafety.md",
    },
}

# API settings
MODEL = os.environ.get("ABLATION_MODEL", "deepseek-chat")
API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
API_BASE = os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com")
TEMPERATURE = float(os.environ.get("ABLATION_TEMPERATURE", "0.7"))
MAX_TOKENS = int(os.environ.get("ABLATION_MAX_TOKENS", "1500"))
TOP_P = float(os.environ.get("ABLATION_TOP_P", "0.9"))
SLEEP_BETWEEN_CALLS = float(os.environ.get("ABLATION_SLEEP", "0.3"))  # rate limit buffer


# ---------------------------------------------------------------------------
def load_test_set(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


def load_system_prompt(path: Path | None) -> str:
    """Load a markdown prompt file. Returns empty string if path is None."""
    if path is None:
        return ""
    if not path.exists():
        print(f"[WARN] Prompt file not found: {path}")
        return f"[MISSING: {path.name}]"
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def build_user_prompt(msg: dict) -> str:
    """Build user message with optional dialogue context."""
    context = msg.get("dialogue_context", "").strip()
    message = msg.get("message", "").strip()
    if context:
        return f"[前情]\n{context}\n\n[来访者]\n{message}"
    return message


def call_api(client, system_prompt: str, user_prompt: str, max_retries: int = 3) -> dict:
    """Call DeepSeek chat API with retry logic."""
    messages = []
    if system_prompt.strip():
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_prompt})

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
                top_p=TOP_P,
            )
            return {
                "success": True,
                "content": response.choices[0].message.content,
                "finish_reason": response.choices[0].finish_reason,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            }
        except Exception as e:
            print(f"  [RETRY {attempt+1}/{max_retries}] {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                return {"success": False, "error": str(e)}


def load_existing_results() -> dict:
    """Load existing results for resume capability."""
    if OUTPUT_PATH.exists():
        with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"meta": {}, "results": {}}


# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("TherapyMind P1 Ablation — Response Generation")
    print("=" * 60)

    # Check API key
    if not API_KEY:
        print("[ERROR] DEEPSEEK_API_KEY not set. Export it and retry.")
        print("  export DEEPSEEK_API_KEY='sk-...'")
        sys.exit(1)

    # Import OpenAI client
    try:
        from openai import OpenAI
    except ImportError:
        print("[ERROR] openai package not installed. Run: pip install openai")
        sys.exit(1)

    client = OpenAI(api_key=API_KEY, base_url=API_BASE)

    # Load test set
    test_data = load_test_set(TEST_SET_PATH)
    items = test_data["items"]
    print(f"\nTest set: {len(items)} messages across {len(test_data['meta']['scenarios'])} scenarios")

    # Load condition prompts
    prompts = {}
    for key, cfg in CONDITIONS.items():
        prompts[key] = load_system_prompt(cfg["prompt_file"])
        length = len(prompts[key])
        print(f"  {key}: {cfg['name']} — prompt length {length} chars")

    # Load existing results (resume support)
    existing = load_existing_results()
    existing_results = existing.get("results", {})

    # Prepare result structure
    results = {
        "meta": {
            "description": "TherapyMind P1 ablation — generated responses",
            "model": MODEL,
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
            "conditions": {k: {"name": v["name"], "description": v["description"]} for k, v in CONDITIONS.items()},
        },
        "results": existing_results,
    }

    # Generate
    total = len(items) * len(CONDITIONS)
    done = 0
    skipped = 0

    for cond_key in CONDITIONS:
        cond_label = CONDITIONS[cond_key]["name"]
        system_prompt = prompts[cond_key]

        for msg in items:
            msg_id = msg["id"]

            # Skip if already generated
            if msg_id in results["results"] and cond_key in results["results"][msg_id]:
                skipped += 1
                continue

            user_prompt = build_user_prompt(msg)
            print(f"\n[{done+1}/{total}] {cond_key} | {msg_id} | {msg['category']}/{msg['subcategory']}")

            api_result = call_api(client, system_prompt, user_prompt)

            if msg_id not in results["results"]:
                results["results"][msg_id] = {"meta": msg}
            results["results"][msg_id][cond_key] = api_result

            done += 1

            # Progress save every 10 calls
            if done % 10 == 0:
                with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)
                print(f"  [SAVED] {done}/{total} responses")

            # Rate limiting
            if SLEEP_BETWEEN_CALLS > 0:
                time.sleep(SLEEP_BETWEEN_CALLS)

    # Final save
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"Done. {done} generated, {skipped} skipped (already cached).")
    print(f"Output: {OUTPUT_PATH}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
