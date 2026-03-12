import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { ShopWeeklyStatsItem } from "../../types";


interface WeeklyChartProps {
  data: ShopWeeklyStatsItem[];
}

export function WeeklyChart({ data }: WeeklyChartProps) {
  if (data.length === 0 || data.every((item) => item.request_count === 0)) {
    return (
      <div className="rounded-[24px] border border-dashed border-ink/15 bg-white p-6 text-sm text-ink/65">
        Dati disponibili dopo le prime richieste.
      </div>
    );
  }

  return (
    <div className="rounded-[24px] border border-ink/10 bg-white p-4 shadow-[0_16px_40px_rgba(24,33,39,0.06)]">
      <p className="text-sm font-semibold text-ink">Richieste per settimana</p>
      <div className="mt-4 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e7ddd0" />
            <XAxis dataKey="week_label" stroke="#7c4d2f" />
            <YAxis allowDecimals={false} stroke="#4b5563" />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="request_count"
              stroke="#7c4d2f"
              strokeWidth={3}
              dot={{ fill: "#7c4d2f", r: 4 }}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
