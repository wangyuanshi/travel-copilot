# 旅游 AI 自动行程与报价系统 · 技术方案

> 范围：AI Gateway、算法服务、Dify/模型适配、与 Java 业务系统的契约。  
> Java 负责案件状态机、RBAC、人工 UI、PDF/Excel/ZIP 导出与主数据。  
> 本文在原架构图基础上做了可落地的收口与优化，Demo 已按此实现。

---

## 1. 要解决的问题

客户给出人数、天数、目的地、偏好与约束。计调需要：

1. 判断自有线路能否贴近；能则改，不能则定制，输出可导入系统的行程 JSON。
2. 计调改完后导出给客户确认。
3. 按行程逐条核算：按人数排房、包车、导游；**有协议价必须用协议价**；没有的可以检索但必须标明来源；实在没有就空着。
4. 人工补成本、输入利润率，生成报价单、采购单、风险项。
5. 用可配置的「审核角色」对照需求、行程、报价做审核。
6. 根据审核意见回改行程 / 成本 / 报价。
7. 每个阶段都能导出：需求单、客户资料、多版本行程、成本、采购、报价、审核记录。

约束：**人必须能在关键点停下**。AI 不能一次生成到签约。

---

## 2. 对原设计的优化（建议直接采用）

原图已经抓住两件最重要的事：**Java 不直连 Dify**，以及 **确定性计算与生成式任务拆开**。建议再补这几条，避免后期返工。

### 2.1 接口边界 = 人工闸门（保留，并写进合同）

六个 AI 接口对应六个「可以给人看」的停顿点，而不是把 Dify 里每个 LLM 节点都暴露给 Java。这样：

- Java 状态机简单（约 10 个状态，而不是 30 个）。
- 编排引擎内部怎么拆节点都可以换。
- 人工修改永远发生在闸门上，版本号长在 Java 的文档表里。

### 2.2 增加「回跳协议」，不要只支持正向流水

原流程第 6 步「按审核意见改行程/成本/报价」在图上是虚的。合同里要规定：

```json
{
  "verdict": "reject | conditional | pass",
  "revision_targets": ["itinerary", "cost", "quote"]
}
```

Java 按 `revision_targets` 回跳到对应闸门，而不是退回 AI-1 重头跑。Demo 已实现 `POST /v1/ai` 之外的 `revise_suggest`。

### 2.3 价格行必须有来源枚举，禁止模型写数字

| source | 含义 | 能否进合同成本 |
| --- | --- | --- |
| `owned` | 自有协议价 | 可以 |
| `ai_search` | 检索/询价参考 | **否**，必须人工改成 `manual` 或换 `owned` |
| `manual` | 计调补录 | 可以 |
| `missing` | 空价 | 否，报价须剔除或标注不含 |

LLM **不得**生成 `unit_cost` / `amount`。数字只来自算法服务或人工 PATCH。这是防止幻觉报价的硬规则。

### 2.4 AI-2 合并「匹配 + 生成」，但匹配结论必须结构化

输出里固定带 `routeMatch`：

- `matched=true, mode=owned_adjust`：基于自有线路改。
- `matched=false, mode=custom`：定制骨架。

不要做成两个 Java 接口。计调只关心「这版从哪来、改了什么」。

### 2.5 每个响应都是信封，不只是业务 JSON

```json
{
  "schema_version": "1.0.0",
  "trace_id": "...",
  "generated_at": "...",
  "confidence": 0.86,
  "warnings": [],
  "evidence": [{ "kind": "owned_route", "ref": "yn-dali-lijiang-8d", "score": 0.81 }],
  "usage": { "llm_calls": 1, "estimated_cost_cny": 0.02, "algorithm_ms": 8 },
  "...业务字段"
}
```

`X-Trace-Id` 贯穿 Java → Gateway → Dify。Java 把 `trace_id` 写进审计表，客服追责时能对上一次模型调用。

### 2.6 质量门放在 AI-1，不要等到生成行程才发现矛盾

缺日期、缺目的地 → `warn`（可继续，但计调要补）。  
西藏 3 天 + 老人 + 五星海景 + 人均 2000 → `block`（建议拦住 AI-2）。  
Java 可以允许销售强制继续，但必须点「已知风险仍生成」。

### 2.7 文档版本在 Java，网关无状态

生产环境网关**不要**当案件库。Demo 里的 `/v1/demo/cases` 只是没有 Java 时的模拟器。正式联调请改用：

