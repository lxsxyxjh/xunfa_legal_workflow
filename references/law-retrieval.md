# 法律检索与核验规范

在起草或审查法律文书涉及企业主体查询、法条引用、法律效力核验及类案检索时，必须严格遵守本规范。

## 一、元典开放平台 MCP（`yuandian-open-platform`）核心检索矩阵

企业主体查询与法条核验使用元典 MCP 工具。工具名前缀以各 agent 实际注册的 MCP 工具列表为准，同一服务器 `yuandian-open-platform` 在不同 agent 中的工具前缀可能不同：

1. **查企业（主体信息与涉诉背景）**：
   - 检索企业候选/获取 ID 与统一社会信用代码：`mcp_yuandian_open_platform_yuandian_search_companies` / `mcp_yuandian_open_platform_yuandian_search_company_profiles_by_name`
   - 企业工商详情（法定代表人、住所地、股东等）：`mcp_yuandian_open_platform_yuandian_get_company_basic_profile` / `mcp_yuandian_open_platform_yuandian_get_company_profile`
   - 涉诉与执行排查：`yuandian_list_company_litigation_document_summaries`（涉诉文书）、`yuandian_list_company_judicial_enforcement_records`（被执行人）、`yuandian_list_company_judgment_defaulter_records`（失信被执行人）。
2. **查法条（原文核对与效力验证）**：
   - 法条关键词/条号精准检索：`mcp_yuandian_open_platform_yuandian_search_legal_articles`
   - 法律法规自然语言语义检索：`mcp_yuandian_open_platform_yuandian_semantic_search_legal_articles`
   - 法条/法规正文详情查询：`mcp_yuandian_open_platform_yuandian_get_legal_article_detail` / `mcp_yuandian_open_platform_yuandian_get_law_or_regulation_detail`
   - 法律引用时效与原文核验：优先调用 `mcp_yuandian_open_platform_yuandian_get_legal_article_detail` 核对现行有效条文（注：`hall_detect` 接口需 VIP 权限，日常无需调用）。
3. **法规核验定向辅助（仅限法条原文，不适用于案例）**：
   - 当元典库未收录最新地方规范或需核验现行最新条文时，可辅以定向检索国家法律法规数据库（flk.npc.gov.cn）或最高人民法院官网（court.gov.cn）核对法条原文。

## 二、人民法院案例库检索

```shell
python scripts/xunfa.py case-search --keyword "网络平台账号 交付" --kind guiding
```

- **类型与分页**：`--kind` 可选 `all`、`guiding`、`reference`，默认 `all`。用 `--page` 翻页、`--limit` 指定每页条数（默认 10，最多 20）。在 Windows PowerShell 下如遇中文输出编码异常，可前置 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8;`。
- **关键词检索技巧**：多个检索词优先用空格拆开（如 `"保险 免责条款"`、`"劳动合同 解除"`），避免直接传入连续偏正长短语（如 `"劳动合同解除"` 可能命中为空）。若首次零命中，应切换同义词序（如 `"解除劳动合同"`）或缩减为核心词重试后再下结论。
- **列表浏览与详情核对分层**：
  - 宽泛检索、筛选或向用户列举目录时，直接展示 `case-search` 返回的 `title`、`caseKindLabel`、`libraryNumber`、`judgmentNumber`、`summaryTitle`、`summary` 与 `sourceUrl`；若长摘要末尾被接口截断为 `…`，应如实保留，严禁自行补全。
  - 选定重点案例、需核对完整案情与裁判理由，或准备写入正式法律文书/意见引用时，再对选定案例调用 `python scripts/xunfa.py case-detail --id <结果中的 id>` 读取完整 `sections`。
- **零命中与库外来源**：重试后仍零命中，说明“寻法案例库未查到”。接口请求失败时说明暂时无法检索。用户要求补充公报案例、典型案例或普通裁判文书等库外来源时，按指定范围用其他 MCP 另查并分别标明来源。

## 三、法条引用与核验规范

1. **精准匹配与法名条号规范**：
   - 单争点单法条原则：起草文书时，每个争议焦点仅选用一条最核心、最直接对应的法律条文，不堆砌无争议的合同定义或基础原则通则法条。
   - 引用法律、行政法规、司法解释时，使用完整的官方名称并加书名号（如《中华人民共和国民法典》），条文序号统一规范为中文数字格式（如“第五百七十七条”）。

2. **元典权威原文逐字核验**：
   - 凡在文书中引用法条原文，必须调用元典 MCP 法条详情接口（`mcp__yuandian_open_platform__yuandian_get_legal_article_detail`，传入 `regulation_name` 与 `article_number`）获取现行有效官方条文正文，逐字比对文字、虚词与标点符号，确保无一字偏差。
   - 当元典库未收录特殊地方规范时，调用系统内置 `web_search` 定向检索国家法律法规数据库（flk.npc.gov.cn）或最高人民法院官网（court.gov.cn）核对原文，不凭模型记忆默写。

3. **原文引述一致性**：
   - 审查文书时，仅将法律法规、司法解释作为法条核查；但在起草或审查文书中引用合同条款、协议约定或裁判文书认定时，同样应当使用冒号加双引号（：“……”）一字不差照录原件内容，不得缩写或篡改。
