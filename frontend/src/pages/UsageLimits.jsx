import React, { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import DashboardLayout from '../components/layout/DashboardLayout';
import { usageService } from '../services/usageService';
import { formatINR } from '../utils/currency';
import { useTheme } from '../context/ThemeContext';
import {
  Gauge,
  Coins,
  Cpu,
  Zap,
  ShieldAlert,
  CheckCircle2,
  RefreshCw,
  Calendar,
  Search,
  ChevronLeft,
  ChevronRight,
  TrendingDown,
  Save,
  Clock,
  Lock,
} from 'lucide-react';

function getISTToday() {
  return new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
}

export default function UsageLimits() {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === 'dark';

  const todayIST = getISTToday();
  const [view, setView] = useState('daily'); // daily | monthly | yearly
  const [selectedDate, setSelectedDate] = useState(todayIST);
  const [selectedMonth, setSelectedMonth] = useState(todayIST.slice(0, 7));
  const [selectedYear, setSelectedYear] = useState(todayIST.slice(0, 4));
  const [sortBy, setSortBy] = useState('highest_usage');
  const [chartMetric, setChartMetric] = useState('tokens'); // tokens | requests

  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [authRequired, setAuthRequired] = useState(false);

  // Budget configuration form
  const [limitsForm, setLimitsForm] = useState({
    daily_limit_inr: 100,
    monthly_limit_inr: 1000,
    yearly_limit_inr: 10000,
    exhaustion_action: 'warn',
  });
  const [savingLimits, setSavingLimits] = useState(false);
  const [limitFeedback, setLimitFeedback] = useState(null);

  // Detailed Usage History
  const [history, setHistory] = useState({ total: 0, page: 1, page_size: 10, items: [] });
  const [historyLoading, setHistoryLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [providerFilter, setProviderFilter] = useState('all');
  const [complexityFilter, setComplexityFilter] = useState('ALL');
  const [cacheFilter, setCacheFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [historyPage, setHistoryPage] = useState(1);

  const fetchSummary = useCallback(async () => {
    const token = localStorage.getItem('optiroute_token');
    if (!token) {
      setAuthRequired(true);
      setLoading(false);
      return;
    }
    setLoading(true);
    setAuthRequired(false);
    try {
      const data = await usageService.getSummary({
        view,
        date: selectedDate,
        month: selectedMonth,
        year: selectedYear,
        sort_by: sortBy,
      });
      setSummary(data);
      if (data?.budget?.limits) {
        setLimitsForm({
          daily_limit_inr: data.budget.limits.daily_limit_inr ?? 100,
          monthly_limit_inr: data.budget.limits.monthly_limit_inr ?? 1000,
          yearly_limit_inr: data.budget.limits.yearly_limit_inr ?? 10000,
          exhaustion_action: data.budget.limits.exhaustion_action || 'warn',
        });
      }
    } catch (err) {
      if (err?.response?.status === 401) {
        setAuthRequired(true);
      } else {
        console.error('Usage summary fetch failed:', err);
      }
    } finally {
      setLoading(false);
    }
  }, [view, selectedDate, selectedMonth, selectedYear, sortBy]);

  const fetchHistory = useCallback(async () => {
    const token = localStorage.getItem('optiroute_token');
    if (!token) return;
    setHistoryLoading(true);
    try {
      const data = await usageService.getHistory({
        page: historyPage,
        page_size: 10,
        search: searchQuery || undefined,
        provider: providerFilter !== 'all' ? providerFilter : undefined,
        complexity: complexityFilter !== 'ALL' ? complexityFilter : undefined,
        cache_status: cacheFilter !== 'all' ? cacheFilter : undefined,
        status: statusFilter !== 'all' ? statusFilter : undefined,
      });
      setHistory(data);
    } catch (err) {
      if (err?.response?.status === 401) setAuthRequired(true);
    } finally {
      setHistoryLoading(false);
    }
  }, [historyPage, searchQuery, providerFilter, complexityFilter, cacheFilter, statusFilter]);

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  const handleSaveLimits = async (e) => {
    e.preventDefault();
    setSavingLimits(true);
    setLimitFeedback(null);
    try {
      await usageService.updateLimits({
        daily_limit_inr: parseFloat(limitsForm.daily_limit_inr) || 0,
        monthly_limit_inr: parseFloat(limitsForm.monthly_limit_inr) || 0,
        yearly_limit_inr: parseFloat(limitsForm.yearly_limit_inr) || 0,
        exhaustion_action: limitsForm.exhaustion_action,
      });
      setLimitFeedback('Usage limits & budget policy saved!');
      fetchSummary();
      setTimeout(() => setLimitFeedback(null), 3500);
    } catch (err) {
      setLimitFeedback(err?.response?.data?.detail || 'Failed to save limits.');
    } finally {
      setSavingLimits(false);
    }
  };

  if (authRequired) {
    return (
      <DashboardLayout
        title="Usage &amp; Limits"
        subtitle="Screen Time-inspired token consumption, INR spending, and budget controls (Asia/Kolkata)"
      >
        <div className="max-w-lg mx-auto mt-12 p-8 rounded-2xl bg-navy-900/80 border border-navy-800/80 text-center space-y-4 shadow-xl">
          <div className="w-12 h-12 rounded-2xl bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 flex items-center justify-center mx-auto">
            <Lock className="w-6 h-6" />
          </div>
          <h2 className="text-lg font-bold text-white">Sign in to view your Usage &amp; Limits</h2>
          <p className="text-xs text-slate-400 leading-relaxed">
            Usage metrics, budget limits, and request history are strictly isolated per account.
          </p>
          <Link
            to="/login"
            className="inline-block px-5 py-2.5 rounded-xl bg-brand-blue hover:bg-blue-600 text-white text-xs font-bold transition"
          >
            Sign In
          </Link>
        </div>
      </DashboardLayout>
    );
  }

  const ov = summary?.overview;
  const period = summary?.period;
  const budget = summary?.budget;
  const models = summary?.models || [];
  const alerts = budget?.alerts || [];

  const totalPages = Math.max(1, Math.ceil((history.total || 0) / (history.page_size || 10)));

  return (
    <DashboardLayout
      title="Usage &amp; Limits"
      subtitle="iPhone Screen Time-style token telemetry, INR spending, and budget controls (IST • Asia/Kolkata)"
    >
      <div className="space-y-6">
        {/* Budget Threshold Alerts (50%, 75%, 90%, 100%) */}
        {alerts.length > 0 && (
          <div className="space-y-2">
            {alerts.map((al) => (
              <div
                key={`${al.period}-${al.threshold_pct}`}
                className={`p-3.5 rounded-xl border text-xs font-semibold flex items-center justify-between gap-3 ${
                  al.threshold_pct >= 100
                    ? 'bg-rose-500/10 border-rose-500/30 text-rose-400'
                    : al.threshold_pct >= 75
                    ? 'bg-amber-500/10 border-amber-500/30 text-amber-400'
                    : 'bg-brand-blue/10 border-brand-blue/30 text-brand-cyan'
                }`}
              >
                <div className="flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 shrink-0" />
                  <span>{al.message}</span>
                </div>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase border border-current/30">
                  {al.threshold_pct}% Threshold
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Top Header: Segmented Daily / Monthly / Yearly Selector + Period Picker */}
        <div className="p-4 rounded-2xl bg-navy-900/80 border border-navy-800/80 backdrop-blur-xl flex flex-wrap items-center justify-between gap-4 shadow-lg">
          <div className="inline-flex p-1 rounded-xl bg-navy-950 border border-navy-800">
            {[
              { id: 'daily', label: 'Daily' },
              { id: 'monthly', label: 'Monthly' },
              { id: 'yearly', label: 'Yearly' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setView(tab.id)}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold transition ${
                  view === tab.id
                    ? 'bg-brand-blue text-white shadow'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 text-xs">
              <Calendar className="w-4 h-4 text-brand-cyan" />
              {view === 'daily' && (
                <input
                  type="date"
                  value={selectedDate}
                  onChange={(e) => setSelectedDate(e.target.value)}
                  className="bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-brand-blue"
                />
              )}
              {view === 'monthly' && (
                <input
                  type="month"
                  value={selectedMonth}
                  onChange={(e) => setSelectedMonth(e.target.value)}
                  className="bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-brand-blue"
                />
              )}
              {view === 'yearly' && (
                <select
                  value={selectedYear}
                  onChange={(e) => setSelectedYear(e.target.value)}
                  className="bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-brand-blue"
                >
                  {[0, 1, 2, 3].map((offset) => {
                    const y = String(Number(todayIST.slice(0, 4)) - offset);
                    return (
                      <option key={y} value={y}>
                        {y}
                      </option>
                    );
                  })}
                </select>
              )}
            </div>

            <span className="text-[10px] font-mono px-2.5 py-1 rounded-full bg-navy-950 border border-navy-800 text-slate-400">
              TZ: {summary?.timezone || 'Asia/Kolkata'}
            </span>

            <button
              type="button"
              onClick={() => {
                fetchSummary();
                fetchHistory();
              }}
              className="p-2 rounded-xl bg-navy-950 border border-navy-800 text-slate-300 hover:border-brand-blue/50 transition"
              title="Refresh usage data"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* 2. USAGE OVERVIEW CARDS */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-5 rounded-2xl bg-navy-900/80 border border-navy-800/80 shadow-xl space-y-1">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
              <span>Total Tokens Used</span>
              <Cpu className="w-4 h-4 text-brand-cyan" />
            </div>
            <div className="text-2xl font-extrabold text-white font-mono">
              {(ov?.total_tokens ?? 0).toLocaleString()}
            </div>
            <div className="text-[11px] text-slate-400 font-mono">
              In: {(ov?.input_tokens ?? 0).toLocaleString()} • Out: {(ov?.output_tokens ?? 0).toLocaleString()}
            </div>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 border border-navy-800/80 shadow-xl space-y-1">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
              <span>Total Requests</span>
              <Zap className="w-4 h-4 text-purple-400" />
            </div>
            <div className="text-2xl font-extrabold text-white font-mono">
              {(ov?.total_requests ?? 0).toLocaleString()}
            </div>
            <div className="text-[11px] text-slate-400 font-mono">
              Cache Hits: {ov?.cache_hits ?? 0} • Failed: {ov?.failed_requests ?? 0}
            </div>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 border border-navy-800/80 shadow-xl space-y-1">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
              <span>Actual LLM Spend</span>
              <Coins className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-2xl font-extrabold text-emerald-400 font-mono">
              {formatINR(ov?.actual_cost_inr ?? 0)}
            </div>
            <div className="text-[11px] text-slate-400">
              Hypothetical Paid Est.: <strong className="text-brand-cyan">{formatINR(ov?.benchmark_cost_inr ?? 0)}</strong>
            </div>
            <div className="text-[11px] text-emerald-400 font-semibold flex items-center gap-1">
              <TrendingDown className="w-3 h-3" />
              Est. Savings: {formatINR(ov?.estimated_savings_inr ?? 0)}
            </div>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 border border-navy-800/80 shadow-xl space-y-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
              <span>Remaining {view} Budget</span>
              <Gauge className="w-4 h-4 text-amber-400" />
            </div>
            <div className="text-2xl font-extrabold text-white font-mono">
              {ov?.remaining_budget_inr != null ? formatINR(ov.remaining_budget_inr) : 'No Limit'}
            </div>
            <div className="w-full bg-navy-950 rounded-full h-2 overflow-hidden border border-navy-800">
              <div
                className={`h-full rounded-full transition-all ${
                  (ov?.usage_percentage ?? 0) >= 100
                    ? 'bg-rose-500'
                    : (ov?.usage_percentage ?? 0) >= 75
                    ? 'bg-amber-500'
                    : 'bg-emerald-500'
                }`}
                style={{ width: `${Math.min(100, ov?.usage_percentage ?? 0)}%` }}
              />
            </div>
            <div className="text-[11px] text-slate-400 font-mono">
              {(ov?.usage_percentage ?? 0).toFixed(1)}% of{' '}
              {ov?.configured_budget_inr != null ? formatINR(ov.configured_budget_inr) : 'unlimited'}
            </div>
          </div>
        </div>

        {/* 3. SCREEN TIME CHART + PERIOD HIGHLIGHTS */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-navy-900/80 border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-white">
                  {view === 'daily'
                    ? `Hour-by-Hour Usage (${period?.selected_period})`
                    : view === 'monthly'
                    ? `Day-by-Day Usage (${period?.selected_period})`
                    : `Month-by-Month Usage (${period?.selected_period})`}
                </h3>
                <p className="text-xs text-slate-400">
                  Persisted request telemetry in Asia/Kolkata timezone
                </p>
              </div>
              <div className="inline-flex p-1 rounded-lg bg-navy-950 border border-navy-800 text-[11px] font-semibold">
                <button
                  type="button"
                  onClick={() => setChartMetric('tokens')}
                  className={`px-2.5 py-1 rounded-md transition ${
                    chartMetric === 'tokens' ? 'bg-brand-blue text-white' : 'text-slate-400'
                  }`}
                >
                  Tokens
                </button>
                <button
                  type="button"
                  onClick={() => setChartMetric('requests')}
                  className={`px-2.5 py-1 rounded-md transition ${
                    chartMetric === 'requests' ? 'bg-brand-blue text-white' : 'text-slate-400'
                  }`}
                >
                  Requests
                </button>
              </div>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={period?.buckets || []} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#1e293b' : '#e2e8f0'} />
                  <XAxis dataKey="label" stroke={isDark ? '#64748b' : '#475569'} fontSize={10} tickLine={false} />
                  <YAxis stroke={isDark ? '#64748b' : '#475569'} fontSize={10} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: isDark ? '#090d16' : '#ffffff',
                      borderColor: isDark ? '#1e293b' : '#cbd5e1',
                      borderRadius: '12px',
                      color: isDark ? '#f8fafc' : '#0f172a',
                      fontSize: '12px',
                    }}
                  />
                  <Bar
                    dataKey={chartMetric}
                    name={chartMetric === 'tokens' ? 'Tokens' : 'Requests'}
                    fill="#38bdf8"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Period Highlights & Daily Prompts or Daily/Monthly History */}
          <div className="bg-navy-900/80 border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Clock className="w-4 h-4 text-brand-cyan" />
              <span>Period Insights</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-xl bg-navy-950/70 border border-navy-800/80">
                <div className="text-[10px] uppercase text-slate-400 font-bold">
                  {view === 'daily' ? 'Peak Hour' : view === 'monthly' ? 'Highest Usage Day' : 'Highest Usage Month'}
                </div>
                <div className="text-sm font-bold text-white mt-0.5">
                  {period?.highlight?.highest_usage_label || 'No activity yet'}
                </div>
                <div className="text-[11px] text-brand-cyan font-mono">
                  {(period?.highlight?.highest_usage_tokens ?? 0).toLocaleString()} tokens
                </div>
              </div>

              <div className="p-3 rounded-xl bg-navy-950/70 border border-navy-800/80">
                <div className="text-[10px] uppercase text-slate-400 font-bold">Most-Used Model</div>
                <div className="text-sm font-bold text-white mt-0.5 truncate">
                  {period?.highlight?.most_used_model || 'None yet'}
                </div>
                <div className="text-[11px] text-emerald-400 font-mono">
                  {period?.highlight?.most_used_model_requests ?? 0} requests
                </div>
              </div>
            </div>

            {view === 'daily' ? (
              <div className="space-y-2">
                <div className="text-[10px] uppercase font-bold text-slate-400">
                  Prompts &amp; Models Today ({period?.daily_prompts?.length || 0})
                </div>
                <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
                  {(period?.daily_prompts || []).length === 0 ? (
                    <p className="text-xs text-slate-500">No requests recorded for this date.</p>
                  ) : (
                    period.daily_prompts.map((item) => (
                      <div key={item.request_id} className="p-2 rounded-lg bg-navy-950/70 border border-navy-800/70 text-[11px]">
                        <div className="font-medium text-slate-200 truncate">{item.prompt_preview}</div>
                        <div className="flex justify-between text-[10px] text-slate-400 font-mono mt-0.5">
                          <span className="text-brand-cyan truncate">{item.model}</span>
                          <span>{item.total_tokens != null ? `${item.total_tokens} tok` : 'FAILED'}</span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            ) : (
              <div className="space-y-2">
                <div className="text-[10px] uppercase font-bold text-slate-400">
                  {view === 'monthly' ? 'Daily History' : 'Monthly History'}
                </div>
                <div className="max-h-40 overflow-y-auto space-y-1 pr-1">
                  {(period?.buckets || [])
                    .filter((b) => b.requests > 0)
                    .map((b) => (
                      <div
                        key={b.key}
                        className="flex items-center justify-between p-2 rounded-lg bg-navy-950/70 border border-navy-800/70 text-[11px] font-mono"
                      >
                        <span className="text-slate-200 font-bold">
                          {view === 'monthly' ? `Day ${b.label}` : b.label}
                        </span>
                        <span className="text-slate-400">{b.requests} req</span>
                        <span className="text-brand-cyan">{b.tokens.toLocaleString()} tok</span>
                      </div>
                    ))}
                  {(period?.buckets || []).every((b) => b.requests === 0) && (
                    <p className="text-xs text-slate-500">No usage recorded in this period.</p>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* 4. MODEL-WISE USAGE & 5. BUDGET LIMITS */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Model-wise Breakdown */}
          <div className="lg:col-span-2 bg-navy-900/80 border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-white">Model-Wise Usage Breakdown</h3>
                <p className="text-xs text-slate-400">Token share, actual INR cost, and hypothetical paid benchmark</p>
              </div>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs font-semibold text-slate-200 focus:outline-none focus:border-brand-blue"
              >
                <option value="highest_usage">Sort: Highest Usage (Tokens)</option>
                <option value="most_requests">Sort: Most Requests</option>
                <option value="highest_cost">Sort: Highest Cost</option>
              </select>
            </div>

            {models.length === 0 ? (
              <div className="py-10 text-center text-xs text-slate-500">
                No model usage recorded for this period.
              </div>
            ) : (
              <div className="space-y-3">
                {models.map((m) => (
                  <div
                    key={`${m.provider}-${m.model}`}
                    className="p-4 rounded-xl bg-navy-950/70 border border-navy-800/80 space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="text-sm font-bold text-white">{m.model}</span>
                        <span className="ml-2 text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-navy-800 text-brand-cyan">
                          {m.provider}
                        </span>
                      </div>
                      <span className="text-xs font-mono font-bold text-brand-cyan">
                        {m.usage_percentage}% of usage
                      </span>
                    </div>

                    <div className="w-full bg-navy-900 rounded-full h-1.5 overflow-hidden border border-navy-800">
                      <div
                        className="bg-gradient-to-r from-brand-blue to-brand-cyan h-full rounded-full"
                        style={{ width: `${Math.min(100, m.usage_percentage)}%` }}
                      />
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px] font-mono text-slate-300 pt-1">
                      <div>
                        <span className="text-slate-500 block text-[9px] uppercase">Requests</span>
                        <strong>{m.requests}</strong>
                      </div>
                      <div>
                        <span className="text-slate-500 block text-[9px] uppercase">Tokens (In / Out / Total)</span>
                        <strong>{m.input_tokens} / {m.output_tokens} / {m.total_tokens}</strong>
                      </div>
                      <div>
                        <span className="text-slate-500 block text-[9px] uppercase">Actual Spend</span>
                        <strong className="text-emerald-400">
                          {m.unknown_cost_requests === m.requests ? 'Unavailable' : formatINR(m.actual_cost_inr)}
                        </strong>
                      </div>
                      <div>
                        <span className="text-slate-500 block text-[9px] uppercase">Paid Est. / Savings</span>
                        <strong className="text-brand-cyan">
                          {formatINR(m.benchmark_cost_inr)} / {formatINR(m.estimated_savings_inr)}
                        </strong>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Budget & Usage Limits Form */}
          <div className="bg-navy-900/80 border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Gauge className="w-4 h-4 text-amber-400" />
              <span>Budget &amp; Usage Limits</span>
            </h3>

            {/* Live progress bars */}
            <div className="space-y-3">
              {[budget?.daily, budget?.monthly, budget?.yearly].filter(Boolean).map((b) => (
                <div key={b.period} className="space-y-1 text-xs">
                  <div className="flex justify-between font-semibold">
                    <span className="capitalize text-slate-200">{b.period} Limit</span>
                    <span className="font-mono text-slate-400">
                      {formatINR(b.consumed_inr)} / {b.configured_limit_inr != null ? formatINR(b.configured_limit_inr) : '∞'}
                    </span>
                  </div>
                  <div className="w-full bg-navy-950 rounded-full h-1.5 overflow-hidden border border-navy-800">
                    <div
                      className={`h-full rounded-full ${
                        b.percentage_used >= 100
                          ? 'bg-rose-500'
                          : b.percentage_used >= 75
                          ? 'bg-amber-500'
                          : 'bg-brand-blue'
                      }`}
                      style={{ width: `${Math.min(100, b.percentage_used)}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-[10px] text-slate-400 font-mono">
                    <span>{b.percentage_used.toFixed(1)}% used</span>
                    <span>
                      Remaining: {b.remaining_inr != null ? formatINR(b.remaining_inr) : 'Unlimited'}
                    </span>
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleSaveLimits} className="space-y-3 pt-2 border-t border-navy-800/80">
              <div className="space-y-1">
                <label className="text-[11px] font-semibold text-slate-300">Daily Limit (₹ INR)</label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={limitsForm.daily_limit_inr}
                  onChange={(e) => setLimitsForm({ ...limitsForm, daily_limit_inr: e.target.value })}
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs font-mono text-white focus:outline-none focus:border-brand-blue"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] font-semibold text-slate-300">Monthly Limit (₹ INR)</label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={limitsForm.monthly_limit_inr}
                  onChange={(e) => setLimitsForm({ ...limitsForm, monthly_limit_inr: e.target.value })}
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs font-mono text-white focus:outline-none focus:border-brand-blue"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] font-semibold text-slate-300">Yearly Limit (₹ INR)</label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={limitsForm.yearly_limit_inr}
                  onChange={(e) => setLimitsForm({ ...limitsForm, yearly_limit_inr: e.target.value })}
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs font-mono text-white focus:outline-none focus:border-brand-blue"
                />
              </div>

              <div className="space-y-1">
                <label className="text-[11px] font-semibold text-slate-300">When Budget Is Exhausted</label>
                <select
                  value={limitsForm.exhaustion_action}
                  onChange={(e) => setLimitsForm({ ...limitsForm, exhaustion_action: e.target.value })}
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-3 py-2 text-xs font-semibold text-slate-200 focus:outline-none focus:border-brand-blue"
                >
                  <option value="warn">Allow requests with warning</option>
                  <option value="block">Block additional requests</option>
                </select>
              </div>

              {limitFeedback && (
                <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-[11px] font-semibold flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  <span>{limitFeedback}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={savingLimits}
                className="w-full py-2.5 rounded-xl bg-brand-blue hover:bg-blue-600 disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-2 transition"
              >
                <Save className="w-3.5 h-3.5" />
                <span>{savingLimits ? 'Saving...' : 'Save Usage Limits'}</span>
              </button>
            </form>
          </div>
        </div>

        {/* 6. DETAILED USAGE HISTORY TABLE */}
        <div className="bg-navy-900/80 border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-bold text-white">Detailed Usage History</h3>
              <p className="text-xs text-slate-400">
                Complete persisted request log ({history.total} total records • Asia/Kolkata)
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search prompts or models..."
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    setHistoryPage(1);
                  }}
                  className="bg-navy-950 border border-navy-800 rounded-xl pl-8 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-brand-blue"
                />
              </div>

              <select
                value={providerFilter}
                onChange={(e) => {
                  setProviderFilter(e.target.value);
                  setHistoryPage(1);
                }}
                className="bg-navy-950 border border-navy-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200"
              >
                <option value="all">All Providers</option>
                <option value="groq">Groq</option>
                <option value="openrouter">OpenRouter</option>
                <option value="gemini">Gemini</option>
                <option value="cloudflare">Cloudflare</option>
                <option value="cache">Cache</option>
              </select>

              <select
                value={complexityFilter}
                onChange={(e) => {
                  setComplexityFilter(e.target.value);
                  setHistoryPage(1);
                }}
                className="bg-navy-950 border border-navy-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200"
              >
                <option value="ALL">All Complexities</option>
                <option value="SIMPLE">SIMPLE</option>
                <option value="MODERATE">MODERATE</option>
                <option value="COMPLEX">COMPLEX</option>
              </select>

              <select
                value={cacheFilter}
                onChange={(e) => {
                  setCacheFilter(e.target.value);
                  setHistoryPage(1);
                }}
                className="bg-navy-950 border border-navy-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200"
              >
                <option value="all">Cache: All</option>
                <option value="hit">Cache HIT</option>
                <option value="miss">Cache MISS</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  setHistoryPage(1);
                }}
                className="bg-navy-950 border border-navy-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200"
              >
                <option value="all">Status: All</option>
                <option value="success">Success / Cached</option>
                <option value="failed">Failed</option>
              </select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-navy-800 text-[10px] uppercase tracking-wider text-slate-400">
                  <th className="py-2.5 px-3">Date &amp; Time (IST)</th>
                  <th className="py-2.5 px-3">Prompt</th>
                  <th className="py-2.5 px-3">Complexity</th>
                  <th className="py-2.5 px-3">Provider / Model</th>
                  <th className="py-2.5 px-3">Tokens (In/Out/Tot)</th>
                  <th className="py-2.5 px-3">Actual Cost</th>
                  <th className="py-2.5 px-3">Benchmark Est.</th>
                  <th className="py-2.5 px-3">Cache</th>
                  <th className="py-2.5 px-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800/60">
                {historyLoading ? (
                  <tr>
                    <td colSpan={9} className="py-8 text-center text-slate-400">
                      Loading usage history...
                    </td>
                  </tr>
                ) : history.items.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="py-8 text-center text-slate-500">
                      No matching usage records found.
                    </td>
                  </tr>
                ) : (
                  history.items.map((row) => (
                    <tr key={row.request_id} className="hover:bg-navy-800/40 transition">
                      <td className="py-2.5 px-3 font-mono text-[11px] text-slate-400 whitespace-nowrap">
                        {row.timestamp_ist}
                      </td>
                      <td className="py-2.5 px-3 max-w-xs truncate text-slate-200" title={row.prompt_preview}>
                        {row.prompt_preview}
                      </td>
                      <td className="py-2.5 px-3">
                        <span className="px-2 py-0.5 rounded bg-purple-500/15 text-purple-400 border border-purple-500/25 text-[10px] font-bold">
                          {row.complexity}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 font-mono text-[11px]">
                        <span className="uppercase text-slate-400">{row.provider}</span>
                        <span className="block text-brand-cyan truncate max-w-[160px]">{row.model}</span>
                      </td>
                      <td className="py-2.5 px-3 font-mono text-[11px] text-slate-300 whitespace-nowrap">
                        {row.total_tokens != null
                          ? `${row.input_tokens ?? 0} / ${row.output_tokens ?? 0} / ${row.total_tokens}`
                          : 'Unavailable'}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-[11px]">
                        {row.actual_cost_inr != null ? (
                          <span className="text-emerald-400 font-bold">{formatINR(row.actual_cost_inr)}</span>
                        ) : (
                          <span className="text-amber-400">Unavailable</span>
                        )}
                      </td>
                      <td className="py-2.5 px-3 font-mono text-[11px] text-brand-cyan">
                        {row.benchmark_cost_inr != null ? formatINR(row.benchmark_cost_inr) : '—'}
                      </td>
                      <td className="py-2.5 px-3">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            row.cache_hit
                              ? 'bg-emerald-500/15 text-emerald-400'
                              : 'bg-navy-800 text-slate-400'
                          }`}
                        >
                          {row.cache_hit ? 'HIT' : 'MISS'}
                        </span>
                      </td>
                      <td className="py-2.5 px-3">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            row.status === 'FAILED'
                              ? 'bg-rose-500/15 text-rose-400'
                              : 'bg-emerald-500/15 text-emerald-400'
                          }`}
                        >
                          {row.status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between pt-2 text-xs text-slate-400">
            <span>
              Page {history.page} of {totalPages}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={historyPage <= 1}
                onClick={() => setHistoryPage((p) => Math.max(1, p - 1))}
                className="px-3 py-1 rounded-lg bg-navy-950 border border-navy-800 disabled:opacity-40 hover:border-brand-blue/50 flex items-center gap-1"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Prev
              </button>
              <button
                type="button"
                disabled={historyPage >= totalPages}
                onClick={() => setHistoryPage((p) => Math.min(totalPages, p + 1))}
                className="px-3 py-1 rounded-lg bg-navy-950 border border-navy-800 disabled:opacity-40 hover:border-brand-blue/50 flex items-center gap-1"
              >
                Next <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