- Java 存案件、文档版本、人工 diff。
- Gateway 只收当前快照，吐下一份 JSON。
- 幂等用 `Idempotency-Key`，异步用 `POST /v1/tasks` + 回调。

### 2.8 审核是「规则引擎 + 画像 few-shot」，不是纯聊天

硬规则（毛利底线、自有价占比、禁购物、高海拔敏感人群）用代码判定，保证可测。  
口吻、侧重点、过往类似单怎么批，用审核画像 + 历史评语检索。  
两者结果合并成 `findings[]`，避免「今天严明天松」无法复现。

---

## 3. 总体架构

```
┌──────────────────────────────────────────────┐
│ Java 业务系统（同事）                         │
│ 案件状态机 · 版本 · RBAC · 人工 UI · 导出     │
│ 线路库 / 价格库 / 客户订单 / 审核记录         │
└──────────────┬───────────────────────────────┘
               │ HTTP/JSON  业务语义 API（异步任务）
               │ X-Trace-Id  X-Api-Key  Idempotency-Key
┌──────────────▼───────────────────────────────┐
│ AI Gateway  Python FastAPI   ★ 本仓库        │
│ 6 个业务接口 · Schema · 幂等 · 回调重试降级   │
│ 用量/成本 · 缓存限流 · 灰度                   │
└──┬──────────────┬──────────────┬─────────────┘
   │              │              │
   │ Dify/LLM     │ 算法服务     │ 外部
   │ 抽取/检索    │ 约束/聚合    │ 模型主备
   │ 话术/审核    │ 定价/毛利    │ 价格检索
   │ 画像 few-shot│ 可单测代码   │ Java Webhook
```

**原则 A**：Java 永远只看见 Gateway。Dify 挂了可以降级到规则 + 模板，Java 无感。  
**原则 B**：能写成 `if` 和加减乘除的，不准进 Prompt。

---

## 4. 与 Java 的接口合同

基址：`/v1`  
鉴权：`X-Api-Key`  
追踪：`X-Trace-Id`（没有则网关自造并回传）  
幂等：`Idempotency-Key`（同一 key 返回同一 `task_id`）

### 4.1 同步业务接口（Demo 已实现，小 payload 可同步）

| 方法 | 路径 | 人工闸门之后 | 主要输出 |
| --- | --- | --- | --- |
| POST | `/ai/requirement-analysis` | 销售补客户资料 | `customer` + `requirements` + `quality_gate` |
| POST | `/ai/itinerary-generate` | 计调改行程 | `itinerary`（含 `routeMatch`） |
| POST | `/ai/itinerary-audit` | 客户确认行程 | 匹配度、问题清单 |
| POST | `/ai/cost-calculate` | 计调补空价、核外采 | `cost_sheet`（行带来源） |
| POST | `/ai/quote-generate` | 调利润率/服务等级 | `quote` + `procurement` + `risks` |
| POST | `/ai/quote-audit` | 客户确认报价 / 或回跳 | `verdict` + `revision_targets` |

建议生产全部改为异步：

```
POST /v1/tasks
{ "type": "itinerary_generate", "payload": {...}, "callback_url": "https://java/.../webhook", "case_id": "C..." }

GET  /v1/tasks/{task_id}
```

任务状态：`queued | running | succeeded | failed | degraded`。  
回调 HMAC 签名（生产必做，Demo 未强制）。超时重试 3 次，指数退避；Dify 失败则 `degraded=true` 并返回规则引擎骨架。

### 4.2 Java 状态机（建议）

```
INTAKE
  --AI-1--> REQUIREMENT_REVIEW --人工--> 
  --AI-2--> ITINERARY_REVIEW --计调--> 
  --AI-3--> ITINERARY_AUDIT --客户确认--> ITINERARY_CONFIRMED
  --AI-4--> COST_REVIEW --计调核价--> 
  --AI-5--> QUOTE_REVIEW --调毛利--> 
  --AI-6--> QUOTE_AUDIT
              |--pass--> DONE（客户确认后采购）
              |--conditional/reject + targets--> 回跳对应 REVIEW
```

客户确认行程/报价是 **Java 闸门**，不是 AI 接口。

### 4.3 主数据同步

网关需要只读副本（Redis 或定期拉取）：

- 自有线路（天粒度 JSON，与行程 schema 同构，降低匹配后的转换成本）
- 协议价：酒店/车/导/票，带有效期
- 审核画像与历史评语

Java 是主。网关禁止反向写主数据。价格以 Java 写入时刻的快照为准，避免算价中途被改。

---

## 5. 标准数据结构（导入系统用）

