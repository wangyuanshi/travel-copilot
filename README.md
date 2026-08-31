# 旅智 · 旅游行程与报价 AI 网关 Demo

人机协同的行程生成、成本核算、报价与审核系统。本仓库交付的是架构图中的 **AI Gateway（Python FastAPI）**、确定性算法服务，以及一个模拟 Java 业务系统的演示工作台。

Java 侧（案件状态机、RBAC、PDF/Excel 导出）由业务同事负责；演示台只用来把六个人工闸门跑通。

## 在自己电脑上用 VS Code 调试

云端的 `/workspace` 不在你硬盘上。请先把仓库 clone 到本机，再按 **[docs/LOCAL_VSCODE.md](docs/LOCAL_VSCODE.md)** 安装依赖并用 F5 全栈调试。

## 快速开始

需要 Python 3.11+ 与 Node 20+。

```bash
# 网关
pip install fastapi "uvicorn[standard]" pydantic pydantic-settings httpx python-multipart pytest
python -m uvicorn app.main:app --app-dir gateway --host 0.0.0.0 --port 18766

# 工作台（另开终端）
cd web
npm install
npx next dev --hostname 0.0.0.0 --port 43123
```

或：`bash scripts/dev.sh`

- 工作台：http://127.0.0.1:43123
- OpenAPI：http://127.0.0.1:18766/docs

打开工作台后，用三条预置样例之一建案，按 AI-1 → 人工闸门 → … → AI-6 走完。推荐先跑「上海家庭 · 云南8日」看自有线路命中，再跑「青海定制」和「需求矛盾」看分支。

```bash
cd gateway && python -m pytest -q
```

## 仓库结构

```
gateway/     FastAPI 契约层 + 算法 + mock LLM
web/         Next.js 计调工作台（演示用，生产由 Java 替换）
docs/        技术方案与原始架构图
```

## 设计要点

1. **Java 只调用 Gateway**，不直连 Dify / 模型。
2. **接口边界 = 人工闸门**，六个异步业务接口，而不是把模型内部节点 1:1 暴露。
3. **价格、约束、房车导聚合用代码**；LLM 只做抽取、说明、审核评语。自有协议价优先，检索价必须标注，拿不到就空着。
4. 审核角色由画像 + 过往评语 few-shot 驱动，退回时给出 `revision_targets`，状态机按目标回跳。

完整方案见 [docs/TECHNICAL_DESIGN.md](docs/TECHNICAL_DESIGN.md)。

## 环境变量（可选）

| 变量 | 含义 | 默认 |
| --- | --- | --- |
| `GATEWAY_LLM_PROVIDER` | `mock` / `openai_compat` / `dify` | `mock` |
| `GATEWAY_REQUIRE_API_KEY` | 是否校验 `X-Api-Key` | `false` |
| `GATEWAY_API_KEY` | 联调密钥 | `demo-key` |
| `GATEWAY_OWNED_ROUTE_MATCH_THRESHOLD` | 自有线路命中阈值 | `0.58` |
| `GATEWAY_MIN_GROSS_MARGIN` | 审核毛利底线 | `0.18` |
| `GATEWAY_URL` | 前端反代目标 | `http://127.0.0.1:18766` |
