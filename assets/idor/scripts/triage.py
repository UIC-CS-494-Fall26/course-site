"""Triage: score each target for broken-access-control (IDOR) risk.

  bash scripts/fetch_targets.sh          # first, to get the source
  python3 scripts/triage.py --model <name>

For each target the script collects compact evidence (object keys taken from the request,
queries that filter by an id, open REST permission callbacks, AJAX action handlers), sends
one digest per target to the model with the triage prompt, and prints the ranked table.
Open each cited file:line before you trust a score.
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _llm import ask  # noqa: E402

ROOT = pathlib.Path(__file__).parent.parent
SRC = ROOT / "targets" / "src"
PROMPTS = ROOT / "prompts"

SIGNALS = [
    ("object id from request", re.compile(r'\$_(GET|POST|REQUEST|COOKIE)\s*\[\s*[\'"][^\'"]*(id|uid|user|order|post|key)', re.I)),
    ("query filters by an id", re.compile(r'WHERE[^;]{0,80}\bid\b|->get_(row|var|results)\s*\([^)]{0,80}id', re.I)),
    ("open REST permission", re.compile(r'permission_callback[\'"]?\s*(=>|:)\s*[\'"]?__return_true', re.I)),
    ("AJAX action handler", re.compile(r'add_action\(\s*[\'"]wp_ajax(_nopriv)?_', re.I)),
    ("fetch helper by key", re.compile(r'\b(get_post|get_user_meta|get_row|get_results|get_var|findOne|findById)\s*\(', re.I)),
]
CODE_EXT = {".php", ".py", ".js", ".ts", ".tsx", ".inc", ".module", ".twig"}


def digest(target_dir, max_hits=3):
    lines = []
    for label, pat in SIGNALS:
        hits = []
        for f in target_dir.rglob("*"):
            if f.is_file() and f.suffix in CODE_EXT and "/vendor/" not in str(f) and "node_modules" not in str(f):
                try:
                    for i, ln in enumerate(f.read_text(errors="replace").splitlines(), 1):
                        if pat.search(ln):
                            hits.append(f"{f.relative_to(target_dir)}:{i}: {ln.strip()[:120]}")
                            if len(hits) >= max_hits:
                                break
                except (OSError, UnicodeError):
                    pass
            if len(hits) >= max_hits:
                break
        lines.append(f"- {label}: " + ("; ".join(hits) if hits else "none found"))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    a = ap.parse_args()
    if not SRC.exists():
        sys.exit("No source yet. Run: bash scripts/fetch_targets.sh")
    blocks = [f"### repo: {d.name}\n{digest(d)}" for d in sorted(p for p in SRC.iterdir() if p.is_dir())]
    user = (PROMPTS / "triage.md").read_text() + "\n\n" + "\n\n".join(blocks)
    system = "You are a careful security analyst. Score only on the evidence shown. Invent no file:line."
    print(ask(a.model, system, user))


if __name__ == "__main__":
    main()
