import io, os, re, sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "paper-deck-pipeline")
BLOCK = (
    "\n# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。\n"
    "try:\n"
    "    sys.stdout.reconfigure(encoding=\"utf-8\")\n"
    "    sys.stderr.reconfigure(encoding=\"utf-8\")\n"
    "except Exception:  # 老 Python / 非标准流\n"
    "    pass\n"
)

targets = []
for sub in ("scripts", "install"):
    d = os.path.join(BASE, sub)
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".py"):
            targets.append(os.path.join(d, fn))

for path in targets:
    with io.open(path, encoding="utf-8") as f:
        src = f.read()
    if "reconfigure" in src:
        print("skip  ", path)
        continue
    lines = src.split("\n")
    idx = -1
    for i, ln in enumerate(lines):
        if ln.startswith("import ") or ln.startswith("from "):
            idx = i
    if idx < 0:
        # 没有顶层 import：在模块 docstring 之后插
        idx = 0
        for i, ln in enumerate(lines[:10]):
            if ln.strip().startswith('"""') and i == 0:
                idx = 1
                break
    if not re.search(r"^import sys\b", src, re.M):
        lines.insert(idx + 1, "import sys")
        idx += 1
    lines.insert(idx + 1, BLOCK)
    out = "\n".join(lines)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(out)
    print("patch ", path)
