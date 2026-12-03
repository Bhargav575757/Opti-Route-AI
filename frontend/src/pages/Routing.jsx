import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import DashboardLayout from '../components/layout/DashboardLayout';
import { promptService } from '../services/promptService';
import { 
  GitFork, 
  Cpu, 
  Zap, 
  Sparkles, 
  Clock, 
  CheckCircle2, 
  Layers,
  ArrowRight,
  TrendingDown,
  Info
} from 'lucide-react';

export default function Routing() {
  const navigate = useNavigate();
  const [testPrompt, setTestPrompt] = useState('Write an optimized Python function to find all connected components in an undirected graph with BFS.');
  const [strategy, setStrategy] = useState('cost_optimized');
  const [routingResult, setRoutingResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleTestRouting = async (e) => {
    e?.preventDefault();
    if (!testPrompt.trim() || loading) return;
    setLoading(true);
    const clientRequestKey = `eval-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    try {
      const res = await promptService.testRouting(testPrompt.trim(), {
        strategy,
        save_to_history: true,
        source: 'Model Evaluation',
        client_request_key: clientRequestKey,
      });
      setRoutingResult(res);
    } catch (err) {
      console.error("Routing test error:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout 
      title="Intelligent Model Routing Engine" 
      subtitle="Dynamic NLP prompt complexity classification, strategy policies, and real-time model dispatch simulation"
    >
      <div className="space-y-8 max-w-6xl mx-auto">
        {/* Tier Matrix Header Cards */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-6">
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <GitFork className="w-5 h-5 text-brand-cyan" />
              <span>Complexity Tier Assignment Matrix</span>
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              OptiRoute AI evaluates prompt length, token density, syntactic markers, instruction keywords, code presence, and reasoning depth to assign optimal target LLMs.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {/* SIMPLE Tier */}
            <div className="bg-navy-950/80 border border-emerald-500/25 rounded-2xl p-5 space-y-3 relative overflow-hidden group hover:border-emerald-500/50 transition">
              <div className="flex items-center justify-between">
                <span className="px-2.5 py-1 text-[11px] font-bold rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/25">
                  SIMPLE TIER
                </span>
                <span className="text-xs font-mono font-bold text-emerald-400">~₹0.008 / 1k</span>
              </div>
              <h3 className="font-bold text-slate-100 text-sm">Fast / Ultra-Low-Cost Models</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Targeted for short definitions, factual Q&amp;A, basic language translation, and greeting prompts.
              </p>
              <div className="pt-3 border-t border-navy-800/80 text-xs font-mono text-slate-300 space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-400">Primary Model:</span>
                  <span className="text-brand-cyan font-bold">openai/gpt-oss-20b</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Avg Latency:</span>
                  <span className="text-slate-200">~220ms</span>
                </div>
              </div>
            </div>

            {/* MODERATE Tier */}
            <div className="bg-navy-950/80 border border-brand-blue/30 rounded-2xl p-5 space-y-3 relative overflow-hidden group hover:border-brand-blue/60 transition">
              <div className="flex items-center justify-between">
                <span className="px-2.5 py-1 text-[11px] font-bold rounded-lg bg-brand-blue/15 text-brand-cyan border border-brand-blue/30">
                  MODERATE TIER
                </span>
                <span className="text-xs font-mono font-bold text-brand-cyan">~₹0.042 / 1k</span>
              </div>
              <h3 className="font-bold text-slate-100 text-sm">Balanced Quality &amp; Speed</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Targeted for document summarization, standard code generation, formatting, and intermediate analysis.
              </p>
              <div className="pt-3 border-t border-navy-800/80 text-xs font-mono text-slate-300 space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-400">Primary Model:</span>
                  <span className="text-brand-cyan font-bold">qwen/qwen3.8-27b</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Avg Latency:</span>
                  <span className="text-slate-200">~400ms</span>
                </div>
              </div>
            </div>

            {/* COMPLEX Tier */}
            <div className="bg-navy-950/80 border border-purple-500/25 rounded-2xl p-5 space-y-3 relative overflow-hidden group hover:border-purple-500/50 transition">
              <div className="flex items-center justify-between">
                <span className="px-2.5 py-1 text-[11px] font-bold rounded-lg bg-purple-500/10 text-purple-400 border border-purple-500/25">
                  COMPLEX TIER
                </span>
                <span className="text-xs font-mono font-bold text-purple-400">~₹0.083 / 1k</span>
              </div>
              <h3 className="font-bold text-slate-100 text-sm">High-Capability Flagship</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Targeted for multi-step logical reasoning, math proofs, system architecture design, and complex debugging.
              </p>
              <div className="pt-3 border-t border-navy-800/80 text-xs font-mono text-slate-300 space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-400">Primary Model:</span>
                  <span className="text-brand-cyan font-bold">openai/gpt-oss-120b</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Avg Latency:</span>
                  <span className="text-slate-200">~750ms</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Live Router Simulation Tool */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl space-y-6">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-brand-cyan" />
              <span>Real-Time Router Decision Simulation</span>
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Simulate prompt complexity classification, strategy evaluation, and candidate model selection in real time without executing LLM generation.
            </p>
          </div>

          <form onSubmit={handleTestRouting} className="space-y-4">
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="relative flex-1">
                <textarea
                  rows="2"
                  value={testPrompt}
                  onChange={(e) => setTestPrompt(e.target.value)}
                  placeholder="Enter a prompt to simulate routing classification..."
                  className="w-full bg-navy-950 border border-navy-800 rounded-xl px-4 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-brand-blue resize-none leading-relaxed"
                />
              </div>

              <div className="flex sm:flex-col justify-end gap-2 shrink-0">
                <select
                  value={strategy}
                  onChange={(e) => setStrategy(e.target.value)}
                  className="bg-navy-950 border border-navy-800 rounded-xl px-3 py-2 text-xs font-semibold text-slate-200 focus:outline-none focus:border-brand-blue cursor-pointer"
                >
                  <option value="cost_optimized">Cost Optimized</option>
                  <option value="balanced">Balanced</option>
                  <option value="performance_first">Performance First</option>
                </select>
                <button
                  type="submit"
                  disabled={loading || !testPrompt.trim()}
                  className="px-6 py-2.5 rounded-xl bg-brand-blue hover:bg-blue-600 disabled:opacity-40 text-white font-bold text-xs shadow-md shadow-brand-blue/25 transition flex items-center justify-center gap-1.5"
                >
                  {loading ? (
                    <>
                      <Zap className="w-3.5 h-3.5 animate-spin" />
                      <span>Evaluating...</span>
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>Simulate Route</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          </form>

          {/* Simulation Output Card */}
          {routingResult && (
            <div className="p-6 rounded-2xl bg-navy-950/90 border border-navy-800/90 space-y-5 shadow-inner">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-800/80 pb-4">
                <div className="flex items-center gap-3">
                  <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Classified Complexity:</span>
                  <span className="px-3 py-1 text-xs font-extrabold rounded-lg bg-brand-blue/15 text-brand-cyan border border-brand-blue/30">
                    {routingResult.complexity} ({Math.round(routingResult.confidence * 100)}% Confidence)
                  </span>
                </div>

                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-400">Target Provider:</span>
                  <span className="px-2.5 py-0.5 rounded text-xs font-mono font-bold uppercase bg-navy-800 text-white border border-navy-700">
                    {routingResult.provider}
                  </span>
                </div>
              </div>

              {/* Metrics Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono">
                <div className="p-3 rounded-xl bg-navy-900/60 border border-navy-800/60">
                  <span className="text-[10px] text-slate-500 uppercase block">Selected Target Model</span>
                  <span className="text-sm font-bold text-brand-cyan mt-0.5 block truncate">
                    {routingResult.selected_model}
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-navy-900/60 border border-navy-800/60">
                  <span className="text-[10px] text-slate-500 uppercase block">Est. Cost (INR ₹)</span>
                  <span className="text-sm font-bold text-emerald-400 mt-0.5 block">
                    ₹{((routingResult.estimated_cost * 83.50) || 0.025).toFixed(4)} / 1k
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-navy-900/60 border border-navy-800/60">
                  <span className="text-[10px] text-slate-500 uppercase block">Est. Latency</span>
                  <span className="text-sm font-bold text-slate-200 mt-0.5 block">
                    {routingResult.expected_latency_ms}ms
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-navy-900/60 border border-navy-800/60">
                  <span className="text-[10px] text-slate-500 uppercase block">Capability Score</span>
                  <span className="text-sm font-bold text-purple-400 mt-0.5 block">
                    {routingResult.capability_match}% Match
                  </span>
                </div>
              </div>

              {/* Rationale Callout */}
              <div className="p-4 rounded-xl bg-navy-900/80 border border-navy-800/80 space-y-1.5">
                <span className="text-[10px] font-extrabold uppercase tracking-wider text-brand-cyan flex items-center gap-1.5">
                  <Info className="w-3.5 h-3.5" />
                  Routing Decision Explanation:
                </span>
                <p className="text-xs text-slate-200 leading-relaxed font-sans">
                  {routingResult.reasoning}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <span className="text-[11px] text-slate-400">
                  {routingResult.session_id
                    ? 'Saved to Playground History as Model Evaluation.'
                    : 'Sign in to automatically save evaluations to Playground history.'}
                </span>
                <div className="flex items-center gap-2">
                  {routingResult.session_id && (
                    <button
                      type="button"
                      onClick={() => navigate(`/playground?session=${encodeURIComponent(routingResult.session_id)}`)}
                      className="px-3.5 py-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 border border-navy-700 text-xs font-semibold text-brand-cyan transition flex items-center gap-1.5"
                    >
                      <span>Open in Playground</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() =>
                      navigate(
                        `/playground?prompt=${encodeURIComponent(testPrompt.trim())}&model=${encodeURIComponent(routingResult.selected_model)}&source=${encodeURIComponent('AI Test')}`
                      )
                    }
                    className="px-3.5 py-1.5 rounded-lg bg-brand-blue hover:bg-blue-600 text-white text-xs font-bold transition flex items-center gap-1.5"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>Run AI Test in Playground</span>
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
