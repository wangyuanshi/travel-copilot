"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Download, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Separator } from "@/components/ui/separator";
import { api, downloadJson } from "@/lib/api";
import { DOC_TYPES, SOURCE_LABEL, SOURCE_TONE, STAGE_LABEL, STEPS } from "@/lib/labels";

type CaseData = Record<string, any>;

export function Workbench({ caseId }: { caseId: string }) {
  const [rec, setRec] = useState<CaseData | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [fillId, setFillId] = useState("");
  const [fillAmt, setFillAmt] = useState("");
  const [hotelMargin, setHotelMargin] = useState("22");
  const [active, setActive] = useState(0);

  async function load() {
    const data = await api.get(`/demo/cases/${caseId}`);
    setRec(data);
    setCustomerName(data.customer?.name || "");
    if (data.margin_overrides?.hotel != null) {
      setHotelMargin(String(Math.round(data.margin_overrides.hotel * 100)));
    } else {
      setHotelMargin("22");
    }
  }

  useEffect(() => {
    load().catch((e) => toast.error(e.message));
  }, [caseId]);

  const stage = rec?.stage || "intake";

  async function run(step: string) {
    setBusy(step);
    try {
      const out = await api.post(`/demo/cases/${caseId}/run/${step}`);
      setRec(out.case);
      toast.success("AI 步骤完成");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "失败");
    } finally {
      setBusy(null);
    }
  }

  async function gate(g: string) {
    setBusy(g);
    try {
      const out = await api.post(`/demo/cases/${caseId}/gate/${g}`);
      setRec(out);
      toast.success("闸门已记录");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "失败");
    } finally {
      setBusy(null);
    }
  }

  async function patch(body: Record<string, unknown>) {
    setBusy("patch");
    try {
      const out = await api.patch(`/demo/cases/${caseId}`, body);
      setRec(out);
      toast.success("已保存人工修改");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "保存失败");
    } finally {
      setBusy(null);
    }
  }

  async function exportDoc(type: string, title: string) {
    try {
      const doc = await api.get(`/demo/cases/${caseId}/export/${type}`);
      downloadJson(`${caseId}-${title}.json`, doc);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "导出失败");
    }
  }

  const missingLines = rec?.cost_sheet?.lines?.filter((l: any) => l.source === "missing") || [];

  const inspector = useMemo(() => {
    if (!rec) return null;
    return (
      <div className="space-y-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">链路与用量</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1 text-xs text-muted-foreground">
            <div>Trace {rec.last_trace_id || "—"}</div>
            <div>阶段 {STAGE_LABEL[stage]}</div>
            {rec.last_warnings?.length ? (
              <ul className="list-disc pl-4 text-amber-800">
                {rec.last_warnings.map((w: string) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            ) : (
              <div>无警告</div>
            )}
          </CardContent>
        </Card>
        {rec.quality_gate && (
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">质量门</CardTitle>
            </CardHeader>
            <CardContent>
              <Badge
                className={
                  rec.quality_gate.status === "block"
                    ? "bg-rose-100 text-rose-900"
                    : rec.quality_gate.status === "warn"
                      ? "bg-amber-100 text-amber-900"
                      : "bg-emerald-100 text-emerald-900"
                }
              >
                {rec.quality_gate.status}
              </Badge>
              <ul className="mt-2 space-y-1 text-xs leading-5">
                {rec.quality_gate.issues?.map((i: any) => (
                  <li key={i.code}>
                    <span className="font-medium">{i.message}</span>
                    {i.suggestion ? ` · ${i.suggestion}` : ""}
                  </li>
                ))}
                {!rec.quality_gate.issues?.length && (
                  <li className="text-muted-foreground">信息完整，可以生成行程。</li>
                )}
              </ul>
            </CardContent>
          </Card>
        )}
        {rec.quote_audit && (
          <Card className="border-primary/20">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">审核官 {rec.quote_audit.persona_name}</CardTitle>
            </CardHeader>
            <CardContent className="text-sm leading-6">
              <Badge className="mb-2">{rec.quote_audit.verdict}</Badge>
              <p>{rec.quote_audit.summary}</p>
            </CardContent>
          </Card>
        )}
      </div>
    );
  }, [rec, stage]);

  if (!rec) {
    return (
      <div className="flex items-center justify-center py-24 text-muted-foreground">
        <Loader2 className="mr-2 size-4 animate-spin" /> 加载案件
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <Link href="/" className="text-xs text-muted-foreground hover:text-foreground">
            ← 全部案件
          </Link>
          <h1 className="mt-1 text-2xl" style={{ fontFamily: "var(--font-serif-sc), serif" }}>
            {rec.title}
          </h1>
          <p className="font-mono text-xs text-muted-foreground">
            {rec.id} · {STAGE_LABEL[stage]}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {DOC_TYPES.map(([k, label]) => (
            <Button key={k} variant="outline" size="sm" onClick={() => exportDoc(k, label)}>
              <Download className="size-3.5" />
              {label}
            </Button>
          ))}
        </div>
      </div>

      <div className="mb-6 flex gap-2 overflow-x-auto pb-1">
        {STEPS.map((s, i) => (
          <button
            key={s.id}
            onClick={() => setActive(i)}
            className={`min-w-[9.5rem] rounded-xl border px-3 py-2 text-left text-xs ${
              active === i ? "border-primary bg-white shadow-sm" : "border-transparent bg-white/40"
            }`}
          >
            <div className="text-[10px] tracking-wide text-primary">{s.n}</div>
            <div className="font-medium">{s.title}</div>
          </button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-4">
          {active === 0 && (
            <Panel
              title="需求解析"
              actionLabel="运行 AI-1"
              busy={busy === "requirement_analysis"}
              onAction={() => run("requirement_analysis")}
              extra={
                rec.requirements ? (
                  <Button variant="outline" onClick={() => gate("confirm_requirement")} disabled={!!busy}>
                    人工核对完成
                  </Button>
                ) : null
              }
            >
              <p className="whitespace-pre-wrap rounded-lg bg-secondary/60 p-3 text-sm leading-6">
                {rec.intake_text}
              </p>
              {rec.requirements && (
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field label="人数">
                    {rec.requirements.party.adults}大 {rec.requirements.party.children}小
                    {rec.requirements.party.seniors ? ` ${rec.requirements.party.seniors}老` : ""}
                  </Field>
                  <Field label="天数">{rec.requirements.duration_days ?? "未识别"}</Field>
                  <Field label="目的地">{rec.requirements.destinations.join("、") || "—"}</Field>
                  <Field label="节奏 / 酒店">
                    {rec.requirements.pace} / {rec.requirements.hotel_level}
                  </Field>
                  <Field label="预算">
                    {rec.requirements.budget.amount
                      ? `${rec.requirements.budget.per_person ? "人均 " : ""}${rec.requirements.budget.amount}`
                      : "未提供"}
                  </Field>
                  <Field label="必避">{rec.requirements.must_avoid.join("、") || "无"}</Field>
                  <div className="sm:col-span-2">
                    <Field label="客户姓名（人工补全）">
                      <div className="mt-1 flex gap-2">
                        <Input
                          value={customerName}
                          onChange={(e) => setCustomerName(e.target.value)}
                          placeholder="例如 王女士"
                        />
                        <Button
                          variant="outline"
                          onClick={() => patch({ customer: { name: customerName } })}
                        >
                          保存
                        </Button>
                      </div>
                    </Field>
                  </div>
                </div>
              )}
            </Panel>
          )}

          {active === 1 && (
            <Panel
              title="行程生成"
              actionLabel="运行 AI-2"
              busy={busy === "itinerary_generate"}
              onAction={() => run("itinerary_generate")}
              extra={
                rec.itinerary ? (
                  <Button variant="outline" onClick={() => gate("confirm_itinerary")} disabled={!!busy}>
                    计调确认本版
                  </Button>
                ) : null
              }
            >
              {rec.itinerary ? (
                <>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-lg" style={{ fontFamily: "var(--font-serif-sc), serif" }}>
                      {rec.itinerary.title}
                    </h3>
                    <Badge>
                      {rec.itinerary.route_match.matched ? "命中自有线路后调整" : "无贴近线路，定制生成"}
                    </Badge>
                    {rec.itinerary.route_match.source_route_name && (
                      <span className="text-xs text-muted-foreground">
                        {rec.itinerary.route_match.source_route_name} · 相似度{" "}
                        {rec.itinerary.route_match.similarity}
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-muted-foreground">{rec.itinerary.notes}</p>
                  <div className="space-y-3">
                    {rec.itinerary.days.map((d: any) => (
                      <div key={d.day} className="rounded-lg border border-border bg-white p-3">
                        <div className="text-sm font-medium">
                          D{d.day} {d.title}
                          <span className="ml-2 text-xs font-normal text-muted-foreground">
                            {d.city} · 车程 {d.driving_hours}h
                            {d.altitude_m ? ` · ${d.altitude_m}m` : ""}
                          </span>
                        </div>
                        <ul className="mt-1 text-xs leading-6 text-muted-foreground">
                          {d.activities?.map((a: any, i: number) => (
                            <li key={i}>
                              {a.title}
                              {a.optional ? "（可选）" : ""}
                            </li>
                          ))}
                        </ul>
                        {d.stay && (
                          <div className="mt-1 text-xs">
                            住宿 {d.stay.hotel_name} · {d.stay.nights} 晚
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <Textarea
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      placeholder="计调批注，例如：D4 雪山改为可选，D5 改早出发"
                      className="bg-white"
                    />
                    <Button variant="outline" onClick={() => note && patch({ human_note: note })}>
                      写入批注
                    </Button>
                  </div>
                </>
              ) : (
                <Empty hint="先完成需求解析，再生成行程。命中自有线路会带 routeMatch。" />
              )}
            </Panel>
          )}

          {active === 2 && (
            <Panel
              title="行程审核"
              actionLabel="运行 AI-3"
              busy={busy === "itinerary_audit"}
              onAction={() => run("itinerary_audit")}
              extra={
                rec.itinerary_audit ? (
                  <Button
                    variant="outline"
                    onClick={() => gate("customer_confirm_itinerary")}
                    disabled={!!busy}
                  >
                    模拟客户确认行程
                  </Button>
                ) : null
              }
            >
              {rec.itinerary_audit ? (
                <div className="space-y-3">
                  <p className="text-sm">{rec.itinerary_audit.summary}</p>
                  <div className="flex gap-3 text-sm">
                    <span>匹配度 {(rec.itinerary_audit.match_score * 100).toFixed(0)}%</span>
                    <span>合理性 {(rec.itinerary_audit.rationality_score * 100).toFixed(0)}%</span>
                    <Badge>{rec.itinerary_audit.recommendation}</Badge>
                  </div>
                  <ul className="space-y-1 text-sm">
                    {rec.itinerary_audit.issues.map((i: any) => (
                      <li key={i.code + (i.related_day || "")}>
                        <Badge variant="secondary" className="mr-2">
                          {i.severity}
                        </Badge>
                        {i.message}
                      </li>
                    ))}
                    {!rec.itinerary_audit.issues.length && (
                      <li className="text-muted-foreground">未发现结构性问题。</li>
                    )}
                  </ul>
                </div>
              ) : (
                <Empty hint="计调确认行程后，AI 对照原始需求做匹配度审核。" />
              )}
            </Panel>
          )}

          {active === 3 && (
            <Panel
              title="成本核算"
              actionLabel="运行 AI-4"
              busy={busy === "cost_calculate"}
              onAction={() => run("cost_calculate")}
              extra={
                rec.cost_sheet ? (
                  <Button variant="outline" onClick={() => gate("confirm_cost")} disabled={!!busy}>
                    成本已复核
                  </Button>
                ) : null
              }
            >
              {rec.cost_sheet ? (
                <>
                  <div className="grid grid-cols-3 gap-2 text-sm">
                    <Stat label="自有价" value={rec.cost_sheet.subtotal_owned} />
                    <Stat label="AI 检索" value={rec.cost_sheet.subtotal_ai_search} />
                    <Stat label="空价条数" value={rec.cost_sheet.missing_count} />
                  </div>
                  <div className="overflow-x-auto rounded-lg border">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-secondary/80">
                        <tr>
                          <th className="px-2 py-2">项目</th>
                          <th>数量</th>
                          <th>单价</th>
                          <th>金额</th>
                          <th>来源</th>
                        </tr>
                      </thead>
                      <tbody>
                        {rec.cost_sheet.lines.map((l: any) => (
                          <tr key={l.id} className="border-t">
                            <td className="px-2 py-2">
                              {l.name}
                              <div className="text-[10px] text-muted-foreground">{l.spec}</div>
                            </td>
                            <td>
                              {l.qty} {l.unit}
                            </td>
                            <td>{l.unit_cost ?? "—"}</td>
                            <td>{l.amount ?? "—"}</td>
                            <td>
                              <span className={`rounded px-1.5 py-0.5 ${SOURCE_TONE[l.source]}`}>
                                {SOURCE_LABEL[l.source]}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {missingLines.length > 0 && (
                    <div className="rounded-lg border border-dashed p-3">
                      <div className="mb-2 text-xs">补录空价（写入后 source=manual）</div>
                      <div className="flex flex-wrap gap-2">
                        <select
                          className="h-8 rounded-md border px-2 text-sm"
                          value={fillId}
                          onChange={(e) => setFillId(e.target.value)}
                        >
                          <option value="">选择空价项</option>
                          {missingLines.map((l: any) => (
                            <option key={l.id} value={l.id}>
                              {l.name}
                            </option>
                          ))}
                        </select>
                        <Input
                          className="w-28"
                          placeholder="金额"
                          value={fillAmt}
                          onChange={(e) => setFillAmt(e.target.value)}
                        />
                        <Button
                          variant="outline"
                          onClick={() => {
                            if (!fillId || !fillAmt) return;
                            const lines = rec.cost_sheet.lines.map((l: any) =>
                              l.id === fillId
                                ? {
                                    ...l,
                                    amount: Number(fillAmt),
                                    unit_cost: Number(fillAmt) / (l.qty || 1),
                                    source: "manual",
                                    note: "计调补录",
                                  }
                                : l,
                            );
                            const estimated = lines.reduce(
                              (s: number, l: any) => s + (l.amount || 0),
                              0,
                            );
                            const missing_count = lines.filter((l: any) => l.source === "missing").length;
                            patch({
                              cost_sheet: {
                                ...rec.cost_sheet,
                                lines,
                                estimated_total: estimated,
                                missing_count,
                                subtotal_manual: lines
                                  .filter((l: any) => l.source === "manual")
                                  .reduce((s: number, l: any) => s + (l.amount || 0), 0),
                              },
                            });
                          }}
                        >
                          写入
                        </Button>
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <Empty hint="客户确认行程后，按人数聚合房间/包车/导游，自有价优先，没有的标 AI 检索或空价。" />
              )}
            </Panel>
          )}

          {active === 4 && (
            <Panel
              title="报价生成"
              actionLabel="运行 AI-5"
              busy={busy === "quote_generate"}
              onAction={() => run("quote_generate")}
              extra={
                rec.quote ? (
                  <Button variant="outline" onClick={() => gate("confirm_quote")} disabled={!!busy}>
                    利润已调整
                  </Button>
                ) : null
              }
            >
              <div className="flex flex-wrap items-end gap-2">
                <Field label="酒店毛利率 %">
                  <Input
                    className="mt-1 w-24"
                    value={hotelMargin}
                    onChange={(e) => setHotelMargin(e.target.value)}
                  />
                </Field>
                <Button
                  variant="outline"
                  onClick={() =>
                    patch({
                      margin_overrides: {
                        ...rec.margin_overrides,
                        hotel: Number(hotelMargin) / 100,
                      },
                    })
                  }
                >
                  保存利润率后请重新生成报价
                </Button>
              </div>
              {rec.quote ? (
                <div className="space-y-3">
                  <div className="grid grid-cols-3 gap-2">
                    <Stat label="成本合计" value={rec.quote.cost_total} />
                    <Stat label="销售合计" value={rec.quote.sell_total} />
                    <Stat
                      label="毛利率"
                      value={`${(rec.quote.gross_margin_rate * 100).toFixed(1)}%`}
                    />
                  </div>
                  <p className="text-sm leading-7">{rec.quote.copy_cover}</p>
                  <div>
                    <div className="text-xs font-medium">采购单</div>
                    <ul className="mt-1 text-xs">
                      {rec.procurement?.map((p: any, i: number) => (
                        <li key={i}>
                          {p.name} · {p.status} · {SOURCE_LABEL[p.source]}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="text-xs font-medium">风险项</div>
                    <ul className="mt-1 text-xs">
                      {rec.risks?.map((r: any) => (
                        <li key={r.code}>
                          [{r.level}] {r.title} — {r.mitigation}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              ) : (
                <Empty hint="数字由代码计算；封面说明由模型模板生成。可先改利润率再点生成。" />
              )}
            </Panel>
          )}

          {active === 5 && (
            <Panel
              title="报价审核"
              actionLabel="运行 AI-6"
              busy={busy === "quote_audit"}
              onAction={() => run("quote_audit")}
              extra={
                rec.quote_audit?.verdict === "pass" ? (
                  <Button onClick={() => gate("customer_confirm_quote")} disabled={!!busy}>
                    模拟客户确认报价
                  </Button>
                ) : rec.quote_audit ? (
                  <Button variant="outline" onClick={() => run("revise_suggest")} disabled={!!busy}>
                    按审核意见生成改单建议
                  </Button>
                ) : null
              }
            >
              {rec.quote_audit ? (
                <div className="space-y-3">
                  <p className="text-sm leading-7">{rec.quote_audit.summary}</p>
                  <ul className="space-y-2 text-sm">
                    {rec.quote_audit.findings.map((f: any) => (
                      <li key={f.code} className="rounded-lg border p-2">
                        <div className="font-medium">
                          {f.title}{" "}
                          <span className="text-xs font-normal text-muted-foreground">
                            {f.severity} → {f.revision_target}
                          </span>
                        </div>
                        <div className="text-muted-foreground">{f.detail}</div>
                        {f.persona_quote && (
                          <div className="mt-1 text-xs italic">「{f.persona_quote}」</div>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <Empty hint="审核角色读取画像、过往评语与毛利/价格来源规则，输出通过、有条件或退回。" />
              )}
            </Panel>
          )}
        </div>
        <aside className="space-y-4">
          {inspector}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm">人工闸门说明</CardTitle>
            </CardHeader>
            <CardContent className="text-xs leading-6 text-muted-foreground">
              蓝条是 AI 异步接口，橙意的确认按钮是 Java 侧闸门。接口不等于 AI
              内部每一步，避免把「人还没看过」的半成品送进下一环节。
            </CardContent>
          </Card>
        </aside>
      </div>
      <Separator className="my-8" />
      <p className="text-center text-xs text-muted-foreground">
        金额计算不经过 LLM。本 demo 使用 mock 抽取与检索价索引，接入 Dify 时只需替换 llm adapter。
      </p>
    </div>
  );
}

function Panel({
  title,
  children,
  actionLabel,
  onAction,
  busy,
  extra,
}: {
  title: string;
  children: ReactNode;
  actionLabel: string;
  onAction: () => void;
  busy: boolean;
  extra?: React.ReactNode;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
        <CardAction>
          <div className="flex flex-wrap justify-end gap-2">
            <Button onClick={onAction} disabled={busy}>
              {busy && <Loader2 className="size-4 animate-spin" />}
              {actionLabel}
            </Button>
            {extra}
          </div>
        </CardAction>
      </CardHeader>
      <CardContent className="space-y-4">{children}</CardContent>
    </Card>
  );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="text-sm">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div>{children}</div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-lg bg-secondary/70 p-3">
      <div className="text-[11px] text-muted-foreground">{label}</div>
      <div className="text-lg font-medium">{value}</div>
    </div>
  );
}

function Empty({ hint }: { hint: string }) {
  return (
    <p className="rounded-lg border border-dashed px-3 py-8 text-center text-sm text-muted-foreground">
      {hint}
    </p>
  );
}
