import {
  ResponsiveContainer,
  LineChart,
  Line,
  Tooltip,
  ReferenceLine,
} from "recharts";

interface DataPoint {
  value: number;
  timestamp?: string;
}

interface Props {
  data: DataPoint[];
  color?: string;
  avgLine?: number;
}

export function DurationChart({ data, color = "#4f8ef7", avgLine }: Props) {
  if (!data.length) {
    return (
      <div className="h-12 flex items-center justify-center text-xs text-[#5a6377]">
        No data
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={48}>
      <LineChart data={data} margin={{ top: 4, right: 0, bottom: 4, left: 0 }}>
        {avgLine !== undefined && (
          <ReferenceLine
            y={avgLine}
            stroke="#2a2f45"
            strokeDasharray="3 3"
          />
        )}
        <Tooltip
          contentStyle={{
            background: "#1a1d27",
            border: "1px solid #2a2f45",
            borderRadius: "6px",
            color: "#e8eaf0",
            fontSize: "11px",
          }}
          formatter={(v: number) => [`${v}s`, "Duration"]}
          labelFormatter={() => ""}
        />
        <Line
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={1.5}
          dot={false}
          activeDot={{ r: 3, fill: color }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}
