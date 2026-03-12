interface MetricIndicatorProps {
  label: string;
  value: string;
  tone: "good" | "medium" | "bad" | "neutral";
}

const toneStyles = {
  good: "bg-emerald-50 text-emerald-800 border-emerald-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  bad: "bg-rose-50 text-rose-800 border-rose-200",
  neutral: "bg-slate-50 text-slate-800 border-slate-200",
};

export function MetricIndicator({ label, value, tone }: MetricIndicatorProps) {
  return (
    <div className={`rounded-[24px] border px-4 py-4 ${toneStyles[tone]}`}>
      <p className="text-xs font-semibold uppercase tracking-[0.18em]">{label}</p>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
    </div>
  );
}
