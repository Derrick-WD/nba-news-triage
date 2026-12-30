#!/usr/bin/env bash
# 在已创建的 GitHub 仓库中，按 docs/pr_notes/ 建立 5 个真实 Issue。
# 用法:
#   export GITHUB_TOKEN="<你的 Personal Access Token>"   # 需要 repo 权限
#   export GITHUB_REPO="<owner>/nba-news-triage"
#   bash scripts/create_github_issues.sh
# 注意：脚本不会打印 token；PR 需由真实代码分支推送后在 GitHub 创建并关联对应 Issue。
set -euo pipefail

if [ -z "${GITHUB_TOKEN:-}" ] || [ -z "${GITHUB_REPO:-}" ]; then
  echo "缺少 GITHUB_TOKEN 或 GITHUB_REPO，请先设置后再运行。" >&2
  echo "示例：export GITHUB_REPO=yourname/nba-news-triage" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
for f in "$ROOT"/docs/pr_notes/issue_*.md; do
  title="$(head -1 "$f" | sed 's/^# *//')"
  body="$(cat "$f")"
  payload="$(python3.11 -c 'import json,sys; print(json.dumps({"title":sys.argv[1],"body":sys.argv[2]},ensure_ascii=False))' "$title" "$body")"
  code="$(curl -s -o /tmp/gh_issue_resp.json -w '%{http_code}' \
    -X POST -H "Authorization: Bearer ${GITHUB_TOKEN}" \
    -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" \
    "https://api.github.com/repos/${GITHUB_REPO}/issues" -d "$payload")"
  if [ "$code" = "201" ]; then
    num="$(python3.11 -c 'import json;print(json.load(open("/tmp/gh_issue_resp.json"))["number"])')"
    echo "已创建 Issue #${num}: ${title}"
  else
    echo "创建失败 HTTP ${code}: ${title}" >&2
    python3.11 -c 'import json;d=json.load(open("/tmp/gh_issue_resp.json"));print(d.get("message",""))' >&2
    exit 1
  fi
done
echo "Issue 创建完成。请为每个分支创建真实 PR 并关联对应 Issue（关联写法：Closes #1）。"
