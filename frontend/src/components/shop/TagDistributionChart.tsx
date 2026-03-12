import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { ShopTagDistributionItem } from "../../types";


interface TagDistributionChartProps {
  data: ShopTagDistributionItem[];
}

export function TagDistributionChart({ data }: TagDistributionChartProps) {
  if (data.length === 0) {
    return (
      <div className="rounded-[24px] border border-dashed border-ink/15 bg-white p-6 text-sm text-ink/65">
        Dati disponibili dopo le prime richieste.
      </div>
    );
  }

  return (
    <div className="rounded-[24px] border border-ink/10 bg-white p-4 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      <p className="text-sm font-semibold text-ink">Distribuzione per tag</p>
      <div className="mt-4 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e7ddd0" />
            <XAxis dataKey="tag_name" stroke="#7c4d2f" interval={0} angle={-18} textAnchor="end" height={56} />
            <YAxis allowDecimals={false} stroke="#4b5563" />
            <Tooltip />
            <Bar dataKey="request_count" fill="#2a6b67" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
