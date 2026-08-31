"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { ArrowRight, MapPinned, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { STAGE_LABEL } from "@/lib/labels";

type Preset = { id: string; title: string; intake: string };
type CaseRow = { id: string; title: string; stage: string; updated_at: string };

export function HomeClient() {
  const router = useRouter();
  const [presets, setPresets] = useState<Preset[]>([]);
  const [cases, setCases] = useState<CaseRow[]>([]);
  const [intake, setIntake] = useState("");
  const [busy, setBusy] = useState(false);

  async function refresh() {
    try {
      const [p, c] = await Promise.all([api.get("/demo/presets"), api.get("/demo/cases")]);
      setPresets(p);
      setCases(c);
    } catch {
      toast.error("无法连接 AI 网关，请确认 gateway 已启动");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function create(text: string, title?: string, presetId?: string) {
    if (!text.trim() && !presetId) {
      toast.error("请先填写客户需求");
      return;
    }
    setBusy(true);
    try {
      const rec = await api.post("/demo/cases", {
        intake_text: text,
        title,
        preset_id: presetId,
      });
      toast.success("已建案，进入工作台");
      router.push(`/cases/${rec.id}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "建案失败");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <section className="mb-10 grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
        <div>
          <p className="mb-2 text-xs tracking-[0.2em] text-primary uppercase">
            Human gates · not 1:1 AI steps
          </p>
          <h1
            className="text-3xl leading-tight text-foreground sm:text-4xl"
            style={{ fontFamily: "var(--font-serif-sc), serif" }}
          >
            人机协同的旅行计调台
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-7 text-muted-foreground">
            客户口述需求 → AI 抽成标准结构 → 计调改行程 → 客户确认 →
            按人数排房排车并用
            <strong className="text-foreground">自有价格优先</strong>
            核算 → 代码算出报价、模型只写话术 → 审核画像给出通过 / 有条件 / 退回。 Java
            业务系统只对接本网关，不直连模型。
          </p>
        </div>
        <Card className="border-primary/15 shadow-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">新咨询</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Textarea
              value={intake}
              onChange={(e) => setIntake(e.target.value)}
              placeholder="粘贴微信里客户发来的需求，例如人数、天数、目的地、忌讳购物、预算……"
              className="min-h-32 bg-white"
            />
            <Button disabled={busy} onClick={() => create(intake, "手工录入咨询")} className="w-full">
              建案并开始解析
              <ArrowRight className="size-4" />
            </Button>
          </CardContent>
        </Card>
      </section>

      <h2 className="mb-3 text-sm font-medium text-muted-foreground">三条预置样例，覆盖三种路径</h2>
      <div className="mb-10 grid gap-4 md:grid-cols-3">
        {presets.map((p) => (
          <Card key={p.id} className="flex flex-col">
            <CardHeader className="pb-2">
              <div className="mb-1 flex items-center gap-2 text-primary">
                {p.id.includes("custom") ? (
                  <Sparkles className="size-4" />
                ) : (
                  <MapPinned className="size-4" />
                )}
                <span className="text-xs">{p.id}</span>
              </div>
              <CardTitle className="text-base leading-6">{p.title}</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-1 flex-col gap-3">
              <p className="line-clamp-5 flex-1 text-xs leading-6 text-muted-foreground">{p.intake}</p>
              <Button variant="outline" disabled={busy} onClick={() => create(p.intake, p.title, p.id)}>
                用此需求开案
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <h2 className="mb-3 text-sm font-medium text-muted-foreground">进行中的案件</h2>
      {cases.length === 0 ? (
        <p className="rounded-lg border border-dashed border-border bg-white/50 px-4 py-8 text-center text-sm text-muted-foreground">
          还没有案件。用上面的样例开一个，大约两分钟可以走完整条链路。
        </p>
      ) : (
        <div className="overflow-hidden rounded-xl border border-border bg-white">
          {cases.map((c) => (
            <button
              key={c.id}
              onClick={() => router.push(`/cases/${c.id}`)}
              className="flex w-full items-center justify-between gap-3 border-b border-border px-4 py-3 text-left last:border-0 hover:bg-secondary/60"
            >
              <div>
                <div className="text-sm font-medium">{c.title}</div>
                <div className="font-mono text-xs text-muted-foreground">{c.id}</div>
              </div>
              <Badge variant="secondary">{STAGE_LABEL[c.stage] || c.stage}</Badge>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
