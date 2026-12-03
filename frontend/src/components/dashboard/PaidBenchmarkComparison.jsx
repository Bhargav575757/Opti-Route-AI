import React, { useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from 'recharts';
import { formatINR } from '../../utils/currency';
import { useTheme } from '../../context/ThemeContext';
import { Coins, TrendingDown, Cpu } from 'lucide-react';

const BAR_COLORS = ['#3b82f6', '#a855f7', '#06b6d4'];

export default function PaidBenchmarkComparison({ benchmark }) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  const [selectedTier, setSelectedTier] = useState('SIMPLE');

  if (!benchmark || !benchmark.totals) return null;

  const t = benchmark.totals;
  const detailed = benchmark.by_complexity_detailed || {};
  const tierData = detailed[selectedTier] || {
    complexity: selectedTier,
    requests: 0,
    input_tokens: 0,
    output_tokens: 0,
    actual_cost_inr: 0,
    models: [],
  };

  const chartData = [
    { name: 'Actual Cost', cost: tierData.actual_cost_inr || 0, fill: '#10b981' },
    ...(tierData.models || []).map((m, idx) => ({
      name: m.display_name,
      cost: m.equivalent_cost_inr || 0,
      fill: BAR_COLORS[idx % BAR_COLORS.length],
    })),
  ];

  return (
    <div className="bg-navy-900/90 border border-navy-800 rounded-2xl p-6 shadow-xl space-y-6">
      {/* Section Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-navy-800/80 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Coins className="w-5 h-5 text-emerald-400" />
            <span>Paid Model Cost Comparison</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Complexity-based hypothetical INR comparison from actual recorded token usage — not actual paid API calls (cached hits excluded from double-counting)
          </p>
        </div>
        <div className="text-[11px] font-mono text-slate-400 bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 shrink-0">
          Rate: ₹{benchmark.exchange_rate} • Updated: {benchmark.exchange_rate_updated_at}
        </div>
      </div>

      {/* Overall Summary Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 rounded-xl bg-navy-950/80 border border-emerald-500/30 space-y-1">
          <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">Actual Cost</div>
          <div className="text-xl font-extrabold text-white font-mono">{formatINR(t.actual_cost_inr)}</div>
          <div className="text-[11px] text-slate-400">{t.cached_requests} cached hits excluded</div>
        </div>

        <div className="p-4 rounded-xl bg-navy-950/80 border border-navy-800 space-y-1">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1">
            <Cpu className="w-3.5 h-3.5 text-brand-cyan" />
            <span>Total Recorded Tokens</span>
          </div>
          <div className="text-sm font-bold text-white font-mono pt-1">
            Input: {(t.total_input_tokens || 0).toLocaleString('en-IN')}
          </div>
          <div className="text-sm font-bold text-slate-300 font-mono">
            Output: {(t.total_output_tokens || 0).toLocaleString('en-IN')}
          </div>
        </div>

        <div className="p-4 rounded-xl bg-navy-950/80 border border-navy-800 flex flex-col justify-between">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Select Complexity Category
          </div>
          <div className="grid grid-cols-3 gap-1.5 bg-navy-900 p-1 rounded-xl border border-navy-800 mt-2">
            {['SIMPLE', 'MODERATE', 'COMPLEX'].map((tier) => (
              <button
                key={tier}
                type="button"
                onClick={() => setSelectedTier(tier)}
                className={`py-1.5 rounded-lg text-[11px] font-bold transition ${selectedTier === tier
                  ? 'bg-brand-blue text-white shadow'
                  : 'text-slate-400 hover:text-white'
                  }`}
              >
                {tier}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Selected Complexity Tier Benchmark Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-navy-950/80 border border-emerald-500/30 space-y-1">
          <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-400">
            {selectedTier} Actual Cost
          </div>
          <div className="text-lg font-extrabold text-white font-mono">{formatINR(tierData.actual_cost_inr)}</div>
          <div className="text-[11px] text-slate-400">
            {tierData.requests} requests • {(tierData.input_tokens + tierData.output_tokens).toLocaleString('en-IN')} tokens
          </div>
        </div>

        {(tierData.models || []).length === 0 ? (
          <div className="sm:col-span-3 p-4 rounded-xl bg-navy-950/70 border border-navy-800 text-xs text-slate-400 flex items-center">
            No {selectedTier} requests with complexity-specific benchmarks recorded yet. Send a {selectedTier} prompt in Playground to populate this tier.
          </div>
        ) : (
          tierData.models.map((m, idx) => (
            <div key={m.model_key} className="p-4 rounded-xl bg-navy-950/80 border border-navy-800 space-y-1">
              <div className="text-[11px] font-bold uppercase tracking-wider" style={{ color: BAR_COLORS[idx % BAR_COLORS.length] }}>
                Estimated {m.display_name} Equivalent
              </div>
              <div className="text-lg font-extrabold text-white font-mono">{formatINR(m.equivalent_cost_inr)}</div>
              <div className="text-[11px] text-emerald-400 font-semibold">
                Estimated Savings: {formatINR(m.estimated_savings_inr)}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Chart */}
      <div className="bg-navy-950/70 border border-navy-800/80 rounded-xl p-4">
        <div className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-3 flex items-center gap-2">
          <TrendingDown className="w-4 h-4 text-emerald-400" />
          <span>{selectedTier} Tier: Actual Cost vs. Paid Model Equivalents (INR)</span>
        </div>
        <div className="h-60">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 10, right: 16, left: 4, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#1e293b' : '#e2e8f0'} />
              <XAxis dataKey="name" tick={{ fill: isDark ? '#94a3b8' : '#475569', fontSize: 11 }} />
              <YAxis tick={{ fill: isDark ? '#94a3b8' : '#475569', fontSize: 11 }} tickFormatter={(v) => `₹${v}`} />
              <Tooltip
                contentStyle={{
                  backgroundColor: isDark ? '#0f172a' : '#ffffff',
                  borderColor: isDark ? '#334155' : '#cbd5e1',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: isDark ? '#f8fafc' : '#0f172a',
                }}
                formatter={(value) => [formatINR(value), 'Cost (INR)']}
              />
              <Bar dataKey="cost" radius={[8, 8, 0, 0]}>
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
