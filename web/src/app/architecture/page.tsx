export default function ArchitecturePage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <p className="text-xs tracking-[0.2em] text-primary uppercase">Stable contract boundary</p>
      <h1 className="mt-2 text-3xl" style={{ fontFamily: "var(--font-serif-sc), serif" }}>
        架构约定
      </h1>
      <p className="mt-4 text-sm leading-7 text-muted-foreground">
        完整方案见仓库 <code className="text-foreground">docs/TECHNICAL_DESIGN.md</code>
        。这里是给联调同事的短版。
      </p>

      <ol className="mt-8 space-y-6 text-sm leading-7">
        <li>
          <strong>Java 只打 AI Gateway。</strong>
          不直连 Dify、不直连模型、不算价。更换编排引擎时 Java 合同不变。
        </li>
        <li>
          <strong>接口边界 = 人工闸门。</strong>
          六个异步业务接口对应六个可以停下来给人看的位置，而不是把模型内部 20
          个节点都暴露出去。
        </li>
        <li>
          <strong>确定性逻辑走 Python 代码。</strong>
          约束引擎、房/车/导聚合、加减乘除、毛利，全部可单测。LLM
          只负责抽取、匹配说明、话术、审核评语。
        </li>
        <li>
          <strong>自有价绝对优先。</strong>
          成本行必须带 source：owned / ai_search / manual / missing。空价允许存在，禁止模型编造数字。
        </li>
        <li>
          <strong>审核可回溯。</strong>
          退回时带 revision_targets（itinerary / cost / quote），Java
          状态机按目标回跳，而不是从头再跑一遍。
        </li>
        <li>
          <strong>每个 AI 输出都是可入库的 JSON。</strong>
          schema_version、trace_id、evidence、confidence
          齐全，阶段文件由 Java 做 PDF/Excel，网关提供结构化导出。
        </li>
      </ol>

      <div className="mt-10 grid gap-3 sm:grid-cols-2">
        {[
          ["AI-1 需求解析", "结构抽取 + 质量门（缺项/矛盾）"],
          ["AI-2 行程生成", "线路匹配 ∪ 生成，输出 routeMatch"],
          ["AI-3 行程审核", "对照需求的匹配度与问题清单"],
          ["AI-4 成本核算", "资源聚合，价格带来源"],
          ["AI-5 报价生成", "代码算价 + 模型写文案 + 采购/风险"],
          ["AI-6 报价审核", "审核画像 few-shot，通过/有条件/退回"],
        ].map(([t, d]) => (
          <div key={t} className="rounded-xl border border-border bg-white p-4">
            <div className="text-sm font-medium">{t}</div>
            <div className="mt-1 text-xs text-muted-foreground">{d}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
