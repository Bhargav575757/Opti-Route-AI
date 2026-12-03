import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import { cacheService } from '../services/cacheService';
import { 
  Database, 
  Trash2, 
  Zap, 
  RefreshCw, 
  Clock, 
  Search, 
  Copy, 
  Check, 
  AlertTriangle,
  Layers,
  ShieldCheck
} from 'lucide-react';

export default function CacheMemory() {
  const [stats, setStats] = useState(null);
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [copiedKey, setCopiedKey] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [showClearModal, setShowClearModal] = useState(false);
  const [notification, setNotification] = useState(null);

  const fetchCacheInfo = async () => {
    setLoading(true);
    try {
      const [sData, eData] = await Promise.all([
        cacheService.getStats(),
        cacheService.getEntries(100)
      ]);
      setStats(sData);
      setEntries(eData);
    } catch (err) {
      console.error("Cache fetch error:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCacheInfo();
  }, []);

  const handleCopyKey = (key) => {
    navigator.clipboard.writeText(key);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const handleDeleteKey = async (key) => {
    try {
      await cacheService.deleteKey(key);
      setEntries(prev => prev.filter(e => e.cache_key !== key));
      setNotification({ type: 'success', text: `Key successfully evicted from cache.` });
      setTimeout(() => setNotification(null), 3000);
    } catch (err) {
      setNotification({ 
        type: 'error', 
        text: err.response?.data?.detail || "Eviction failed. Admin access required." 
      });
      setTimeout(() => setNotification(null), 4000);
    }
  };

  const handleClearCache = async () => {
    setIsDeleting(true);
    try {
      await cacheService.clearCache();
      setShowClearModal(false);
      setEntries([]);
      setNotification({ type: 'success', text: "Scoped OptiRoute Redis cache memory cleared." });
      fetchCacheInfo();
      setTimeout(() => setNotification(null), 3000);
    } catch (err) {
      setNotification({ 
        type: 'error', 
        text: err.response?.data?.detail || "Clear cache failed. Admin role required." 
      });
      setShowClearModal(false);
      setTimeout(() => setNotification(null), 4000);
    } finally {
      setIsDeleting(false);
    }
  };

  const filteredEntries = entries.filter((e) => {
    if (!searchQuery) return true;
    const query = searchQuery.toLowerCase();
    return (
      (e.cache_key && e.cache_key.toLowerCase().includes(query)) ||
      (e.prompt && e.prompt.toLowerCase().includes(query)) ||
      (e.model && e.model.toLowerCase().includes(query))
    );
  });

  return (
    <DashboardLayout 
      title="Redis Cache Memory & Semantic Store" 
      subtitle="Manage normalized SHA-256 prompt hash entries to serve repeat queries with 0ms latency and ₹0 cost"
    >
      <div className="space-y-6 max-w-6xl mx-auto">
        {/* Notification Toast */}
        {notification && (
          <div className={`p-4 rounded-xl text-xs font-semibold flex items-center gap-2 shadow-lg transition-all ${
            notification.type === 'success' 
              ? 'bg-emerald-500/15 border border-emerald-500/30 text-emerald-400' 
              : 'bg-rose-500/15 border border-rose-500/30 text-rose-400'
          }`}>
            <span className="w-1.5 h-1.5 rounded-full bg-current animate-ping" />
            <span>{notification.text}</span>
          </div>
        )}

        {/* Header Action Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-white tracking-tight">Redis Cache Memory</h2>
            <p className="text-xs text-slate-400 mt-0.5">High-speed key-value cache synchronized with SQL database persistence</p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={fetchCacheInfo}
              disabled={loading}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-800 text-xs font-semibold text-slate-300 transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh</span>
            </button>

            <button
              onClick={() => setShowClearModal(true)}
              className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-rose-400 text-xs font-bold transition shadow-sm"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Flush Cache</span>
            </button>
          </div>
        </div>

        {/* 4 Cache Stats Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Cache Engine</span>
            <h3 className="text-xl font-extrabold text-brand-cyan uppercase tracking-tight">
              {stats?.type || 'In-Memory / Redis'}
            </h3>
            <p className="text-xs text-slate-400">Scoped key prefix: optiroute:*</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Active Keys</span>
            <h3 className="text-xl font-extrabold text-white font-mono tracking-tight">
              {stats?.total_keys || entries.length}
            </h3>
            <p className="text-xs text-slate-400">Persisted in database</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Hit Latency</span>
            <h3 className="text-xl font-extrabold text-emerald-400 font-mono tracking-tight">
              ~4.8ms
            </h3>
            <p className="text-xs text-slate-400">Zero model compute latency</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Cost Per Hit</span>
            <h3 className="text-xl font-extrabold text-emerald-400 font-mono tracking-tight">
              ₹0.0000
            </h3>
            <p className="text-xs text-slate-400">100% token savings on hit</p>
          </div>
        </div>

        {/* Cache Entries Table Card */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-800/60 pb-4">
            <div>
              <h3 className="text-base font-bold text-white tracking-tight">Cached Prompt Store</h3>
              <p className="text-xs text-slate-400 mt-0.5">SHA-256 normalized prompt entries available for instant serving</p>
            </div>

            <div className="relative w-64">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search prompt or key..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-navy-950 border border-navy-800 rounded-xl pl-8 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-brand-blue"
              />
            </div>
          </div>

          {/* Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse min-w-[750px]">
              <thead>
                <tr className="border-b border-navy-800/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider">
                  <th className="py-2.5 px-3">Cache Key Hash</th>
                  <th className="py-2.5 px-3">Prompt Content</th>
                  <th className="py-2.5 px-3">Model</th>
                  <th className="py-2.5 px-3">Hit Count</th>
                  <th className="py-2.5 px-3">Created / Accessed</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800/50 text-slate-300 font-medium">
                {filteredEntries.length === 0 ? (
                  <tr>
                    <td colSpan="6" className="py-10 text-center text-slate-500">
                      No cache entries match your filter.
                    </td>
                  </tr>
                ) : (
                  filteredEntries.map((entry) => (
                    <tr key={entry.id || entry.cache_key} className="hover:bg-navy-850/50 transition">
                      {/* Key */}
                      <td className="py-3 px-3 font-mono text-[11px] text-slate-400">
                        <div className="flex items-center gap-1.5">
                          <span className="truncate max-w-[130px]">{entry.cache_key}</span>
                          <button
                            type="button"
                            onClick={() => handleCopyKey(entry.cache_key)}
                            className="p-1 rounded hover:bg-navy-800 text-slate-400 hover:text-white transition"
                            title="Copy key"
                          >
                            {copiedKey === entry.cache_key ? (
                              <Check className="w-3 h-3 text-emerald-400" />
                            ) : (
                              <Copy className="w-3 h-3" />
                            )}
                          </button>
                        </div>
                      </td>

                      {/* Prompt */}
                      <td className="py-3 px-3 max-w-[240px] truncate text-slate-200 font-mono text-[11px]">
                        {entry.prompt || 'Cached Query'}
                      </td>

                      {/* Model */}
                      <td className="py-3 px-3 font-mono font-bold text-brand-cyan">
                        {entry.model || 'multi-model'}
                      </td>

                      {/* Hit Count */}
                      <td className="py-3 px-3 font-mono">
                        <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-bold">
                          {entry.hit_count || 1} hits
                        </span>
                      </td>

                      {/* Timestamp */}
                      <td className="py-3 px-3 text-slate-400 font-mono text-[10px]">
                        {entry.created_at ? new Date(entry.created_at).toLocaleString() : 'Recent'}
                      </td>

                      {/* Action */}
                      <td className="py-3 px-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleDeleteKey(entry.cache_key)}
                          className="px-2.5 py-1 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/25 text-[10px] font-bold transition inline-flex items-center gap-1"
                        >
                          <Trash2 className="w-3 h-3" />
                          <span>Evict</span>
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Clear Cache Confirmation Modal */}
        {showClearModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
            <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 max-w-md w-full space-y-4 shadow-2xl">
              <div className="flex items-center gap-3 text-rose-400">
                <AlertTriangle className="w-6 h-6 shrink-0" />
                <h3 className="text-base font-bold text-white">Flush Redis Cache Store?</h3>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                This will delete all scoped keys matching <code className="text-brand-cyan font-mono">optiroute:*</code> and remove persisted records from the cache table. Subsequent requests will execute directly against the LLM providers.
              </p>
              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowClearModal(false)}
                  className="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-slate-300 font-bold text-xs transition"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={isDeleting}
                  onClick={handleClearCache}
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-bold text-xs transition flex items-center gap-1.5 shadow-md shadow-rose-600/30"
                >
                  {isDeleting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Trash2 className="w-3.5 h-3.5" />}
                  <span>{isDeleting ? 'Flushing...' : 'Yes, Flush Scoped Cache'}</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
