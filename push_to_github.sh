#!/bin/bash
# 用法: ./push_to_github.sh https://github.com/你的用户名/仓库名.git
# 或:   ./push_to_github.sh git@github.com:你的用户名/仓库名.git

set -e
REMOTE_URL="${1:?请传入 GitHub 仓库 URL，例如: https://github.com/username/skills.git}"

# 若尚未提交，则先提交
if ! git rev-parse HEAD &>/dev/null; then
  if [ -z "$(git config user.email)" ]; then
    echo "请先设置 Git 用户信息："
    echo "  git config user.email '你的邮箱'"
    echo "  git config user.name '你的名字'"
    exit 1
  fi
  git add -A
  git commit -m "Initial commit: add coding-project-skill-creator and common-skill-creator"
fi

# 添加远程并推送（若已存在 origin 则先删除再添加）
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE_URL"
git branch -M main
git push -u origin main

echo "已推送到 $REMOTE_URL"
