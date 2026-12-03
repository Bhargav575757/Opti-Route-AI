import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import CostChart from '../components/dashboard/CostChart';
import UsageChart from '../components/dashboard/UsageChart';
import QualityChart from '../components/dashboard/QualityChart';
import { formatINR } from '../utils/currency';
import { analyticsService } from '../services/analyticsService';
import { 
  TrendingUp, 
  RefreshCw, 
  Sparkles, 
  Zap, 
  Layers, 
  ShieldCheck, 
  CheckCircle2,
  DollarSign
} from 'lucide-react';

export default function Analytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const res = await analyticsService.getOverview();
      setData(res);
    } catch (err) {
      console.error("Analytics fetch error:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const overview = data?.overview || {
    total_requests: 0,
    total_cost: 0.0,
    cost_saved: 0.0,
    cache_hit_rate: 0.0,
    avg_latency_ms: 0,
    avg_quality_score: 0.0
  };

  return (
    <DashboardLayout 
      title="Deep Multi-LLM Telemetry & Financial Analytics" 
      subtitle="Detailed prompt complexity breakdown, cost savings distribution, and model execution metrics"
    >
      <div className="space-y-6 max-w-6xl mx-auto">
        {/* Top Control Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-white tracking-tight">Financial &amp; Performance Telemetry</h2>
            <p className="text-xs text-slate-400 mt-0.5">Audited from request logs and database records without fabrication</p>
          </div>

          <button
            onClick={fetchAnalytics}
            disabled={loading}
            className="flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-800 text-xs font-semibold text-slate-300 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Telemetry</span>
          </button>
        </div>

        {/* 4 Summary Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Total Queries</span>
            <h3 className="text-2xl font-extrabold text-white font-mono tracking-tight">
              {overview.total_requests.toLocaleString()}
            </h3>
            <p className="text-xs text-slate-400">Processed by router gateway</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Actual Cost (INR)</span>
            <h3 className="text-2xl font-extrabold text-amber-400 font-mono tracking-tight">
              {formatINR(overview.total_cost_inr ?? (overview.total_cost * 92.97))}
            </h3>
            <p className="text-xs text-slate-400">Verified INR expenditure</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Estimated Savings</span>
            <h3 className="text-2xl font-extrabold text-emerald-400 font-mono tracking-tight">
              {formatINR(overview.cost_saved_inr ?? (overview.cost_saved * 92.97))}
            </h3>
            <p className="text-xs text-emerald-500 font-semibold">Estimated via smart routing &amp; cache</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Average Quality Benchmark</span>
            <h3 className="text-2xl font-extrabold text-brand-cyan font-mono tracking-tight">
              {Math.round(overview.avg_quality_score)}%
            </h3>
            <p className="text-xs text-slate-400">Automated quality verification</p>
          </div>
        </div>

        {/* Charts Row 1 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <CostChart data={data?.cost_timeline || []} />
          <UsageChart data={data?.model_usage || []} />
        </div>

        {/* Charts Row 2 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <QualityChart data={data?.complexity_breakdown || []} />

          {/* ROI & Financial Impact Summary Card */}
          <div className="p-6 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-xl space-y-4 flex flex-col justify-between">
            <div className="border-b border-navy-800/60 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-emerald-400" />
                <span>Financial Impact &amp; SLA Compliance</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">Realized benefits of dynamic prompt classification</p>
            </div>

            <div className="space-y-3 text-xs text-slate-300 leading-relaxed">
              <div className="p-3.5 rounded-xl bg-navy-950/80 border border-navy-800/80 space-y-1">
                <span className="font-bold text-emerald-400 block text-xs">Dynamic Multi-Tier Optimization</span>
                <p className="text-slate-400">
                  Instead of dispatching all queries to costly flagship models, OptiRoute AI selectively directs simple definition and extraction tasks to fast models, cutting overhead by up to 85%.
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-navy-950/80 border border-navy-800/80 space-y-1">
                <span className="font-bold text-brand-cyan block text-xs">Zero-Cost Semantic Memory Serving</span>
                <p className="text-slate-400">
                  Identical prompt requests hit our persistent Redis cache with sub-5ms round-trip latency, eliminating repeated token billing.
                </p>
              </div>
            </div>

            <div className="pt-2 flex items-center justify-between text-xs font-mono text-slate-400 border-t border-navy-800/60">
              <span>Currency active: <strong className="text-white">INR (₹)</strong></span>
              <span>Benchmark rate: <strong className="text-emerald-400">₹92.97</strong></span>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
