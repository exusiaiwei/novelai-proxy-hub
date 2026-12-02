# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **受邀成员（15–100 人小圈子）**：主要在桌面端浏览器（兼顾移动端）使用，熟悉二次元/插画 AI 生图与 Danbooru 标签语法。90% 以上为高频文生图迭代（调提示词、权重、角色定位、种子、采样参数），偶尔使用 Img2Img、Vibe Transfer、角色参考，或通过第三方 NovelAI 客户端直连中转 API。
- **VIP 成员（少量发放）**：在普通成员基础上拥有 NAI Diffusion V5（Full / Full Medium / Curated）的独立每日与每周生成额度。
- **管理员（1–2 人）**：负责发放普通/VIP 邀请码、开关 VIP 权限、调整用户免费/V5/Anlas 配额、查看上游 Opus 账户余额，以及审阅 Web 与 API 代理日志。

## Product Purpose

将单个 NovelAI Opus 订阅安全、有序地共享给受邀小群体：提供顺手的中文画室工作台与透明兼容的 `/ai/*` API 中转网关，在保护上游 Opus 并发限制与 V5 周充能池的前提下，让成员高效完成生图迭代。

## Positioning

面向熟悉 NovelAI 工作流的中文小圈子自托管画室与中转网关——与通用开源生图前端不同，所有参数、角色定位网格/自由坐标、UC 预设、Tag 补全、V5 约束与 Anlas 估算都严格贴合 NovelAI 原生模型与 Opus 计费规则，且 Web 与第三方 API 客户端共享同一条 FIFO 串行队列。

## Operating Context

- **语言**：全站简体中文界面（专业生图术语如 Seed、CFG、Sampler、Vibe、Anlas 等按中文二次元生图圈习惯自然呈现，不生硬机翻）。
- **高频路径**：进入即画室（`/`），主任务是“写提示词 / 拖入 PNG 复现参数 → 调多角色与核心采样参数 → `Ctrl+Enter` 生图 → 在画布对比、放大、下载、复用 Seed 或一键送入二次加工”。
- **低频/次级工具**：Img2Img、Vibe Transfer、角色参考、PNG 导入收纳在紧凑可折叠区域中按需展开，不挤压高频文生图空间。
- **其他视图**：个人仪表盘（`/dashboard`，额度总览、第三方客户端 Base URL 与 `nsk-` Token 管理、历史记录）、管理后台（`/admin`，上游 Opus 余额、用户 VIP/配额、邀请码、日志筛选）、邀请制登录/注册与服务/隐私条款页。

## Capabilities and Constraints

- 单容器 FastAPI + Vue 3（Naive UI + `@lucide/vue`）+ SQLite（WAL），严格单 Worker 串行调用上游 NovelAI API。
- 支持模型：V5 Full / V5 Full Medium（固定 14 步、无负面词）/ V5 Curated（VIP 专属）、V4.5 Full/Curated、V4 Full/Curated、V3、Furry V3。
- 额度体系：普通每日免费次数、VIP 独立 V5 日/周次数（可选全站周上限）、月度 Anlas 额度；生图前实时估算费用，失败/超时/取消自动退还。
- 隐私与合规：服务器不持久化保存生成图片或参考图，生成日志记录提示词与参数用于防滥用审计（可配置脱敏）。

## Brand Commitments

- **站点名称**：「NAI 画室」（英文简写可用 `NAI Studio`），低调克制，不放营销标语或浮夸装饰。
- **明确反感**：“AI 生成模板味”（紫金发光渐变、四角星徽章、多层圆角卡片套娃、系统 Emoji 充当图标、过度装饰的点阵空态）。

## Product Principles

1. **画作优先，工具退后**：核心视口服务于“写词—看图—对比—迭代”闭环，界面控件克制精准，不抢画面焦点。
2. **高频常驻，低频收纳**：提示词、角色与关键参数零跳转直达；图生图与参考图按需展开，保持画室呼吸感。
3. **规则透明无惊吓**：VIP 锁定、V5 固定参数、Opus 免费边界（≤1MP、≤28 步）与 Anlas 预估在点击生成前清晰可读。
4. **一致的中文产品语言**：术语统一、操作动词明确、错误提示直指原因与恢复方式。
