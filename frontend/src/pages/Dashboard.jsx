import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import StatCard from '../components/dashboard/StatCard';
import CostChart from '../components/dashboard/CostChart';
import UsageChart from '../components/dashboard/UsageChart';
import QualityChart from '../components/dashboard/QualityChart';
import RecentRequests from '../components/dashboard/RecentRequests';
import PaidBenchmarkComparison from '../components/dashboard/PaidBenchmarkComparison';
import { formatINR } from '../utils/currency';
import { analyticsService } from '../services/analyticsService';
import { 
  Zap, 
  Clock, 
  ShieldCheck, 
  Layers, 
  RefreshCw, 
  ArrowUpRight,
  TrendingUp,
  Sparkles,
  Server
} from 'lucide-react';
import { NavLink } from 'react-router-dom';

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const fetchDashboardData = async (sDate = startDate, eDate = endDate) => {
    setLoading(true);
    try {
      const [overviewData, recentData] = await Promise.all([
        analyticsService.getOverview(sDate, eDate),
        analyticsService.getRecentRequests(10)
      ]);
      setData(overviewData);
      setRequests(recentData);
    } catch (err) {
      console.error("Dashboard data fetch error:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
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
      title="Platform Operations Dashboard" 
      subtitle="Real-time multi-LLM telemetry, expenditure tracking, and dynamic routing efficiency"
    >
      <div className="space-y-6">
        {/* Banner with Gateway Status & Quick Action */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-brand-blue/15 via-navy-900 to-purple-600/10 border border-brand-blue/20 p-5 sm:p-6 shadow-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-xs font-mono font-bold text-emerald-400 uppercase tracking-wider">Multi-Cloud AI Gateway Online</span>
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold text-white tracking-tight">
              OptiRoute AI Intelligence Engine
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl leading-relaxed">
              Serving queries with sub-millisecond Redis memory lookups, automatic prompt complexity classification, and SLA-guaranteed model escalation.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <input
              type="date"
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value);
                fetchDashboardData(e.target.value, endDate);
              }}
              className="bg-navy-950 border border-navy-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-brand-blue"
              title="Start date"
            />
            <input
              type="date"
              value={endDate}
              onChange={(e) => {
                setEndDate(e.target.value);
                fetchDashboardData(startDate, e.target.value);
              }}
              className="bg-navy-950 border border-navy-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-brand-blue"
              title="End date"
            />
            {(startDate || endDate) && (
              <button
                type="button"
                onClick={() => {
                  setStartDate('');
                  setEndDate('');
                  fetchDashboardData('', '');
                }}
                className="px-2.5 py-1.5 rounded-xl bg-navy-800 text-xs text-slate-300 hover:text-white"
              >
                Clear
              </button>
            )}
            <button
              onClick={() => fetchDashboardData()}
              disabled={loading}
              className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-navy-950/80 hover:bg-navy-800 border border-navy-700 text-xs font-semibold text-slate-300 hover:text-white transition shadow-sm disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh Metrics</span>
            </button>
            <NavLink
              to="/playground"
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-blue hover:bg-blue-600 text-white text-xs font-bold shadow-md shadow-brand-blue/25 transition group"
            >
              <Sparkles className="w-3.5 h-3.5 group-hover:scale-110 transition-transform" />
              <span>AI Console</span>
            </NavLink>
          </div>
        </div>

        {/* 6 Key Telemetry Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
          <StatCard
            title="Total Requests"
            value={overview.total_requests.toLocaleString()}
            subtext="Processed queries"
            icon={Layers}
            color="blue"
          />
          <StatCard
            title="Total Cost (INR)"
            value={formatINR(overview.total_cost_inr ?? (overview.total_cost * 92.97))}
            subtext="Verified INR expenditure"
            color="amber"
          />
          <StatCard
            title="Estimated Savings (INR)"
            value={formatINR(overview.cost_saved_inr ?? (overview.cost_saved * 92.97))}
            subtext="Estimated via routing & cache"
            color="emerald"
            trend="Savings"
          />
          <StatCard
            title="Cache Hit Rate"
            value={`${overview.cache_hit_rate}%`}
            subtext="Redis memory efficiency"
            icon={Zap}
            color="cyan"
          />
          <StatCard
            title="Avg Latency"
            value={`${Math.round(overview.avg_latency_ms)}ms`}
            subtext="Round-trip response time"
            icon={Clock}
            color="purple"
          />
          <StatCard
            title="Quality Score"
            value={`${Math.round(overview.avg_quality_score)}%`}
            subtext="Verification benchmark"
            icon={ShieldCheck}
            color="emerald"
          />
        </div>

        {/* Paid Model Cost Comparison (INR) */}
        <PaidBenchmarkComparison benchmark={data?.paid_benchmark_comparison} />

        {/* Charts Row 1: Cost Timeline & Model Usage */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <CostChart data={data?.cost_timeline || []} />
          </div>
          <div>
            <UsageChart data={data?.model_usage || []} />
          </div>
        </div>

        {/* Charts Row 2: Complexity Breakdown & Recent Requests */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div>
            <QualityChart data={data?.complexity_breakdown || []} />
          </div>
          <div className="lg:col-span-2">
            <RecentRequests requests={requests} />
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
