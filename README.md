# 问卷星问卷生成 Skill

当代大学生的各项课程作业均需要用到问卷星等平台来获取问卷信息，该 Skill 旨在帮助大家把 Word 文档转化为可编辑的问卷星问卷，提升工作效率。目前适用于 Codex。

这是一个用于辅助创建问卷星问卷草稿的 Codex Skill 项目。它的目标是让用户用半结构化 Word 文档描述问卷，随后由 Skill 自动解析题目、校验格式、生成复核稿，并在用户确认后尝试通过问卷星官方 CLI 创建问卷草稿。

默认策略是安全优先：先复核，再创建；只创建草稿，不自动发布；API Key 只在运行时临时输入或通过环境变量传递，不写入项目文件。

> **重要：自动创建问卷必须依赖问卷星官方 CLI。**
>
> 本项目的解析、校验、复核稿和导入文本生成可以离线完成；但要把问卷真正创建到问卷星账号里，必须安装并可运行 `wjx-cli`。如果没有 CLI，只能生成 `*.wjx-import.txt`，再由用户手动复制到问卷星网页端导入。

## 项目结构

```text
wjx-questionnaire-builder/
  SKILL.md
  agents/
    openai.yaml
  references/
    wjx-question-format.md
  scripts/
    parse_docx.py
    validate_questionnaire.py
    render_review.py
    create_wjx_draft.py
    build_docx_assets.py
  assets/
    templates/
      semistructured-questionnaire.docx
    examples/
      customer-satisfaction.docx
      invalid-missing-options.docx
```

## 支持的题型

第一版重点支持普通调研问卷中最常见的题型：

- 单选题
- 多选题
- 填空题
- 量表题
- 矩阵量表题
- 说明段落

暂不覆盖考试分值、正确答案、文件上传、排序题、NPS 专用语义、复杂跳题逻辑、配额逻辑和自动发布。

## Word 文档写法

Word 文档采用“自然语言 + 少量稳定标记”的半结构化格式。

示例：

```text
客户满意度调研

本问卷用于了解客户对近期服务体验的评价，预计用时 3 分钟。

[单选][必答] 您的主要购买渠道是？
A. 线上商城
B. 线下门店
C. 朋友推荐
D. 其他

[多选][可选][最多3项] 您选择产品时最关注哪些因素？
- 产品质量
- 服务态度
- 价格
- 品牌口碑

[填空][短文本] 您所在的城市是？

[量表][1-5][必答] 您对整体体验的满意程度是？

[矩阵量表][1-5][必答] 请评价以下服务维度
行：产品质量；服务态度；响应速度
列：非常不满意；不满意；一般；满意；非常满意

[说明] 感谢您的反馈，所有数据仅用于改进产品与服务。
```

更完整的格式说明见：

```text
wjx-questionnaire-builder/references/wjx-question-format.md
```

## 基本使用流程

进入 Skill 目录：

```powershell
cd "D:\天马行空工具研发\问卷星skill agent\wjx-questionnaire-builder"
```

解析 Word：

```powershell
python scripts/parse_docx.py assets/examples/customer-satisfaction.docx --out questionnaire.json
```

校验问卷结构：

```powershell
python scripts/validate_questionnaire.py questionnaire.json --out validation.json
```

生成复核稿和问卷星导入文本：

```powershell
python scripts/render_review.py questionnaire.json --validation validation.json --out review.md --bulk-out wjx-import.txt
```

创建前请先阅读 `review.md`，确认题目、题型、选项、必答状态、矩阵行列都正确。

## 创建问卷星草稿（必须安装 CLI）

本项目自动创建问卷星草稿时必须使用问卷星官方 `wjx-cli`。当前已将 `wjx-cli` 下载到：

```text
D:\apps\wjx-cli
```

可用启动器：

```text
D:\apps\wjx-cli\wjx.cmd
D:\apps\wjx-cli\wjx.ps1
```

验证 CLI：

```powershell
& "D:\apps\wjx-cli\wjx.cmd" --version
& "D:\apps\wjx-cli\wjx.cmd" --help
```

### 获取问卷星 API Key

自动创建问卷星草稿需要问卷星 API Key。获取流程：

1. 打开问卷星官方 API Key 入口：

   ```text
   https://www.wjx.cn/weixinlogin.aspx?redirecturl=%2Fnewwjx%2Fmanage%2Fuserinfo.aspx%3FshowApiKey%3D1
   ```

2. 使用微信扫码登录问卷星账号。
3. 登录后进入个人信息/API Key 页面。
4. 复制页面显示的 API Key。
5. 不要把 API Key 写进 README、代码、JSON、日志或公开聊天记录。

拿到 API Key 后可先验证 CLI 连接：

```powershell
& "D:\apps\wjx-cli\wjx.cmd" doctor --api-key "你的APIKey"
```

如果是私有化部署环境，请把 `www.wjx.cn` 换成对应域名，并在创建时额外传入 `--base-url`。

官方推荐安装方式：

```powershell
npm install -g wjx-cli
```

创建草稿：

```powershell
python scripts/create_wjx_draft.py questionnaire.json --create
```

如果没有设置 `WJX_API_KEY`，脚本会在运行时隐藏输入 API Key。脚本不会把 API Key 写入文件。

也可以临时使用环境变量：

```powershell
$env:WJX_API_KEY="你的问卷星 API Key"
python scripts/create_wjx_draft.py questionnaire.json --create
Remove-Item Env:\WJX_API_KEY
```

如果本机没有安装 `wjx-cli`，脚本会降级生成 `*.wjx-import.txt`，可以手动复制到问卷星网页端的文本导入/AI 创建入口中使用。

注意：没有 `wjx-cli` 或没有有效 API Key 时，系统不能自动创建问卷星问卷，只能生成导入文本。

## 重新生成模板和示例

模板和示例 Word 由脚本生成：

```powershell
python scripts/build_docx_assets.py
```

生成结果：

- `assets/templates/semistructured-questionnaire.docx`
- `assets/examples/customer-satisfaction.docx`
- `assets/examples/invalid-missing-options.docx`

## 校验与测试

推荐至少跑下面三类检查：

```powershell
python scripts/parse_docx.py assets/examples/customer-satisfaction.docx --out questionnaire.json
python scripts/validate_questionnaire.py questionnaire.json --out validation.json
python scripts/render_review.py questionnaire.json --validation validation.json --out review.md --bulk-out wjx-import.txt
```

异常样例应当校验失败：

```powershell
python scripts/parse_docx.py assets/examples/invalid-missing-options.docx --out invalid.json
python scripts/validate_questionnaire.py invalid.json --out invalid-validation.json
```

## 安全约定

- 不要把问卷星 API Key 写进 README、示例、JSON、日志或代码。
- 默认只创建草稿，不自动发布。
- 如果用户要求发布，必须在草稿创建后再次明确确认。
- 创建失败时优先提供导入文本作为人工兜底方案。

## 安装到 Codex Skills

当前 Skill 位于项目目录：

```text
D:\天马行空工具研发\问卷星skill agent\wjx-questionnaire-builder
```

如需让 Codex 自动发现，可将整个 `wjx-questionnaire-builder` 文件夹复制到：

```text
C:\Users\25095\.codex\skills
```

复制后，在新的 Codex 会话中即可通过 `$wjx-questionnaire-builder` 触发使用。
