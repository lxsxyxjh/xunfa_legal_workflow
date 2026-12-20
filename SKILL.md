---
name: xunfa-legal-workflow
description: 诉讼文书与案件/检索报告起草、检查改错、证据组卷与标准Word导出必须使用。凡用户要求写、改、审或检查起诉状、答辩状、上诉状、申请书、代理意见、质证意见、开庭提纲、证据目录、判决书、案件报告、办案方案、类案检索报告、法律意见书等法律文书，或要求整理证据PDF、排版导出Word、查法条、查企业工商、找类案/指导性案例时，都应优先触发本技能。
---

# xunfa 法律文书工作流

内置本地规则校验、Word导出、证据组卷与案例检索入口：`python scripts/xunfa.py`。

## 一、核心红线（优先遵守）

1. **文风与口吻**：
   - 使用平实克制的律师实务表达；禁用套话、伪专业黑话、营销号词与旁观者口吻（完整词表已内置于 `scripts/legal_review.py`，诉讼文书跑 `prepare` 会自动拦截）。
   - 直接用第一人称办案视角陈述，不写第三方指挥口吻。
   - 不把写作要求印成文件名或标题标签（不加“精简版”“大白话版”等括号后缀）。
   - 极简小括号：除案号、文号及必需简称外，标题和正文不随意加括号补充解释。
   - 不用“结论先行+冒号”总分结构；“综上所述”仅在尾段用一次。
2. **法律准确性**：
   - 严格区分“法人”（组织本身）与“法定代表人”（自然人），股权保全写“冻结”不写“查封”。
   - 法条须通过元典 MCP（`yuandian_get_legal_article_detail`）逐字核验现行原文，严禁默写；法规名称不带修订年份括号。
   - 案例须写明真实案号或官方入库编号，含简明案情、裁判要旨与本案适用，**不标注检索工具来源**。
   - 能直接引用法条、合同条款、函件或裁判原文的，一律用冒号加双引号（`：“……”`）逐字照录。
3. **办案常识**：
   - 报告/方案按“基本案情 → 下一步办案方案 → 法律依据 → 类似案例”直奔主题，区分常规动作与高门槛备选；未结在审案件直接请当事人提供材料，不机械建议“去法院调卷”。
   - 涉及多文件先清点全卷；音视频优先查已有文字稿/笔录；地域口径存在分化的争议诉求先查当地近年判例。
   - Windows 临时文本必须用原生 Windows 路径（工作区临时目录、`%TEMP%` 或 Desktop），严禁传 `/tmp`。

## 二、任务路由与命令

| 任务 | 必读文档 | 标准命令 |
|---|---|---|
| 起草/导出诉讼文书或报告 Word | [文书起草规范](references/document-drafting.md) | 诉讼文书先跑 `prepare`（确认 `itemErrors: 0`、`ruleIssues: 0`），再跑 `docx`；报告类直接跑 `docx`（**严禁另起 `python-docx` 手写**） |
| 证据目录与证据材料 PDF 组卷 | [证据组卷规范](references/evidence-assembly.md) | `python scripts/xunfa.py evidence --manifest <manifest.json>`（**严禁手写 PDF/Word 组卷脚本**） |
| 检查与修订既有诉讼/司法文书 | [法律文书检查](references/document-review.md) | `prepare` 体检 → 交付报告等用户确认 → `apply` 零篡改输出 |
| 企业工商、法条核验、类案检索 | [法律检索与核验](references/law-retrieval.md) | 企业/法条走元典 MCP（禁用 `hall_detect`）；案例走 `case-search` / `case-detail` |
| 合同/和解/调解/还款协议审查 | 独立技能 `xunfa-contract-review` | 转交对应技能处理 |
| 人身侵权衔接意外险/驾乘险另诉 | [意外险另诉指引](references/accident-insurance-guide.md) | 按需阅读 |

### 常用命令速查

```bash
# 1. 诉讼文书规则自检 / 检查上下文生成
python scripts/xunfa.py prepare --text-file "<txt路径>" --output "<ctx.json>"

# 2. 标准 Word 导出（需京师页眉 Logo/水印/地址页脚加 --brand jingsh）
python scripts/xunfa.py docx --input "<txt路径>" --output "<输出路径>.docx" [--brand jingsh] [--settings '{...}']

# 3. 证据材料 PDF + 证据目录 Word 一步生成
python scripts/xunfa.py evidence --manifest "<manifest.json>"

# 4. 人民法院案例库检索（多关键词空格拆开，--kind 可选 all/guiding/reference）
python scripts/xunfa.py case-search --keyword "争点 关键词" --kind all
python scripts/xunfa.py case-detail --id <案例id>
```

### 输出命名与回复
- 优先落用户指定案件目录（多案分立子目录），否则落工作区根目录。
- 文件名格式：`YYYY.MM.DD_HHMMSS-当事人名-文件名称.docx`（不加版本/风格括号后缀）。
- 聊天回复聚焦核心结论、改动点与成品路径，不刷屏全文。
