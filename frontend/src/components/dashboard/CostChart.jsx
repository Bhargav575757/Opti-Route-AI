import React from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { formatINR } from '../../utils/currency';
import { useTheme } from '../../context/ThemeContext';

export default function CostChart({ data = [] }) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  return (
    <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5 border-b border-navy-800/60 pb-4">
        <div>
          <h3 className="text-base font-bold text-white tracking-tight">API Cost vs. Cost Saved (₹ INR)</h3>
          <p className="text-xs text-slate-400 mt-0.5">Real-time expenditure vs unoptimized single-model flagship baseline</p>
        </div>
        <div className="flex items-center gap-4 text-xs font-semibold">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-brand-blue" />
            <span className="text-slate-300">Actual Cost</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
            <span className="text-emerald-400">Cost Saved</span>
          </div>
        </div>
      </div>

      <div className="h-64 w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-xs text-slate-500">
            No telemetry data recorded yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="costGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4}/>
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0}/>
                </linearGradient>
                <linearGradient id="savedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.4}/>
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#1e293b' : '#e2e8f0'} opacity={0.8} />
              <XAxis dataKey="date" stroke={isDark ? '#64748b' : '#475569'} fontSize={11} tickLine={false} />
              <YAxis 
                stroke={isDark ? '#64748b' : '#475569'} 
                fontSize={11} 
                tickLine={false} 
                tickFormatter={(val) => `₹${Number(val).toFixed(1)}`} 
              />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: isDark ? '#090d16' : '#ffffff', 
                  borderColor: isDark ? '#1e293b' : '#cbd5e1', 
                  borderRadius: '12px', 
                  color: isDark ? '#f8fafc' : '#0f172a',
                  fontSize: '12px',
                  boxShadow: isDark ? '0 20px 25px -5px rgba(0, 0, 0, 0.5)' : '0 10px 25px -5px rgba(15, 23, 42, 0.12)'
                }}
                formatter={(value, name) => [formatINR(value), name]}
              />
              <Area 
                type="monotone" 
                dataKey="actual_cost_inr" 
                name="Actual Cost (₹)" 
                stroke="#3b82f6" 
                strokeWidth={2}
                fillOpacity={1} 
                fill="url(#costGrad)" 
              />
              <Area 
                type="monotone" 
                dataKey="saved_cost_inr" 
                name="Cost Saved (₹)" 
                stroke="#10b981" 
                strokeWidth={2}
                fillOpacity={1} 
                fill="url(#savedGrad)" 
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
