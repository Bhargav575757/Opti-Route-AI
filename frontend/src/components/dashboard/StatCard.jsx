import React from 'react';

export default function StatCard({ title, value, subtext, icon: Icon, trend, color = 'blue' }) {
  const colorMap = {
    blue: {
      text: 'text-brand-blue',
      bg: 'bg-brand-blue/10 border-brand-blue/20',
      glow: 'from-brand-blue/10 to-transparent'
    },
    cyan: {
      text: 'text-brand-cyan',
      bg: 'bg-brand-cyan/10 border-brand-cyan/20',
      glow: 'from-brand-cyan/10 to-transparent'
    },
    emerald: {
      text: 'text-emerald-400',
      bg: 'bg-emerald-500/10 border-emerald-500/20',
      glow: 'from-emerald-500/10 to-transparent'
    },
    amber: {
      text: 'text-amber-400',
      bg: 'bg-amber-500/10 border-amber-500/20',
      glow: 'from-amber-500/10 to-transparent'
    },
    purple: {
      text: 'text-purple-400',
      bg: 'bg-purple-500/10 border-purple-500/20',
      glow: 'from-purple-500/10 to-transparent'
    },
    rose: {
      text: 'text-rose-400',
      bg: 'bg-rose-500/10 border-rose-500/20',
      glow: 'from-rose-500/10 to-transparent'
    },
  };

  const scheme = colorMap[color] || colorMap.blue;

  return (
    <div className="relative group overflow-hidden bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-5 hover:border-navy-700 transition-all duration-200 shadow-lg hover:shadow-xl">
      {/* Subtle top ambient glow */}
      <div className={`absolute -top-12 -right-12 w-28 h-28 bg-gradient-to-b ${scheme.glow} rounded-full blur-2xl group-hover:opacity-100 opacity-60 transition-opacity pointer-events-none`} />

      <div className="flex items-center justify-between">
        <span className="text-[11px] font-bold text-slate-400 tracking-wider uppercase">{title}</span>
        {Icon && (
          <div className={`w-9 h-9 rounded-xl border flex items-center justify-center ${scheme.bg} ${scheme.text} shadow-sm group-hover:scale-105 transition-transform`}>
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>

      <div className="mt-3.5">
        <h3 className="text-2xl font-extrabold text-white tracking-tight font-mono">{value}</h3>
        <div className="flex items-center justify-between mt-1.5 gap-2">
          <p className="text-xs text-slate-400 truncate">{subtext}</p>
          {trend && (
            <span className="text-[10px] font-bold text-emerald-400 bg-emerald-500/15 border border-emerald-500/30 px-2 py-0.5 rounded-full shrink-0">
              {trend}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