以下为 v1.0.0，字段变更走 `schema_version`。完整 Pydantic 定义见 `gateway/app/schemas.py`。

### 5.1 需求 / 客户资料

```json
{
  "customer": { "name": "", "city": "上海", "traveler_type": "family" },
  "requirements": {
    "party": { "adults": 2, "children": 2, "child_ages": [6, 9], "seniors": 0 },
    "duration_days": 8,
    "destinations": ["云南", "大理", "丽江"],
    "pace": "relaxed",
    "hotel_level": "four_star",
    "must_avoid": ["强制购物"],
    "budget": { "amount": 8000, "per_person": true }
  },
  "quality_gate": { "status": "pass|warn|block", "issues": [] }
}
```

### 5.2 行程

```json
{
  "title": "云南大理·丽江·香格里拉双飞8日",
  "duration_days": 8,
  "nights": 7,
  "days": [{ "day": 1, "title": "...", "city": "大理", "activities": [], "stay": {}, "driving_hours": 0.5 }],
  "route_match": {
    "matched": true,
    "mode": "owned_adjust",
    "source_route_id": "yn-dali-lijiang-8d",
    "similarity": 0.81,
    "adjustments": ["高山索道改为可选", "剔除购物站"]
  },
  "constraint_findings": []
}
```

### 5.3 成本行

```json
{
  "id": "hotel-1-大理",
  "category": "hotel",
  "name": "大理风花雪月海景酒店",
  "qty": 4, "unit": "间夜",
  "unit_cost": 680, "amount": 2720,
  "source": "owned",
  "source_ref": "htl-dali-fenghua",
  "confidence": 0.95
}
```

### 5.4 报价 / 采购 / 风险

报价行 = 成本金额 × (1 + 类目毛利率)。**乘法在算法服务完成。**  
采购单由成本行派生：`owned → ready`，`ai_search → need_confirm`，`missing → missing`。  
风险单由规则生成（空价、外采未核、老人儿童、预算过紧、超长车程）。

### 5.5 审核

```json
{
  "verdict": "conditional",
  "persona_id": "auditor-chen-zhengheng",
  "findings": [{
    "code": "AI_PRICE",
    "severity": "warn",
    "title": "AI 检索价未人工复核",
    "revision_target": "cost",
    "persona_quote": "自有价一定用自有价，网上抄来的数字不能进合同。"
  }],
  "revision_targets": ["cost"]
}
```

---

## 6. 六个 AI 步骤的内部拆分

| 步骤 | 代码（确定） | LLM / Dify（非确定） | 降级 |
| --- | --- | --- | --- |
| AI-1 | 质量门规则 | 从自然语言抽结构 | 纯规则抽取（Demo 即此） |
| AI-2 | 线路打分、约束引擎、天数伸缩 | 日行程文案润色、定制景点叙述 | 只用自有线路骨架或空日 |
| AI-3 | 必去/必避/天数/车程对照 | 合理性短评 | 只出规则问题清单 |
| AI-4 | 房/车/导聚合、价格查找 | 外网检索的**查询词**与结果解析 | 找不到即 `missing`，绝不编造 |
| AI-5 | 毛利计算、采购/风险派生 | 封面说明、亮点、条款 | 固定模板话术 |
| AI-6 | 毛利/来源/购物/海拔硬规则 | 画像口吻、类似案例引用 | 只输出规则 verdict |

Dify 侧建议 **每个 AI 步骤一个 Workflow**（6 个），不要做成一个超长 conversation。Gateway 按 `type` 路由。Prompt 与 few-shot 放 Dify，便于运营改词不发版；**JSON Schema 仍由 Gateway 校验**，Dify 输出不合格则重试一次，再失败走降级。

---

## 7. 算法服务细则

### 7.1 线路匹配

`destination overlap ×0.55 + 天数接近 ×0.25 + 节奏 ×0.1 + 人群标签 ×0.1`  
阈值默认 0.58（可按目的地灰度）。上线后用「计调是否改用了该线路」做反馈，再换成向量检索（线路摘要 embedding）。第一期不必上向量。

### 7.2 资源聚合

- **房间**：成人 `ceil(adults/2)`；≥12 岁儿童占床；6–11 加床；婴儿不占床。
- **车辆**：人数 + 导游位；7 / 9-14 / 17 座阶梯。
- **导游**：≤10 人 1 名全程，更多加助手；区域按目的地映射。
- **门票**：行程 `attraction_id` 对价格本。
- **餐**：默认 `天数-1` 个团队午餐。

全部有单测，见 `gateway/tests/test_algorithm.py`。

