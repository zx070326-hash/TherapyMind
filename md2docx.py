"""Convert TherapyMind markdown to DOCX — simplified table-safe version."""
import re
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor

FONT = "微软雅黑"
FS = 10.5
MARGIN = Cm(2)

def convert(md_path, docx_path):
    doc = Document()
    s = doc.styles["Normal"]
    s.font.name = FONT
    s.font.size = Pt(FS)
    s.paragraph_format.space_after = Pt(2)
    s.paragraph_format.line_spacing = 1.15
    for sec in doc.sections:
        sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = MARGIN

    with open(md_path, encoding="utf-8") as f:
        lines = f.readlines()

    in_table = False
    for line in lines:
        line = line.rstrip()
        if not line.strip():
            in_table = False
            continue
        if re.match(r"^[-*_]{3,}$", line):
            continue
        if line.startswith("|"):
            in_table = True
            continue
        if re.match(r"^(#{1,4})\s", line):
            in_table = False
            lv = len(re.match(r"^(#+)", line).group(1))
            h = doc.add_heading(line.lstrip("#").strip(), level=lv)
            for r in h.runs:
                r.font.name = FONT
            continue
        if line.startswith("```"):
            continue
        m = re.match(r"^>\s*(.*)", line)
        if m:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            run = p.add_run(m.group(1).strip())
            run.font.name = FONT
            run.font.size = Pt(FS)
            run.italic = True
            continue
        if re.match(r"^(\s*)[-*]\s+", line) or re.match(r"^\s*\d+[\.\)]\s+", line):
            p = doc.add_paragraph(style="List Bullet")
            p.clear()
            run = p.add_run(re.sub(r"^[\s\d\.\-\*\)]+", "", line).strip())
            run.font.name = FONT
            run.font.size = Pt(FS)
            continue
        line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        line = re.sub(r"`([^`]+)`", r"\1", line)
        line = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", line)
        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.name = FONT
        run.font.size = Pt(FS)

    doc.save(docx_path)
    print(f"[OK] {docx_path}")

if __name__ == "__main__":
    base = Path(__file__).parent
    targets = [
        ("README.md",           "TherapyMind_项目说明_v3.7.0.docx"),
        ("AGENTS.md",           "TherapyMind_技术架构_v3.7.0.docx"),
        ("07_能力评估报告.md",  "TherapyMind_能力评估报告_v3.7.0.docx"),
    ]
    for src, dst in targets:
        sp = base / src
        dp = base / dst
        if sp.exists():
            convert(str(sp), str(dp))
        else:
            print(f"[MISS] {sp}")
    print("Done.")
