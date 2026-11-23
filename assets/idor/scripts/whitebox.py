"""White-box access-path trace: find refs, trace identity, check the guard.

  python3 scripts/whitebox.py --model <name> \
      --file targets/src/<app>/path/to/handler.php \
      --file targets/src/<app>/path/to/wrapper.php

The script runs the three lab prompts in order and prints each table. Pass every file on
the path from the request to the object fetch, including any wrapper, parent controller, or
route file that might hold the check. Read each row against the code, then confirm a
candidate with a cross-account read (probe.py cross).
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _llm import ask  # noqa: E402

PROMPTS = pathlib.Path(__file__).parent.parent / "prompts"


def load(path):
    return f"FILE: {path}\n\n" + pathlib.Path(path).read_text(errors="replace")


def section(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


def load_prompt(name):
    return (PROMPTS / name).read_text()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--file", action="append", required=True, help="a file on the request-to-object path (repeatable)")
    a = ap.parse_args()
    code = "\n\n".join(load(f) for f in a.file)
    system = "You are a careful security analyst. Cite file:line for every row. Invent nothing."

    refs = ask(a.model, system, load_prompt("find-refs.md") + "\n\n" + code)
    section("Step 1: object references"); print(refs)
    ident = ask(a.model, system, load_prompt("trace-identity.md") + f"\n\nReferences:\n{refs}\n\nCode:\n{code}")
    section("Step 2: caller identity"); print(ident)
    guard = ask(a.model, system, load_prompt("check-authz.md") + f"\n\nReferences and identity:\n{ident}\n\nCode:\n{code}")
    section("Step 3: guards and gaps (confirm each with probe.py cross)"); print(guard)


if __name__ == "__main__":
    main()
