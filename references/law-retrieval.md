# 法律检索与核验规范

查询企业主体、核验法条原文效力及检索类案时使用。通用引用红线（不带修订年份、不标检索工具来源、冒号加双引号照录）见 `SKILL.md`。

## 一、元典开放平台 MCP（`yuandian-open-platform`）

实际工具名前缀以当前会话注册的 MCP 工具列表为准：

- **查企业**：
  - 检索候选与信用代码：`yuandian_search_companies` / `yuandian_search_company_profiles_by_name`
  - 工商详情：`yuandian_get_company_basic_profile` / `yuandian_get_company_profile`
  - 涉诉/执行：`yuandian_list_company_litigation_document_summaries`、`yuandian_list_company_judicial_enforcement_records`、`yuandian_list_company_judgment_defaulter_records`
- **查法条**：
  - 精准/语义检索：`yuandian_search_legal_articles` / `yuandian_semantic_search_legal_articles`
  - 原文详情（核验首选）：`yuandian_get_legal_article_detail`（传 `regulation_name` 与 `article_number`）/ `yuandian_get_law_or_regulation_detail`
  - `hall_detect` 需 VIP 权限，日常不调。
- **官方兜底（仅限法条原文）**：元典未收录特殊地方规范时，用网页检索核对国家法律法规数据库（`flk.npc.gov.cn`）或最高法官网（`court.gov.cn`）。

## 二、人民法院案例库检索

```shell
python scripts/xunfa.py case-search --keyword "保险 免责条款" --kind guiding
python scripts/xunfa.py case-detail --id <结果中的 id>
```

- **参数**：`--kind` 可选 `all`（默认）、`guiding`、`reference`；支持 `--page` 与 `--limit`（默认 10，最大 20）。PowerShell 中文乱码时前置 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8;`。
- **关键词技巧**：多词用空格拆开，避免连续偏正长短语；零命中时换词序或缩减为核心词重试，仍无结果再报告“未查到相关参考案例”。
- **分层核对**：列目录时直接用 `case-search` 返回字段（若摘要被截断为 `…` 原样保留，勿自行补全）；准备正式写入文书或深度分析时，必须先调 `case-detail` 读取完整 `sections`。
- **库外补充**：补充公报/典型/普通裁判文书时区分官方效力层级并写明真实案号（最高检典型案例通稿无案号应追查对应法院生效案号），每案含简明案情、裁判要旨与本案适用。
