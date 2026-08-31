"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

export default function LibraryPage() {
  const [routes, setRoutes] = useState<any[]>([]);
  const [prices, setPrices] = useState<any>(null);
  const [auditor, setAuditor] = useState<any>(null);

  useEffect(() => {
    Promise.all([
      api.get("/knowledge/routes"),
      api.get("/knowledge/prices"),
      api.get("/knowledge/auditor"),
    ])
      .then(([r, p, a]) => {
        setRoutes(r);
        setPrices(p);
        setAuditor(a);
      })
      .catch((e) => toast.error(e.message));
  }, []);

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-3xl" style={{ fontFamily: "var(--font-serif-sc), serif" }}>
          自有线路 · 价格本 · 审核画像
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-7 text-muted-foreground">
          这些数据在生产环境由 Java 主数据同步到网关缓存。Demo
          内置一份云南/西藏/海南/四川线路和协议价，供匹配引擎与成本引擎使用。
        </p>
      </div>

      <section>
        <h2 className="mb-3 text-sm font-medium">自有线路</h2>
        <div className="grid gap-3 md:grid-cols-2">
          {routes.map((r) => (
            <Card key={r.id}>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">{r.name}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                {r.duration_days} 天 · {r.theme} · {r.destinations.join(" / ")}
                <div className="mt-1 flex flex-wrap gap-1">
                  {r.suitable?.map((s: string) => (
                    <Badge key={s} variant="secondary">
                      {s}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {prices && (
        <section className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">酒店协议价（间夜）</CardTitle>
            </CardHeader>
            <CardContent className="text-sm">
              {prices.hotels.map((h: any) => (
                <div key={h.id} className="flex justify-between border-b py-1 last:border-0">
                  <span>
                    {h.city} · {h.name}
                  </span>
                  <span className="font-mono">¥{h.room_cost}</span>
                </div>
              ))}
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle className="text-base">车辆 / 门票</CardTitle>
            </CardHeader>
            <CardContent className="text-sm">
              {prices.vehicles.map((v: any) => (
                <div key={v.id} className="flex justify-between py-1">
                  <span>{v.name}</span>
                  <span className="font-mono">¥{v.day_cost}/天</span>
                </div>
              ))}
              <div className="my-2 border-t" />
              {prices.tickets.map((t: any) => (
                <div key={t.id} className="flex justify-between py-1">
                  <span>{t.name}</span>
                  <span className="font-mono">成人 ¥{t.adult}</span>
                </div>
              ))}
            </CardContent>
          </Card>
        </section>
      )}

      {auditor && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              审核画像 · {auditor.name}（{auditor.title}）
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm leading-7">
            <ul className="list-disc pl-5">
              {auditor.personality.map((p: string) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
            <div className="rounded-lg bg-secondary/70 p-3 text-xs">
              {auditor.catchphrases.map((c: string) => (
                <p key={c}>「{c}」</p>
              ))}
            </div>
            <div>
              <div className="text-xs font-medium">过往审核 few-shot</div>
              {auditor.few_shots.map((f: any) => (
                <p key={f.case} className="mt-1 text-xs text-muted-foreground">
                  {f.verdict.toUpperCase()} · {f.case} — {f.comment}
                </p>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
