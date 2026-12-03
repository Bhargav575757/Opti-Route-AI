import React from 'react';
import { Zap, CheckCircle2, AlertCircle, ArrowUpRight } from 'lucide-react';
import { NavLink } from 'react-router-dom';

export default function RecentRequests({ requests = [] }) {
  const getComplexityBadge = (level) => {
    switch (level?.toUpperCase()) {
      case 'SIMPLE':
        return <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/25">SIMPLE</span>;
      case 'MODERATE':
        return <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-brand-blue/15 text-brand-cyan border border-brand-blue/30">MODERATE</span>;
      case 'COMPLEX':
        return <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-purple-500/15 text-purple-400 border border-purple-500/30">COMPLEX</span>;
      default:
        return <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-slate-800 text-slate-400">NORMAL</span>;
    }
  };

  return (
    <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl overflow-hidden flex flex-col justify-between">
      <div className="flex items-center justify-between mb-4 border-b border-navy-800/60 pb-4">
        <div>
          <h3 className="text-base font-bold text-white tracking-tight">Recent Execution Requests</h3>
          <p className="text-xs text-slate-400 mt-0.5">Live audit trail displaying model selection reasons, tokens, and INR ₹ expenditure</p>
        </div>
        <NavLink
          to="/playground"
          className="flex items-center gap-1 text-xs font-semibold text-brand-cyan hover:underline"
        >
          <span>Open Console</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </NavLink>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse min-w-[700px]">
          <thead>
            <tr className="border-b border-navy-800/80 text-slate-400 font-bold uppercase text-[10px] tracking-wider">
              <th className="py-2.5 px-3">Prompt</th>
              <th className="py-2.5 px-3">Complexity</th>
              <th className="py-2.5 px-3">Cache</th>
              <th className="py-2.5 px-3">Selected Model</th>
              <th className="py-2.5 px-3">Tokens</th>
              <th className="py-2.5 px-3">Cost (₹)</th>
              <th className="py-2.5 px-3">Latency</th>
              <th className="py-2.5 px-3">Quality</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-navy-800/50 text-slate-300 font-medium text-xs">
            {requests.length === 0 ? (
              <tr>
                <td colSpan="8" className="py-8 text-center text-slate-500">
                  No request records yet. Run your first prompt in the AI Playground!
                </td>
              </tr>
            ) : (
              requests.map((req, idx) => (
                <tr key={req.id || idx} className="hover:bg-navy-850/50 transition">
                  <td className="py-3 px-3 max-w-[220px] truncate font-mono text-slate-200">
                    {req.prompt}
                  </td>
                  <td className="py-3 px-3">{getComplexityBadge(req.complexity)}</td>
                  <td className="py-3 px-3">
                    {req.cache_hit ? (
                      <span className="flex items-center gap-1 text-emerald-400 font-semibold font-mono text-[11px]">
                        <Zap className="w-3 h-3" /> HIT
                      </span>
                    ) : (
                      <span className="text-slate-500 font-mono text-[11px]">MISS</span>
                    )}
                  </td>
                  <td className="py-3 px-3 font-mono font-semibold text-brand-cyan">
                    {req.selected_model}
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-400">
                    {req.total_tokens || (req.input_tokens + req.output_tokens) || '-'}
                  </td>
                  <td className="py-3 px-3 font-mono font-bold text-white">
                    ₹{((req.cost || 0) * 83.50).toFixed(4)}
                  </td>
                  <td className="py-3 px-3 font-mono text-slate-400">
                    {Math.round(req.latency_ms)}ms
                  </td>
                  <td className="py-3 px-3 font-mono">
                    <span className="text-emerald-400 font-semibold">
                      {req.quality_score ? `${req.quality_score}%` : 'PASS'}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
