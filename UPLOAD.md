# 将本目录上传到 GitHub Skills 仓库

按以下步骤在终端执行即可把当前 skills 内容推送到你的 GitHub 仓库。

**快捷方式**：若已配置好 Git 用户信息，可直接执行（把 URL 换成你的仓库地址）：
```bash
cd /Users/xujingyi/code/OpenSource/Qwen3-VL-main/skills-repo-upload
./push_to_github.sh https://github.com/你的用户名/仓库名.git
```

## 1. 进入目录

```bash
cd /Users/xujingyi/code/OpenSource/Qwen3-VL-main/skills-repo-upload
```

## 2. 配置 Git 用户（若尚未配置过）

若从未设置过全局 `user.name` / `user.email`，可只在本仓库设置：

```bash
git config user.email "你的邮箱@example.com"
git config user.name "你的名字或 GitHub 用户名"
```

## 3. 首次提交

```bash
git add -A
git commit -m "Initial commit: add coding-project-skill-creator and common-skill-creator"
```

## 4. 添加 GitHub 远程并推送

把下面的 `YOUR_USERNAME` 和 `YOUR_REPO` 换成你的 GitHub 用户名和仓库名（例如仓库 `https://github.com/xxx/skills` 则 USERNAME=xxx, REPO=skills）：

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

若使用 SSH：

```bash
git remote add origin git@github.com:YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

## 若 GitHub 上还没有仓库

1. 打开 https://github.com/new
2. 仓库名填例如 `skills`，可见性选 Public，**不要**勾选 “Add a README”
3. 创建后复制仓库 URL，按上面第 4 步的 `git remote add` 和 `git push` 执行即可。