### 7.3 报价

类目默认毛利：酒店 15%、用车 20%、导游 20%、门票 25%、餐 18%。  
Java 传入 `margin_overrides` 覆盖。毛利率 = `(sell - cost) / sell`。低于公司底线（默认 18%）时 AI-6 直接 `error`。

---

## 8. 审核角色如何接入你们的材料

你们可以提供：人物性格、聊天记录、过往审核评价。落地方式：

1. **结构化画像**（现在 Demo 里的 `AUDITOR`）：性格条目、口头禅、硬规则阈值。
2. **Few-shot 评语库**：每条 `{案情摘要, verdict, comment}`。AI-6 先用规则打分，再检索最相近的 3 条评语注入 Prompt，让口吻像「陈正衡」而不是通用客服。
3. **聊天记录**不要整段进 Prompt。抽「他会骂什么、会放过什么」做成 20 条以内的原则。长对话做离线蒸馏。
4. Java 每次人工改审核结论时，回写一条新 few-shot，形成闭环。

生产可用 Dify 知识库挂评语；Gateway 仍负责把规则 findings 与 LLM 评语拼成同一 schema。

---

## 9. 阶段文件导出

| 文件 | 产生点 | 谁盖章 |
| --- | --- | --- |
| 客户需求单 | AI-1 + 人工补全 | 销售 |
| 客户资料单 | 同上 | 销售 |
| 行程单 vN | AI-2 / 计调 PATCH / 改单建议 | 计调 |
| 行程审核记录 | AI-3 | 计调 |
| 成本单 vN | AI-4 / 补价 | 计调 |
| 报价单 vN | AI-5 / 调毛利 | 销售 |
| 采购单 | AI-5 派生 | 采购 |
| 风险项 | AI-5 派生 | 计调+销售 |
| 报价审核记录 | AI-6 | 审核 |

网关提供 JSON（以及 Demo 工作台一键下载）。**PDF / Excel / ZIP 由 Java 做**，因为涉及公司页眉、印章、权限。不要在 Python 里复制一套套打逻辑。

版本策略：每次 AI 成功或人工 PATCH 都追加一版，保留 `created_by: ai | human | customer`。导出时可选版本号。

---

## 10. 安全、限流、灰度

- 生产打开 `GATEWAY_REQUIRE_API_KEY`。回调验签。
- 按 `case_id` 限流，避免同一案件被销售连点打爆模型预算。
- 用量写入 `usage`，Java 可按月汇总模型成本。
- 灰度：按目的地或客户类型切 Dify 工作流版本（`X-Gray-Flag`）。
- 日志禁止落手机号明文；需求文本可哈希后存检索侧。

---

## 11. 推荐落地顺序

1. **本期（本 Demo）**：契约 + 算法 + mock 抽取 + 工作台把六闸门跑通。Java 按 OpenAPI 对字段。
2. **联调**：Java 状态机接六个 POST；主数据同步线路/价格；关掉 `/demo/cases`。
3. **Dify**：先接 AI-1 与 AI-2 文案，AI-4 检索仍走「查询 API + 解析」，不让模型直接报价格。
4. **审核画像 RAG**：把真实评语灌进知识库，对照人工审核做抽样一致率。
5. **向量线路检索**：等有足够「采用/不用」标注再上。

不要在第 1 期同时上向量数据库、多模型路由和自动下单。

---

## 12. Demo 如何验证三种路径

| 样例 | 期望 |
| --- | --- |
| 上海家庭云南 8 日 | `routeMatch.matched=true`，自有价占成本大部分，亲子导致雪山可选 |
| 杭州情侣青海 6 日 | `mode=custom`，酒店/车/导大量 `ai_search` 或空价，审核应为有条件/退回 |
| 老人 3 天西藏五星 | 质量门 `block` 或大量矛盾，不应若无其事生成「完美行程」 |

审核官「陈正衡」对低毛利、空价、未核检索价会退回或有条件通过——这是有意的，用来演示第 6 步回跳。

---

## 13. 与同事的分工清单

**AI / 本仓库**

- Gateway 契约与版本
- 算法服务与单测
- Dify 工作流与 Prompt（生产）
- 审核画像维护接口
- 用量与 trace

**Java**

- 案件状态机与闸门 UI
- 主数据（线路、价格、客户）
- RBAC
- 导出 PDF/Excel/ZIP
- 接收 webhook、展示多版本 diff
- 客户确认（签名或系统留痕）

联调入口：`gateway/app/schemas.py` + `http://gateway:18766/docs`。
