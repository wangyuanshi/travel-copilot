import Link from "next/link";

export function SiteHeader() {
  return (
    <header className="border-b border-border/80 bg-[oklch(0.28_0.035_155)] text-[oklch(0.96_0.01_95)]">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-baseline gap-2">
          <span
            className="text-lg tracking-wide"
            style={{ fontFamily: "var(--font-serif-sc), serif" }}
          >
            旅智
          </span>
          <span className="text-xs text-white/70">行程 · 报价 · 审核 工作台</span>
        </Link>
        <nav className="flex items-center gap-4 text-sm text-white/80">
          <Link href="/" className="hover:text-white">
            案件
          </Link>
          <Link href="/library" className="hover:text-white">
            线路与价格库
          </Link>
          <Link href="/architecture" className="hover:text-white">
            架构说明
          </Link>
        </nav>
      </div>
    </header>
  );
}
