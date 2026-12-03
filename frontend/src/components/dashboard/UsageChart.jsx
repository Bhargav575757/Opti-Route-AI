import React from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { useTheme } from '../../context/ThemeContext';

const COLORS = ['#38bdf8', '#3b82f6', '#818cf8', '#10b981', '#f59e0b', '#ec4899'];

export default function UsageChart({ data = [] }) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  return (
    <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl flex flex-col justify-between h-full">
      <div className="border-b border-navy-800/60 pb-4 mb-4">
        <h3 className="text-base font-bold text-white tracking-tight">Active Model Share</h3>
        <p className="text-xs text-slate-400 mt-0.5">Execution percentage per candidate model</p>
      </div>

      <div className="h-64 w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-xs text-slate-500">
            No models invoked yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={80}
                paddingAngle={4}
                dataKey="value"
              >
                {data.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: isDark ? '#090d16' : '#ffffff', 
                  borderColor: isDark ? '#1e293b' : '#cbd5e1', 
                  borderRadius: '12px', 
                  color: isDark ? '#f8fafc' : '#0f172a',
                  fontSize: '12px'
                }} 
              />
              <Legend 
                verticalAlign="bottom" 
                height={40} 
                wrapperStyle={{ color: isDark ? '#94a3b8' : '#475569', fontSize: '11px', paddingTop: '10px' }} 
              />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
