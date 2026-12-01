# 闲鱼智能监控机器人

基于 Playwright + AI 的闲鱼商品监控机器人。领域围绕「任务」组织：一个任务定义抓什么、怎么判断、何时跑，抓到的商品经判断后落为结果。

## 任务与执行

**任务 (Task)**:
一个监控规则——指定搜索关键词、过滤条件、判断方式（AI / 关键词）、提示词与调度 cron，作为每次抓取的触发单元。唯一权威数据源是 SQLite；`config.json` 是 legacy 的 CLI 手动入口（`--config`），主流程不依赖。
_Avoid_: 监控项、规则（与「关键词规则」区分）

**搜索关键词 (keyword)**:
任务在闲鱼上搜索的查询词，也是结果集的分组键。
_Avoid_: 关键词规则（与「关键词规则」区分）

**任务状态 (task state)**:
派生值，按优先级取：运行中 (running) → 已定时 (scheduled，启用且有 cron) → 已停止 (stopped)。由 `enabled` + `is_running` 派生，无独立持久化状态字段。
_Avoid_: 用 `TaskStatus` 枚举作为持久化状态（该枚举未被使用）

**任务生成 (task generation)**:
从需求描述生成分析标准并创建任务的作业，与「抓取」是两条独立生命周期。
_Avoid_: 抓取（与「任务生成」区分）

**任务熔断 (failure-pause)**:
任务连续失败后暂停启动、等待登录态更新或暂停期结束的机制。
_Avoid_: skip（与「免分析直推」区分）

**基础提示词 (base prompt)**:
共享的分析骨架模板，含 `{{CRITERIA_SECTION}}` 占位。
_Avoid_: 分析标准

**分析标准 (criteria)**:
每任务专属的判断标准文本，填入基础提示词的占位处。
_Avoid_: 基础提示词、prompt（泛指）

**需求描述 (description)**:
用户自然语言描述，仅用于 AI 生成分析标准，运行时不用。
_Avoid_: 分析标准

## 商品与结果

**商品 (item)**:
一次抓取得到的原始商品信息（标题、价格、链接、图片、卖家昵称等）。
_Avoid_: 结果、记录

**结果 (result)**:
商品 + 卖家信息 + 判断结果组成的完整记录；每个商品都会落一条结果。
_Avoid_: 商品（与「商品」区分）

**结果集 (result set)**:
同一搜索关键词下所有结果的集合，按 keyword 分组，不按任务分组。
_Avoid_: 任务结果

**推荐 (recommendation)**:
结果上 `is_recommended = true` 的判定；触发通知，是结果的属性而非独立实体。
_Avoid_: 命中、合格

**判断结果 (judgment)**:
对一条商品做出的推荐与否的结论，来源为 AI 或关键词（`analysis_source ∈ {ai, keyword}`）。历史上写入 `ai_analysis` 字段。
_Avoid_: ai_analysis（作为概念名）

**价格参考 (market reference)**:
由历史价格聚合得到的市场参考价及洞察，随结果附带。
_Avoid_: 当前价（与「商品」的当前售价区分）

## 账号

**账号 (account)**:
一个闲鱼登录态文件（含 cookie）。
_Avoid_: 用户、会员

**账号池 (account pool)**:
`state/` 下多个登录态文件的集合，供轮换使用。

**账号策略 (account strategy)**:
决定本次抓取用哪个账号的规则：fixed（指定）、rotate（轮换池）、auto（有根登录态用根，否则用池）。

## 关键词与过滤

**关键词规则 (keyword rules)**:
关键词判断模式下判定推荐的白名单，命中任一即推荐。
_Avoid_: 黑名单

**结果黑名单 (result blacklist)**:
隐藏结果的关键词/正则黑名单，命中即隐藏。
_Avoid_: 关键词规则（与「关键词规则」区分）

**搜索过滤器 (search filter)**:
闲鱼搜索页的过滤维度：仅看个人、包邮、新发布、地区。
_Avoid_: 关键词（与「搜索关键词」区分）

**免分析直推 (skip-analysis)**:
跳过 AI 分析、抓到即直接通知的模式。
_Avoid_: skip

## 通知

**通知渠道 (notification channel)**:
推荐结果推送到外部的通道，如 ntfy、PushPlus、Gotify、Bark、Telegram、企业微信、Webhook。
_Avoid_: 推送（作为泛称）
