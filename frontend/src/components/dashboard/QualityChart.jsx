import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useTheme } from '../../context/ThemeContext';

export default function QualityChart({ data = [] }) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';
  return (
    <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl flex flex-col justify-between h-full">
      <div className="border-b border-navy-800/60 pb-4 mb-4">
        <h3 className="text-base font-bold text-white tracking-tight">Complexity Breakdown</h3>
        <p className="text-xs text-slate-400 mt-0.5">Prompt complexity levels classified by NLP engine</p>
      </div>

      <div className="h-64 w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-xs text-slate-500">
            No complexity records yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#1e293b' : '#e2e8f0'} opacity={0.8} />
              <XAxis dataKey="name" stroke={isDark ? '#64748b' : '#475569'} fontSize={11} tickLine={false} />
              <YAxis stroke={isDark ? '#64748b' : '#475569'} fontSize={11} tickLine={false} allowDecimals={false} />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: isDark ? '#090d16' : '#ffffff', 
                  borderColor: isDark ? '#1e293b' : '#cbd5e1', 
                  borderRadius: '12px', 
                  color: isDark ? '#f8fafc' : '#0f172a',
                  fontSize: '12px'
                }} 
              />
              <Bar dataKey="value" name="Prompts" fill="#38bdf8" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
