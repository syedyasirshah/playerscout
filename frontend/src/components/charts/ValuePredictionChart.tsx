"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { ValuePrediction } from "@/types";

interface Props {
  prediction: ValuePrediction;
}

function formatValue(value: number): string {
  if (value >= 1_000_000) return `€${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `€${(value / 1_000).toFixed(0)}K`;
  return `€${value}`;
}

export default function ValuePredictionChart({ prediction }: Props) {
  const data = [
    { label: "Current", value: prediction.current_value },
    { label: "3 Months", value: prediction.predicted_value_3m },
    { label: "6 Months", value: prediction.predicted_value_6m },
    { label: "12 Months", value: prediction.predicted_value_12m },
  ];

  const colors = ["#6b7280", "#3b82f6", "#8b5cf6", "#10b981"];

  return (
    <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">Value Prediction</h3>
        <span
          className={`text-xs font-medium px-2 py-1 rounded-full ${
            prediction.trend === "rising"
              ? "bg-green-100 text-green-700"
              : prediction.trend === "declining"
              ? "bg-red-100 text-red-700"
              : "bg-gray-100 text-gray-700"
          }`}
        >
          {prediction.trend.toUpperCase()}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="label" tick={{ fontSize: 12 }} />
          <YAxis tickFormatter={formatValue} tick={{ fontSize: 12 }} />
          <Tooltip formatter={(value) => formatValue(Number(value))} />
          <Bar dataKey="value" radius={[6, 6, 0, 0]}>
            {data.map((_, index) => (
              <Cell key={index} fill={colors[index]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <p className="text-xs text-gray-500 mt-2">
        Confidence: {(prediction.confidence * 100).toFixed(0)}%
      </p>
    </div>
  );
}
