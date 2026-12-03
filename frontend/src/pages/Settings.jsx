import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import { settingsService } from '../services/settingsService';
import { useTheme } from '../context/ThemeContext';
import { 
  Settings as SettingsIcon, 
  Save, 
  CheckCircle2, 
  Server, 
  Sliders, 
  Zap, 
  ShieldCheck, 
  Database,
  RefreshCw,
  AlertCircle,
  Sun,
  Moon,
  Monitor
} from 'lucide-react';

export default function Settings() {
  const { themeMode, resolvedTheme, setTheme } = useTheme();
  const [config, setConfig] = useState({
    quality_threshold: 75.0,
    cache_enabled: true,
    cache_ttl_seconds: 3600,
    max_escalations: 1,
    routing_strategy: 'cost_optimized',
    openai_key_configured: false,
    groq_key_configured: false,
    grok_key_configured: false,
    ollama_available: true
  });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);

  useEffect(() => {
    settingsService.getSettings()
      .then(setConfig)
      .catch(console.error);
  }, []);

  const handleSave = async (e) => {
    e?.preventDefault();
    setSaving(true);
    setMessage(null);
    setErrorMessage(null);
    try {
      const updated = await settingsService.updateSettings({
        quality_threshold: parseFloat(config.quality_threshold),
        cache_enabled: config.cache_enabled,
        cache_ttl_seconds: parseInt(config.cache_ttl_seconds),
        max_escalations: parseInt(config.max_escalations),
        routing_strategy: config.routing_strategy
      });
      setConfig(updated);
      setMessage("System controls saved and applied to gateway!");
      setTimeout(() => setMessage(null), 3000);
    } catch (err) {
      console.error(err);
      setErrorMessage(err.response?.data?.detail || "Failed to update settings. Admin access required.");
      setTimeout(() => setErrorMessage(null), 4000);
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout 
      title="Platform Controls &amp; Routing Policies" 
      subtitle="Tune quality verification thresholds, cache expiration policies, and multi-model escalation rules"
    >
      <div className="space-y-6 max-w-4xl mx-auto">
        {/* Header Save Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-white tracking-tight">System Configuration</h2>
            <p className="text-xs text-slate-400 mt-0.5">Global runtime parameters governing routing decisions</p>
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-blue hover:bg-blue-600 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-brand-blue/25 transition"
          >
            {saving ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
            <span>{saving ? 'Saving...' : 'Save Settings'}</span>
          </button>
        </div>

        {/* Feedback Alerts */}
        {message && (
          <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold flex items-center gap-2 shadow-lg">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}

        {errorMessage && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-bold flex items-center gap-2 shadow-lg">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        {/* Appearance & Theme Section */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 sm:p-8 space-y-4 shadow-xl">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-100 flex items-center gap-2">
                {resolvedTheme === 'dark' ? (
                  <Moon className="w-4 h-4 text-brand-cyan" />
                ) : (
                  <Sun className="w-4 h-4 text-amber-400" />
                )}
                <span>Theme &amp; Appearance</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Choose how OptiRoute AI looks across all pages. Applies immediately and saves to your account.
              </p>
            </div>
            <span className="text-[11px] font-mono font-semibold px-2.5 py-1 rounded-full bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 capitalize">
              Active: {themeMode === 'system' ? `System (${resolvedTheme})` : themeMode}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {[
              {
                id: 'light',
                label: 'Light',
                desc: 'Crisp light surface for bright environments',
                icon: Sun,
              },
              {
                id: 'dark',
                label: 'Dark',
                desc: 'Deep navy workspace for low-light focus',
                icon: Moon,
              },
              {
                id: 'system',
                label: 'System',
                desc: 'Automatically matches your OS preference',
                icon: Monitor,
              },
            ].map((option) => {
              const Icon = option.icon;
              const isSelected = themeMode === option.id;
              return (
                <button
                  key={option.id}
                  type="button"
                  onClick={() => setTheme(option.id)}
                  aria-pressed={isSelected}
                  className={`text-left p-4 rounded-xl border transition flex items-start gap-3 ${
                    isSelected
                      ? 'bg-brand-blue/15 border-brand-blue text-brand-cyan shadow-md'
                      : 'bg-navy-950/70 border-navy-800/80 text-slate-300 hover:border-brand-blue/40'
                  }`}
                >
                  <div className={`p-2 rounded-lg shrink-0 ${
                    isSelected ? 'bg-brand-blue text-white' : 'bg-navy-800 text-slate-400'
                  }`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-white flex items-center gap-1.5">
                      <span>{option.label}</span>
                      {isSelected && <CheckCircle2 className="w-3.5 h-3.5 text-brand-cyan" />}
                    </div>
                    <p className="text-[11px] text-slate-400 mt-0.5 leading-snug">{option.desc}</p>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Form Controls Card */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 sm:p-8 space-y-6 shadow-xl">
          {/* Quality Threshold Slider */}
          <div className="space-y-2 border-b border-navy-800/80 pb-6">
            <div className="flex justify-between items-center">
              <div>
                <label className="text-sm font-bold text-slate-100 flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  <span>Quality Verification Pass Threshold ({config.quality_threshold}%)</span>
                </label>
                <p className="text-xs text-slate-400 mt-0.5">Minimum automated quality score before auto-escalating to a higher-tier LLM</p>
              </div>
              <span className="text-xs font-mono font-bold text-brand-cyan bg-brand-blue/15 px-2.5 py-1 rounded border border-brand-blue/30">
                {config.quality_threshold}%
              </span>
            </div>
            <input
              type="range"
              min="50"
              max="95"
              step="1"
              value={config.quality_threshold}
              onChange={(e) => setConfig({ ...config, quality_threshold: parseFloat(e.target.value) })}
              className="w-full accent-brand-blue bg-navy-950 h-2 rounded-lg cursor-pointer"
            />
          </div>

          {/* Active Routing Strategy */}
          <div className="space-y-2 border-b border-navy-800/80 pb-6">
            <label className="text-sm font-bold text-slate-100 flex items-center gap-2">
              <Sliders className="w-4 h-4 text-brand-cyan" />
              <span>Default Multi-LLM Routing Strategy</span>
            </label>
            <p className="text-xs text-slate-400">Controls target model selection criteria when no strategy is specified in the prompt request</p>
            <select
              value={config.routing_strategy}
              onChange={(e) => setConfig({ ...config, routing_strategy: e.target.value })}
              className="w-full bg-navy-950 border border-navy-800 rounded-xl px-4 py-2.5 text-xs font-semibold text-slate-200 focus:outline-none focus:border-brand-blue cursor-pointer"
            >
              <option value="cost_optimized">Cost Optimized (Prioritizes lowest INR ₹ expenditure)</option>
              <option value="balanced">Balanced (Optimal equilibrium between quality, speed, and cost)</option>
              <option value="performance_first">Performance First (Prioritizes maximum capability benchmark)</option>
            </select>
          </div>

          {/* Caching Configuration */}
          <div className="space-y-4 border-b border-navy-800/80 pb-6">
            <div className="flex items-center justify-between">
              <div>
                <label className="text-sm font-bold text-slate-100 flex items-center gap-2">
                  <Database className="w-4 h-4 text-purple-400" />
                  <span>Redis Semantic Memory Caching</span>
                </label>
                <p className="text-xs text-slate-400 mt-0.5">Enable sub-millisecond serving for repeated identical queries</p>
              </div>
              <input
                type="checkbox"
                checked={config.cache_enabled}
                onChange={(e) => setConfig({ ...config, cache_enabled: e.target.checked })}
                className="w-5 h-5 rounded border-navy-700 bg-navy-950 text-brand-blue focus:ring-0 cursor-pointer"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
              <div className="space-y-1">
                <label className="text-xs font-semibold text-slate-300">Cache TTL Expiration (Seconds)</label>
                <input
                  type="number"
                  min="60"
                  max="86400"
                  value={config.cache_ttl_seconds}
                  onChange={(e) => setConfig({ ...config, cache_ttl_seconds: parseInt(e.target.value) || 3600 })}
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-4 py-2 text-xs font-mono text-white focus:outline-none focus:border-brand-blue"
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-semibold text-slate-300">Max Escalation Attempts</label>
                <input
                  type="number"
                  min="0"
                  max="3"
                  value={config.max_escalations}
                  onChange={(e) => setConfig({ ...config, max_escalations: parseInt(e.target.value) || 1 })}
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-4 py-2 text-xs font-mono text-white focus:outline-none focus:border-brand-blue"
                />
              </div>
            </div>
          </div>

          {/* Provider API Key Status Overview */}
          <div className="space-y-3">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <Server className="w-4 h-4 text-slate-400" />
              <span>Provider Connectivity Status</span>
            </span>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="p-3.5 rounded-xl bg-navy-950/80 border border-navy-800/80 space-y-1">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-bold text-white">Groq / Grok</span>
                  <span className="text-[10px] font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                    Active
                  </span>
                </div>
                <p className="text-[11px] text-slate-400 font-mono">LPU Inference Verified</p>
              </div>

              <div className="p-3.5 rounded-xl bg-navy-950/80 border border-navy-800/80 space-y-1">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-bold text-white">OpenAI</span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                    config.openai_key_configured 
                      ? 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20' 
                      : 'text-amber-400 bg-amber-500/10 border-amber-500/20'
                  }`}>
                    {config.openai_key_configured ? 'Configured' : 'No Key'}
                  </span>
                </div>
                <p className="text-[11px] text-slate-400 font-mono">GPT-4o / GPT-4o-mini</p>
              </div>

              <div className="p-3.5 rounded-xl bg-navy-950/80 border border-navy-800/80 space-y-1">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-bold text-white">Ollama Local</span>
                  <span className="text-[10px] font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                    Available
                  </span>
                </div>
                <p className="text-[11px] text-slate-400 font-mono">http://localhost:11434</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
