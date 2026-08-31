export const STAGE_LABEL: Record<string, string> = {
  intake: "录入需求",
  requirement_review: "需求人工闸门",
  itinerary_review: "行程人工闸门",
  itinerary_audit: "行程审核",
  itinerary_confirmed: "客户确认行程",
  cost_review: "成本人工闸门",
  quote_review: "报价人工闸门",
  quote_audit: "报价审核",
  revision: "按审核改单",
  done: "结案",
};

export const STEPS = [
  { id: "ai1", n: "AI-1", title: "需求解析", step: "requirement_analysis", gate: "confirm_requirement" },
  { id: "ai2", n: "AI-2", title: "行程生成", step: "itinerary_generate", gate: "confirm_itinerary" },
  { id: "ai3", n: "AI-3", title: "行程审核", step: "itinerary_audit", gate: "customer_confirm_itinerary" },
  { id: "ai4", n: "AI-4", title: "成本核算", step: "cost_calculate", gate: "confirm_cost" },
  { id: "ai5", n: "AI-5", title: "报价生成", step: "quote_generate", gate: "confirm_quote" },
  { id: "ai6", n: "AI-6", title: "报价审核", step: "quote_audit", gate: "customer_confirm_quote" },
] as const;

export const SOURCE_LABEL: Record<string, string> = {
  owned: "自有价",
  ai_search: "AI 检索",
  manual: "人工补录",
  missing: "空价",
};

export const SOURCE_TONE: Record<string, string> = {
  owned: "bg-emerald-100 text-emerald-900",
  ai_search: "bg-amber-100 text-amber-900",
  manual: "bg-sky-100 text-sky-900",
  missing: "bg-rose-100 text-rose-900",
};

export const DOC_TYPES = [
  ["requirement_sheet", "客户需求单"],
  ["customer_profile", "客户资料单"],
  ["itinerary", "行程单"],
  ["itinerary_audit", "行程审核"],
  ["cost_sheet", "成本单"],
  ["quote_sheet", "报价单"],
  ["procurement_sheet", "采购单"],
  ["risk_sheet", "风险项"],
  ["audit_record", "审核记录"],
] as const;
