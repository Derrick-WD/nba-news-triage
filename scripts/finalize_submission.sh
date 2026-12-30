#!/usr/bin/env bash
# 生成学习通提交压缩包，命名与课程要求一致：组号_项目简称_分类器建模与评测.zip
# 用法: bash scripts/finalize_submission.sh [组号]   不传组号则保留 [组号] 占位
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GROUP="${1:-[组号]}"
OUT="/workspace/${GROUP}_NBA新闻分诊_分类器建模与评测.zip"

if [ ! -f "$ROOT/results/blind_test_record.csv" ]; then
  echo "提示：尚未检测到 results/blind_test_record.csv（20 条盲测原始凭证）。" >&2
  echo "      请先打开 docs/blind_test_tool.html 由本人真实完成盲测，再重新打包。" >&2
fi

python3.11 - "$ROOT" "$OUT" <<'PY'
import os, sys, zipfile
root, out = sys.argv[1], sys.argv[2]
EXCLUDE_FILES = {"raw_espn_articles.jsonl", "model_weights.json"}
EXCLUDE_PARTS = {"__pycache__", ".git", ".private", ".venv", "node_modules"}
EXCLUDE_PREFIX = ("blind_test_answer_key",)
count = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_PARTS]
        for fn in sorted(filenames):
            if fn in EXCLUDE_FILES or fn.startswith(EXCLUDE_PREFIX) or fn.endswith(".pyc"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            z.write(full, rel)
            count += 1
print(f"打包完成: {out} ({count} 个文件)")
PY
