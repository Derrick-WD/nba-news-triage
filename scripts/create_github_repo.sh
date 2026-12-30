#!/usr/bin/env bash
# 一键创建 GitHub 仓库、推送本项目、并按 docs/pr_notes/ 建立 5 个真实 Issue。
# 需要：GitHub Personal Access Token（具备 repo 读写 + Issues 读写权限）
# 用法:
#   export GITHUB_TOKEN="<你的 PAT>"
#   bash scripts/create_github_repo.sh [repo-name] [public|private]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${1:-nba-news-triage}"
VISIBILITY="${2:-public}"

if [ -z "${GITHUB_TOKEN:-}" ]; then
  echo "缺少 GITHUB_TOKEN，请先 export GITHUB_TOKEN=<你的 PAT>" >&2
  exit 1
fi

# 1. 获取当前登录用户
USER="$(curl -fsSL -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "Accept: application/vnd.github+json" https://api.github.com/user \
  | python3.11 -c 'import json,sys;print(json.load(sys.stdin)["login"])')"
echo "GitHub 账号: ${USER}"

# 2. 创建仓库（已存在则复用）
CODE="$(curl -s -o /tmp/gh_repo_resp.json -w '%{http_code}' \
  -X POST -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" \
  "https://api.github.com/user/repos" \
  -d "$(python3.11 -c 'import json,sys;print(json.dumps({"name":sys.argv[1],"private":sys.argv[2]=="private","description":"NBA 新闻线索分诊分类器建模与评测（大数据与人工智能课程作业）"},ensure_ascii=False))' "$REPO" "$VISIBILITY")")"
if [ "$CODE" = "201" ]; then
  echo "仓库已创建: https://github.com/${USER}/${REPO}"
elif [ "$CODE" = "422" ]; then
  echo "仓库已存在，复用: https://github.com/${USER}/${REPO}"
else
  echo "建仓失败 HTTP ${CODE}:" >&2
  python3.11 -c 'import json;print(json.load(open("/tmp/gh_repo_resp.json")).get("message",""))' >&2
  exit 1
fi

# 3. 推送（临时在 remote URL 中带 token，推送后立即清除，避免 token 留在 .git/config）
cd "$ROOT"
git remote remove origin 2>/dev/null || true
git remote add origin "https://oauth2:${GITHUB_TOKEN}@github.com/${USER}/${REPO}.git"
git push -u origin main
git remote set-url origin "https://github.com/${USER}/${REPO}.git"
echo "代码已推送至 main 分支"

# 4. 创建 5 个真实 Issue（内容来自 docs/pr_notes/）
export GITHUB_TOKEN GITHUB_REPO="${USER}/${REPO}"
bash scripts/create_github_issues.sh

echo "完成。仓库地址: https://github.com/${USER}/${REPO}"
echo "下一步：按 docs/pr_notes/ 建立功能分支与真实 PR，在描述中写 Closes #N 关联 Issue。"
