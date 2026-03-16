# Skill 编写最佳实践

本文档整合了 Claude Skills 的核心编写原则和最佳实践。

## 目录

- [核心原则](#核心原则)
- [命名规范](#命名规范)
- [Description 编写指南](#description-编写指南)
- [渐进式披露](#渐进式披露)
- [工作流设计](#工作流设计)
- [脚本最佳实践](#脚本最佳实践)
- [反模式清单](#反模式清单)
- [质量检查清单](#质量检查清单)

---

## 核心原则

### 1. 简洁至上

上下文窗口是公共资源。每个 token 都要问自己：
- "模型真的需要这个解释吗？"
- "这段内容值得占用 token 吗？"

**好的示例 (约 50 tokens):**
````markdown
## 提取 PDF 文本

使用 pdfplumber 提取文本：

```python
import pdfplumber

with pdfplumber.open("file.pdf") as pdf:
    text = pdf.pages[0].extract_text()
```
````

**差的示例 (约 150 tokens):**
```markdown
## 提取 PDF 文本

PDF（便携式文档格式）是一种常见的文件格式...
要从 PDF 中提取文本，你需要使用一个库...
首先，你需要使用 pip 安装它...
```

### 2. 自由度匹配

根据任务的脆弱性和可变性匹配指令的具体程度。

| 自由度 | 适用场景 | 示例 |
|--------|----------|------|
| **高** | 多种方法都可行 | 代码审查流程 |
| **中** | 有首选模式但允许变化 | 带参数的脚本 |
| **低** | 操作脆弱、一致性关键 | 数据库迁移 |

---

## 命名规范

使用 **动名词形式** (verb + -ing)。

**好的命名:**
- `processing-pdfs`
- `analyzing-spreadsheets`
- `managing-databases`

**可接受的替代:**
- 名词短语: `pdf-processing`
- 动作导向: `process-pdfs`

**避免:**
- 模糊名称: `helper`, `utils`, `tools`
- 过于通用: `documents`, `data`, `files`

---

## Description 编写指南

`description` 字段用于 Skill 发现，必须包含：
1. **做什么** - Skill 的功能
2. **什么时候用** - 触发场景和关键词

### 关键规则

**始终使用第三人称**：
- ✅ "处理 Excel 文件并生成报告"
- ❌ "我可以帮你处理 Excel 文件"

### 示例

```yaml
# PDF 处理
description: 从 PDF 文件中提取文本和表格，填写表单，合并文档。当处理 PDF 文件或用户提到 PDF、表单、文档提取时使用。

# Git 提交助手
description: 通过分析 git diff 生成描述性提交信息。当用户请求帮助编写提交信息或审查暂存更改时使用。
```

---

## 渐进式披露

SKILL.md 作为概览，指向详细材料。三级加载系统：

| 级别 | 内容 | 大小限制 |
|------|------|----------|
| 元数据 | name + description | ~100词，始终加载 |
| SKILL.md body | 核心指令 | <500行，触发时加载 |
| Bundled resources | 详细参考 | 无限制，按需加载 |

### 目录结构

```
[environment_root]/[skill-name]/
├── SKILL.md (required)
│   ├── YAML frontmatter: name (≤64字符) + description (≤1024字符)
│   └── Markdown instructions
└── Bundled Resources (optional)
    ├── scripts/          - 可执行代码 (Python/Bash等)
    ├── references/       - 参考文档 (按需加载)
    └── assets/           - 输出资源 (模板、图标等)
```

### 重要：避免深层嵌套引用

保持引用**一层深度**：

**差的示例:**
```
SKILL.md → advanced.md → details.md → 实际信息
```

**好的示例:**
```
SKILL.md → advanced.md (完整信息)
         → reference.md (完整信息)
```

---

## 工作流设计

### 顺序工作流

适用于有明确步骤顺序的任务。

````markdown
## 文档处理流程

**步骤 1: 分析文档**
运行: `python scripts/analyze.py input.pdf`
✓ 检查点: 确认输出 fields.json 存在

**步骤 2: 验证字段**
运行: `python scripts/validate.py fields.json`
✓ 检查点: 无错误输出

**步骤 3: 处理文档**
运行: `python scripts/process.py input.pdf fields.json output.pdf`
✓ 检查点: 输出文件可正常打开
````

### 条件工作流

适用于需要根据情况选择不同路径的任务。

```markdown
## 文档修改工作流

1. 确定修改类型:
   **创建新内容?** → 执行 "创建工作流"
   **编辑现有内容?** → 执行 "编辑工作流"

2. 创建工作流:
   - 使用 docx-js 库
   - 从头构建文档

3. 编辑工作流:
   - 解压现有文档
   - 直接修改 XML
   - 每次修改后验证
```

### 反馈循环

适用于需要验证和迭代的任务。

```markdown
## 验证-修复循环

1. 编辑 `word/document.xml`
2. **立即验证**: `python scripts/validate.py unpacked_dir/`
3. 如验证失败：
   - 查看错误信息
   - 修复问题
   - 再次运行验证
4. **只有验证通过后才继续**
```

### 检查清单模式

适用于复杂多步骤任务。

````markdown
## 研究综合工作流

复制此检查清单并跟踪进度:

```
研究进度:
- [ ] 步骤 1: 阅读所有源文档
- [ ] 步骤 2: 识别关键主题
- [ ] 步骤 3: 交叉引用论点
- [ ] 步骤 4: 创建结构化摘要
- [ ] 步骤 5: 验证引用
```
````

---

## 脚本最佳实践

### 解决问题，不要推卸

脚本应处理错误条件，而不是推给模型。

**好的示例:**
```python
def process_file(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        print(f"文件 {path} 未找到，创建默认文件")
        with open(path, 'w') as f:
            f.write('')
        return ''
```

### 避免魔法数字

```python
# 好: 有说明
REQUEST_TIMEOUT = 30  # HTTP 请求通常在 30 秒内完成
MAX_RETRIES = 3       # 三次重试平衡可靠性和速度

# 差: 无说明
TIMEOUT = 47
RETRIES = 5
```

### MCP 工具引用格式

使用完全限定的工具名称：`ServerName:tool_name`

```markdown
使用 BigQuery:bigquery_schema 工具获取表结构。
使用 GitHub:create_issue 工具创建问题。
```

---

## 反模式清单

| 反模式 | 问题 | 正确做法 |
|--------|------|----------|
| Windows 路径 | `scripts\helper.py` 在 Unix 出错 | 使用 `scripts/helper.py` |
| 选项过多 | "可以用 pypdf、pdfplumber、PyMuPDF..." | 提供默认选项 + 备选 |
| 时间敏感信息 | "2025年8月前用旧 API" | 使用"旧模式"章节 |
| 术语不一致 | 混用"端点"、"URL"、"路由" | 选择一个术语坚持使用 |
| 深层嵌套引用 | A.md → B.md → C.md | 保持一层深度 |
| 假设工具已安装 | "使用 pdf 库处理文件" | 明确依赖：`pip install pypdf` |

---

## 质量检查清单

分享 Skill 前，验证以下项目：

### 核心质量
- [ ] Description 包含功能描述和触发场景
- [ ] SKILL.md body 少于 500 行
- [ ] 无时间敏感信息
- [ ] 全文术语一致
- [ ] 文件引用保持一层深度

### 代码和脚本
- [ ] 脚本解决问题而非推给模型
- [ ] 错误处理明确且有帮助
- [ ] 无"魔法数字"
- [ ] 所需包在说明中列出
- [ ] 无 Windows 风格路径

### 测试
- [ ] 设计至少三个测试提问
- [ ] 包含正常请求、边缘情况、不应触发的请求

---

## 评估驱动开发

**在编写大量文档前先设计测试**，确保 Skill 解决真实问题。

### 开发流程

1. **识别差距**: 让模型执行代表性任务，记录失败点
2. **设计测试**: 构建三个测试提问
3. **建立基线**: 观察没有 Skill 时的表现
4. **编写最小指令**: 只创建足够解决差距的内容
5. **迭代**: 执行测试，观察结果，改进
