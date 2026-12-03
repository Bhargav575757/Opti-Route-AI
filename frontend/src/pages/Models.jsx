import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import DashboardLayout from '../components/layout/DashboardLayout';
import { modelService } from '../services/modelService';
import { 
  Cpu, 
  CheckCircle2, 
  XCircle, 
  Clock, 
  Zap, 
  Search, 
  Filter, 
  Sparkles, 
  Server,
  Layers,
  ArrowRight
} from 'lucide-react';

export default function Models() {
  const navigate = useNavigate();
  const [models, setModels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedProvider, setSelectedProvider] = useState('ALL');
  const [selectedTier, setSelectedTier] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [togglingId, setTogglingId] = useState(null);

  const fetchModels = async () => {
    try {
      const data = await modelService.getModels();
      setModels(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchModels();
  }, []);

  const handleToggle = async (id, currentStatus) => {
    setTogglingId(id);
    try {
      await modelService.toggleModel(id, !currentStatus);
      setModels(models.map(m => m.id === id ? { ...m, is_active: !currentStatus } : m));
    } catch (e) {
      console.error("Toggle error:", e);
    } finally {
      setTogglingId(null);
    }
  };

  // Provider Health summary cards
  const providers = [
    { name: 'Groq Cloud', status: 'Healthy', latency: '220ms', available: true, modelCount: models.filter(m => m.provider === 'groq').length },
    { name: 'OpenAI Cloud', status: 'Configured', latency: '350ms', available: true, modelCount: models.filter(m => m.provider === 'openai').length },
    { name: 'Ollama Local', status: 'Available', latency: '650ms', available: true, modelCount: models.filter(m => m.provider === 'ollama').length },
    { name: 'Mock Engine', status: 'Active (Fallback)', latency: '150ms', available: true, modelCount: models.filter(m => m.provider === 'mock').length },
  ];

  const filteredModels = models.filter((m) => {
    const matchesProvider = selectedProvider === 'ALL' || m.provider.toLowerCase() === selectedProvider.toLowerCase();
    const matchesTier = selectedTier === 'ALL' || m.tier.toUpperCase() === selectedTier.toUpperCase();
    const matchesSearch = !searchQuery || 
      m.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
      m.display_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.provider.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesProvider && matchesTier && matchesSearch;
  });

  return (
    <DashboardLayout 
      title="LLM Provider Registry & Models Catalog" 
      subtitle="Configure model benchmarks, token pricing, and live availability status across active AI backends"
    >
      <div className="space-y-6">
        {/* Provider Health Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {providers.map((p) => (
            <div key={p.name} className="p-4 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-white flex items-center gap-2">
                  <Server className="w-3.5 h-3.5 text-brand-cyan" />
                  {p.name}
                </span>
                <span className="flex items-center gap-1 text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-full">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  {p.status}
                </span>
              </div>
              <div className="flex items-center justify-between text-xs text-slate-400 font-mono pt-1">
                <span>{p.modelCount} Models Registered</span>
                <span className="text-slate-300">~{p.latency}</span>
              </div>
            </div>
          ))}
        </div>

        {/* Filters & Search Header */}
        <div className="p-4 rounded-2xl bg-navy-900/80 border border-navy-800/80 backdrop-blur-xl flex flex-wrap items-center justify-between gap-4 shadow-lg">
          {/* Provider Filter Tabs */}
          <div className="flex flex-wrap items-center gap-2">
            {['ALL', 'groq', 'openai', 'ollama', 'mock'].map((prov) => (
              <button
                key={prov}
                type="button"
                onClick={() => setSelectedProvider(prov)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition uppercase ${
                  selectedProvider === prov
                    ? 'bg-brand-blue text-white shadow-md shadow-brand-blue/20'
                    : 'bg-navy-950/80 text-slate-400 hover:text-white hover:bg-navy-800/80 border border-navy-800'
                }`}
              >
                {prov}
              </button>
            ))}
          </div>

          {/* Tier & Search Bar */}
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedTier}
              onChange={(e) => setSelectedTier(e.target.value)}
              className="bg-navy-950 border border-navy-800 rounded-xl px-3 py-1.5 text-xs font-semibold text-slate-200 focus:outline-none focus:border-brand-blue cursor-pointer"
            >
              <option value="ALL">All Tiers</option>
              <option value="SIMPLE">Simple Tier</option>
              <option value="MODERATE">Moderate Tier</option>
              <option value="COMPLEX">Complex Tier</option>
            </select>

            <div className="relative w-48 sm:w-64">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search models..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-navy-950 border border-navy-800 rounded-xl pl-8 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-brand-blue"
              />
            </div>
          </div>
        </div>

        {/* Model Catalog Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredModels.map((model) => {
            const isToggling = togglingId === model.id;
            return (
              <div 
                key={model.id} 
                className={`group relative bg-navy-900/85 backdrop-blur-xl border rounded-2xl p-5 space-y-4 transition-all duration-200 shadow-xl ${
                  model.is_active 
                    ? 'border-navy-800/80 hover:border-navy-700' 
                    : 'border-navy-800/40 opacity-70 bg-navy-950/60'
                }`}
              >
                {/* Header & Toggle */}
                <div className="flex items-start justify-between gap-2 border-b border-navy-800/60 pb-3.5">
                  <div className="min-w-0">
                    <h3 className="font-bold text-sm text-white truncate flex items-center gap-1.5">
                      <Cpu className="w-4 h-4 text-brand-cyan shrink-0" />
                      <span>{model.display_name}</span>
                    </h3>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-[10px] font-mono text-slate-400 capitalize">
                        {model.provider} provider
                      </span>
                      <span className={`px-2 py-0.2 rounded text-[9px] font-bold uppercase ${
                        model.tier === 'COMPLEX' 
                          ? 'bg-purple-500/15 text-purple-400 border border-purple-500/25'
                          : model.tier === 'MODERATE'
                          ? 'bg-brand-blue/15 text-brand-cyan border border-brand-blue/25'
                          : 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/25'
                      }`}>
                        {model.tier}
                      </span>
                    </div>
                  </div>

                  {/* Toggle Switch */}
                  <button
                    type="button"
                    disabled={isToggling}
                    onClick={() => handleToggle(model.id, model.is_active)}
                    className={`shrink-0 px-2.5 py-1 rounded-lg text-[10px] font-extrabold border transition flex items-center gap-1 shadow-sm ${
                      model.is_active 
                        ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30 hover:bg-emerald-500/25' 
                        : 'bg-slate-800 text-slate-500 border-slate-700 hover:bg-slate-700'
                    }`}
                  >
                    {isToggling ? (
                      <span className="animate-pulse">Updating...</span>
                    ) : model.is_active ? (
                      <>
                        <CheckCircle2 className="w-3 h-3 text-emerald-400" /> ACTIVE
                      </>
                    ) : (
                      <>
                        <XCircle className="w-3 h-3 text-slate-500" /> DISABLED
                      </>
                    )}
                  </button>
                </div>

                {/* Capability Bar */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-[11px] font-semibold">
                    <span className="text-slate-400">Capability Benchmark</span>
                    <span className="text-emerald-400 font-mono">{model.capability_score}%</span>
                  </div>
                  <div className="w-full bg-navy-950 rounded-full h-1.5 overflow-hidden border border-navy-800">
                    <div 
                      className="bg-gradient-to-r from-brand-blue to-emerald-400 h-full rounded-full transition-all duration-500"
                      style={{ width: `${model.capability_score}%` }}
                    />
                  </div>
                </div>

                {/* Pricing & Latency Matrix */}
                <div className="grid grid-cols-2 gap-2 bg-navy-950/80 rounded-xl p-3 text-xs font-mono border border-navy-800/60">
                  <div>
                    <span className="text-slate-500 block text-[9px] uppercase">Input / 1k (₹)</span>
                    <span className="text-slate-200 font-bold">₹{((model.cost_per_1k_input || 0) * 83.50).toFixed(4)}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[9px] uppercase">Output / 1k (₹)</span>
                    <span className="text-slate-200 font-bold">₹{((model.cost_per_1k_output || 0) * 83.50).toFixed(4)}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[9px] uppercase">Est. Latency</span>
                    <span className="text-brand-cyan font-bold">{Math.round(model.avg_latency_ms)}ms</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[9px] uppercase">Model Name</span>
                    <span className="text-slate-400 truncate block text-[10px]">{model.name}</span>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    navigate(
                      `/playground?model=${encodeURIComponent(model.name)}&source=${encodeURIComponent('AI Test')}`
                    )
                  }
                  className="w-full py-2 px-3 rounded-xl bg-brand-blue/15 hover:bg-brand-blue hover:text-white text-brand-cyan border border-brand-blue/30 text-xs font-bold transition flex items-center justify-center gap-1.5"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Test Model in Playground</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </DashboardLayout>
  );
}
