import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { 
  Zap, 
  Terminal, 
  ArrowRight, 
  CheckCircle2, 
  Layers, 
  Cpu, 
  Database, 
  BarChart3, 
  ShieldCheck, 
  Sparkles, 
  Clock, 
  GitFork, 
  Server, 
  ChevronRight,
  TrendingDown,
  Check,
  Code2
} from 'lucide-react';

export default function Landing() {
  const [activeStrategy, setActiveStrategy] = useState('cost_optimized');

  const strategyExamples = {
    cost_optimized: {
      name: "Cost-Optimized Strategy",
      badge: "Maximum Savings",
      desc: "Routes queries to the least expensive model meeting capability thresholds, drastically reducing monthly API expenditure.",
      model: "llama3:8b (Ollama) / openai/gpt-oss-20b (Groq)",
      cost: "₹0.00 - ₹0.008 / 1k tokens",
      savings: "Up to 88% cheaper than flagship models"
    },
    balanced: {
      name: "Balanced Strategy",
      badge: "Quality & Speed",
      desc: "Optimizes Pareto efficiency between accuracy scores, round-trip latency, and token expenditure.",
      model: "qwen/qwen3.8-27b (Groq) / gpt-4o-mini (OpenAI)",
      cost: "₹0.016 - ₹0.042 / 1k tokens",
      savings: "Up to 65% cheaper than flagship models"
    },
    performance_first: {
      name: "Performance-First Strategy",
      badge: "Flagship Reasoning",
      desc: "Prioritizes top-tier capability benchmarks and multi-step reasoning models for critical production workloads.",
      model: "openai/gpt-oss-120b (Groq) / gpt-4o (OpenAI)",
      cost: "₹0.083 - ₹0.418 / 1k tokens",
      savings: "Benchmarked for complex mathematical proofs & code generation"
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 text-slate-100 flex flex-col selection:bg-brand-blue selection:text-white">
      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-50 bg-navy-950/80 backdrop-blur-xl border-b border-navy-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-18 flex items-center justify-between">
          {/* Logo */}
          <NavLink to="/" className="flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-blue to-brand-cyan flex items-center justify-center shadow-lg shadow-brand-blue/25 group-hover:scale-105 transition-transform">
              <Zap className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-base text-white tracking-tight">OptiRoute</span>
                <span className="px-1.5 py-0.2 rounded text-[10px] font-extrabold bg-brand-blue/20 text-brand-cyan border border-brand-blue/30 uppercase">AI</span>
              </div>
              <p className="text-[10px] text-slate-400 font-medium hidden sm:block">Intelligent LLM Gateway</p>
            </div>
          </NavLink>

          {/* Center Navigation Links */}
          <nav className="hidden md:flex items-center gap-8 text-xs font-semibold text-slate-300">
            <a href="#features" className="hover:text-white transition-colors">Features</a>
            <a href="#routing" className="hover:text-white transition-colors">Intelligent Routing</a>
            <a href="#providers" className="hover:text-white transition-colors">Supported Providers</a>
            <a href="#architecture" className="hover:text-white transition-colors">Architecture</a>
            <a href="#pricing" className="hover:text-white transition-colors">Cost Savings</a>
          </nav>

          {/* Right CTAs */}
          <div className="flex items-center gap-3">
            <NavLink
              to="/login"
              className="px-3.5 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-white hover:bg-navy-800/60 transition"
            >
              Sign In
            </NavLink>
            <NavLink
              to="/playground"
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-blue hover:bg-blue-600 text-white text-xs font-bold shadow-lg shadow-brand-blue/25 transition group"
            >
              <span>Launch Console</span>
              <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
            </NavLink>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative pt-16 pb-20 sm:pt-24 sm:pb-28 overflow-hidden">
        {/* Ambient Glows */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[650px] h-[350px] bg-brand-blue/15 blur-[120px] rounded-full pointer-events-none -z-10" />
        <div className="absolute top-1/3 left-1/3 w-[300px] h-[250px] bg-brand-cyan/10 blur-[100px] rounded-full pointer-events-none -z-10" />

        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center space-y-8">
          {/* Pill Badge */}
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-navy-900/90 border border-brand-blue/30 text-brand-cyan text-xs font-semibold shadow-lg backdrop-blur-md">
            <Sparkles className="w-3.5 h-3.5 text-brand-cyan animate-pulse" />
            <span>Next-Generation Cost-Aware Model Router</span>
            <span className="w-1 h-1 rounded-full bg-slate-600" />
            <span className="text-emerald-400 font-mono">Save 60%–85% on LLM Bills</span>
          </div>

          {/* Hero Headline */}
          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-extrabold text-white tracking-tight leading-[1.1] max-w-5xl mx-auto">
            One AI Gateway. <br />
            <span className="bg-clip-text text-transparent bg-gradient-to-r from-brand-blue via-brand-cyan to-indigo-400">
              Intelligent Model Routing.
            </span> <br />
            Lower AI Costs.
          </h1>

          {/* Description */}
          <p className="text-base sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
            Stop overpaying by sending every prompt to expensive flagship LLMs. OptiRoute AI analyzes syntax, complexity, and latency targets to dispatch each prompt to the ideal model across <strong>OpenAI</strong>, <strong>Groq</strong>, and <strong>Ollama</strong> with sub-millisecond Redis memory caching.
          </p>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
            <NavLink
              to="/playground"
              className="flex items-center gap-2.5 px-6 py-3.5 rounded-xl bg-gradient-to-r from-brand-blue to-blue-600 hover:from-blue-600 hover:to-brand-blue text-white font-bold text-sm shadow-xl shadow-brand-blue/30 transition transform hover:-translate-y-0.5"
            >
              <Terminal className="w-4 h-4" />
              <span>Explore AI Playground</span>
              <ArrowRight className="w-4 h-4" />
            </NavLink>

            <NavLink
              to="/dashboard"
              className="flex items-center gap-2 px-6 py-3.5 rounded-xl bg-navy-900/90 hover:bg-navy-800 border border-navy-700/80 text-slate-200 hover:text-white font-semibold text-sm transition shadow-lg"
            >
              <BarChart3 className="w-4 h-4 text-brand-cyan" />
              <span>Live Telemetry Dashboard</span>
            </NavLink>
          </div>

          {/* Key Stat Badges */}
          <div className="pt-6 grid grid-cols-2 sm:grid-cols-4 gap-4 max-w-4xl mx-auto">
            <div className="p-4 rounded-xl bg-navy-900/60 border border-navy-800/80 backdrop-blur-md">
              <div className="text-2xl font-extrabold text-brand-cyan font-mono">~4.8ms</div>
              <p className="text-xs text-slate-400 mt-1 font-medium">Cache Hit Latency</p>
            </div>
            <div className="p-4 rounded-xl bg-navy-900/60 border border-navy-800/80 backdrop-blur-md">
              <div className="text-2xl font-extrabold text-emerald-400 font-mono">₹0.00</div>
              <p className="text-xs text-slate-400 mt-1 font-medium">Repeated Query Cost</p>
            </div>
            <div className="p-4 rounded-xl bg-navy-900/60 border border-navy-800/80 backdrop-blur-md">
              <div className="text-2xl font-extrabold text-purple-400 font-mono">10+</div>
              <p className="text-xs text-slate-400 mt-1 font-medium">Multi-Cloud Models</p>
            </div>
            <div className="p-4 rounded-xl bg-navy-900/60 border border-navy-800/80 backdrop-blur-md">
              <div className="text-2xl font-extrabold text-amber-400 font-mono">100%</div>
              <p className="text-xs text-slate-400 mt-1 font-medium">Loop Prevention SLA</p>
            </div>
          </div>
        </div>
      </section>

      {/* Live Routing Decision Preview Mockup */}
      <section className="py-8 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto w-full">
        <div className="rounded-2xl bg-gradient-to-b from-navy-800/80 via-navy-900/90 to-navy-950 p-1 sm:p-2 border border-navy-700/60 shadow-2xl">
          <div className="rounded-xl bg-navy-950/90 border border-navy-800/80 p-5 sm:p-8 space-y-6">
            {/* Mock Header */}
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-navy-800 pb-4">
              <div className="flex items-center gap-3">
                <span className="w-3 h-3 rounded-full bg-rose-500/80 inline-block" />
                <span className="w-3 h-3 rounded-full bg-amber-500/80 inline-block" />
                <span className="w-3 h-3 rounded-full bg-emerald-500/80 inline-block" />
                <span className="text-xs font-mono text-slate-400 pl-2">optiroute.gateway.internal/v1/prompt/process</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-2.5 py-1 rounded-md text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 uppercase">
                  Active Gateway
                </span>
                <span className="px-2.5 py-1 rounded-md text-[10px] font-bold bg-brand-blue/10 text-brand-cyan border border-brand-blue/30 uppercase">
                  Argon2 & JWT Verified
                </span>
              </div>
            </div>

            {/* Prompt & Decision Columns */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
              {/* Left Column: Sample Prompt Analysis */}
              <div className="space-y-4">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                  <Code2 className="w-4 h-4 text-brand-cyan" />
                  <span>Incoming Developer Prompt</span>
                </div>
                <div className="p-4 rounded-xl bg-navy-900/90 border border-navy-800 font-mono text-xs text-slate-200 leading-relaxed">
                  <p className="text-slate-400"># System classification trigger</p>
                  <p className="text-brand-cyan mt-1">&quot;Write an optimized Python class for calculating shortest paths with Dijkstra algorithm, including time complexity analysis.&quot;</p>
                </div>

                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-navy-900/60 border border-navy-800">
                    <span className="text-slate-400 text-[11px] block">Classified Complexity</span>
                    <span className="text-sm font-bold text-brand-cyan mt-0.5 block">MODERATE (94% conf)</span>
                  </div>
                  <div className="p-3 rounded-xl bg-navy-900/60 border border-navy-800">
                    <span className="text-slate-400 text-[11px] block">Detected Features</span>
                    <span className="text-sm font-bold text-purple-400 mt-0.5 block">Code + Reasoning</span>
                  </div>
                </div>
              </div>

              {/* Right Column: Routing Rationale & Cost Advantage */}
              <div className="p-5 rounded-xl bg-navy-900/80 border border-navy-800/90 space-y-4">
                <div className="flex items-center justify-between border-b border-navy-800 pb-3">
                  <span className="text-xs font-bold text-slate-400 uppercase">Selected Model Target</span>
                  <span className="text-xs font-bold font-mono text-brand-cyan bg-brand-blue/15 px-2.5 py-1 rounded border border-brand-blue/30">
                    qwen/qwen3.8-27b (Groq)
                  </span>
                </div>

                <div className="space-y-2 text-xs text-slate-300">
                  <div className="flex justify-between py-1 border-b border-navy-800/60">
                    <span className="text-slate-400">Direct Flagship Model Cost (GPT-4o):</span>
                    <span className="font-mono text-rose-400 line-through">₹0.835 / request</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-navy-800/60">
                    <span className="text-slate-400">OptiRoute Routed Cost:</span>
                    <span className="font-mono font-bold text-emerald-400">₹0.042 / request</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-navy-800/60">
                    <span className="text-slate-400">Subsequent Cached Request:</span>
                    <span className="font-mono font-bold text-emerald-400">₹0.000 (0ms Latency)</span>
                  </div>
                  <div className="flex justify-between py-1">
                    <span className="text-slate-400">Cost Savings Percentage:</span>
                    <span className="font-mono font-bold text-brand-cyan">94.9% Savings</span>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-navy-950/80 border border-navy-800 text-[11px] text-slate-400 leading-relaxed">
                  <strong className="text-slate-200">Decision Rationale:</strong> Prompt requires structured algorithms but does not exceed flagship capacity. Routing to fast OSS 27B model provides identical quality while lowering overhead by 94.9%.
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3 Routing Strategies Interactive Section */}
      <section id="routing" className="py-20 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 w-full space-y-12">
        <div className="text-center space-y-3 max-w-3xl mx-auto">
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 uppercase tracking-wider">
            Intelligent Multi-Strategy Policies
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Tailor Routing to Your SLA &amp; Budget
          </h2>
          <p className="text-sm text-slate-400">
            Switch policies instantly via dashboard or API parameter per request to match organizational priorities.
          </p>
        </div>

        {/* Strategy Selector Buttons */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {Object.entries(strategyExamples).map(([key, item]) => {
            const isSelected = activeStrategy === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setActiveStrategy(key)}
                className={`text-left p-6 rounded-2xl border transition-all duration-200 ${
                  isSelected 
                    ? 'bg-navy-900/90 border-brand-blue shadow-xl shadow-brand-blue/15 scale-[1.02]' 
                    : 'bg-navy-950/70 border-navy-800/80 hover:border-navy-700 hover:bg-navy-900/50'
                }`}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className={`px-2.5 py-0.5 rounded text-[11px] font-bold ${
                    isSelected ? 'bg-brand-blue/20 text-brand-cyan border border-brand-blue/40' : 'bg-navy-800 text-slate-400'
                  }`}>
                    {item.badge}
                  </span>
                  {isSelected && <Check className="w-4 h-4 text-brand-cyan" />}
                </div>
                <h3 className="text-base font-bold text-white">{item.name}</h3>
                <p className="text-xs text-slate-400 mt-2 leading-relaxed">{item.desc}</p>
              </button>
            );
          })}
        </div>

        {/* Strategy Spotlight Display */}
        <div className="p-6 rounded-2xl bg-navy-900/80 border border-navy-800/90 flex flex-col md:flex-row items-center justify-between gap-6 shadow-xl">
          <div className="space-y-2">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Active Routing Example:</span>
            <h4 className="text-lg font-bold text-white">{strategyExamples[activeStrategy].name}</h4>
            <p className="text-xs text-slate-400">Target Models: <span className="text-brand-cyan font-mono">{strategyExamples[activeStrategy].model}</span></p>
          </div>
          <div className="flex items-center gap-6 border-t md:border-t-0 md:border-l border-navy-800 pt-4 md:pt-0 md:pl-6 w-full md:w-auto justify-between md:justify-end">
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-500 block">Typical Cost</span>
              <span className="text-sm font-extrabold text-emerald-400 font-mono">{strategyExamples[activeStrategy].cost}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-500 block">Efficiency Advantage</span>
              <span className="text-sm font-extrabold text-brand-cyan font-mono">{strategyExamples[activeStrategy].savings}</span>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section id="features" className="py-20 bg-navy-900/40 border-y border-navy-800/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
          <div className="text-center space-y-3 max-w-2xl mx-auto">
            <span className="px-3 py-1 rounded-full text-xs font-bold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 uppercase tracking-wider">
              Core Capabilities
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
              Enterprise-Grade AI Infrastructure
            </h2>
            <p className="text-sm text-slate-400">
              Built with security, speed, and cost efficiency as fundamental architectural pillars.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Feature 1 */}
            <div className="p-6 rounded-2xl bg-navy-950/80 border border-navy-800/80 hover:border-navy-700/80 transition space-y-3 group">
              <div className="w-10 h-10 rounded-xl bg-brand-blue/15 border border-brand-blue/30 flex items-center justify-center text-brand-cyan group-hover:scale-105 transition-transform">
                <Sparkles className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base text-white">NLP Complexity Classifier</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Evaluates prompt length, syntactic markers, token count, reasoning keywords, and code requests with scikit-learn models.
              </p>
            </div>

            {/* Feature 2 */}
            <div className="p-6 rounded-2xl bg-navy-950/80 border border-navy-800/80 hover:border-navy-700/80 transition space-y-3 group">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400 group-hover:scale-105 transition-transform">
                <Database className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base text-white">Persistent Redis Cache</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Stores normalized prompt signatures to serve repeat queries in ~4ms with ₹0 cost, synchronized with SQL persistence.
              </p>
            </div>

            {/* Feature 3 */}
            <div className="p-6 rounded-2xl bg-navy-950/80 border border-navy-800/80 hover:border-navy-700/80 transition space-y-3 group">
              <div className="w-10 h-10 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400 group-hover:scale-105 transition-transform">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base text-white">Argon2id &amp; Signed JWT Security</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Zero plaintext credentials, strict role-based access control (RBAC), and per-tenant isolated database querying.
              </p>
            </div>

            {/* Feature 4 */}
            <div className="p-6 rounded-2xl bg-navy-950/80 border border-navy-800/80 hover:border-navy-700/80 transition space-y-3 group">
              <div className="w-10 h-10 rounded-xl bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-400 group-hover:scale-105 transition-transform">
                <GitFork className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base text-white">Multi-Provider Dynamic Failover</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Automatic escalation when upstream providers time out, backed by visited-model loop prevention algorithms.
              </p>
            </div>

            {/* Feature 5 */}
            <div className="p-6 rounded-2xl bg-navy-950/80 border border-navy-800/80 hover:border-navy-700/80 transition space-y-3 group">
              <div className="w-10 h-10 rounded-xl bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center text-brand-cyan group-hover:scale-105 transition-transform">
                <BarChart3 className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base text-white">Real SQL Telemetry &amp; Analytics</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Audited request-level token tracking, latency histograms, cost timelines, and INR ₹ expenditure benchmarking.
              </p>
            </div>

            {/* Feature 6 */}
            <div className="p-6 rounded-2xl bg-navy-950/80 border border-navy-800/80 hover:border-navy-700/80 transition space-y-3 group">
              <div className="w-10 h-10 rounded-xl bg-rose-500/15 border border-rose-500/30 flex items-center justify-center text-rose-400 group-hover:scale-105 transition-transform">
                <Cpu className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-base text-white">Dynamic Model Management</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Activate or disable any provider model on the fly via admin API; the router automatically updates candidates in real time.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Supported Providers Section */}
      <section id="providers" className="py-20 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 w-full space-y-12">
        <div className="text-center space-y-3 max-w-2xl mx-auto">
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 uppercase tracking-wider">
            Provider Ecosystem
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Unified Interface for Top AI Engines
          </h2>
          <p className="text-sm text-slate-400">
            Connect public cloud APIs and private on-premise inference through one uniform REST API.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Groq Cloud */}
          <div className="p-6 rounded-2xl bg-navy-900/80 border border-navy-800/80 space-y-4 shadow-lg">
            <div className="flex items-center justify-between">
              <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30">
                LIVE VERIFIED
              </span>
              <span className="text-xs font-mono text-emerald-400">~220ms - 750ms</span>
            </div>
            <h3 className="text-lg font-bold text-white">Groq LPU Inference</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Ultra-fast open-weights inference engine featuring flagship OSS 120B reasoning, Qwen 27B, and fast 20B models.
            </p>
            <div className="pt-3 border-t border-navy-800/80 space-y-1.5 text-xs font-mono text-slate-300">
              <div className="flex justify-between"><span>openai/gpt-oss-120b</span><span className="text-slate-500">COMPLEX</span></div>
              <div className="flex justify-between"><span>qwen/qwen3.8-27b</span><span className="text-slate-500">MODERATE</span></div>
              <div className="flex justify-between"><span>openai/gpt-oss-20b</span><span className="text-slate-500">SIMPLE</span></div>
            </div>
          </div>

          {/* OpenAI */}
          <div className="p-6 rounded-2xl bg-navy-900/80 border border-navy-800/80 space-y-4 shadow-lg">
            <div className="flex items-center justify-between">
              <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-purple-500/15 text-purple-400 border border-purple-500/30">
                ENTERPRISE READY
              </span>
              <span className="text-xs font-mono text-slate-400">~350ms - 900ms</span>
            </div>
            <h3 className="text-lg font-bold text-white">OpenAI Cloud</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Industry standard proprietary models for top-tier zero-shot understanding, multimodal processing, and complex logic.
            </p>
            <div className="pt-3 border-t border-navy-800/80 space-y-1.5 text-xs font-mono text-slate-300">
              <div className="flex justify-between"><span>gpt-4o Flagship</span><span className="text-slate-500">COMPLEX</span></div>
              <div className="flex justify-between"><span>gpt-4o-mini</span><span className="text-slate-500">MODERATE</span></div>
              <div className="flex justify-between"><span>gpt-3.5-turbo</span><span className="text-slate-500">SIMPLE</span></div>
            </div>
          </div>

          {/* Ollama Local */}
          <div className="p-6 rounded-2xl bg-navy-900/80 border border-navy-800/80 space-y-4 shadow-lg">
            <div className="flex items-center justify-between">
              <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                ZERO COST (LOCAL)
              </span>
              <span className="text-xs font-mono text-emerald-400">₹0.00 Cost</span>
            </div>
            <h3 className="text-lg font-bold text-white">Ollama Private Host</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Deploy open-source LLMs entirely on your self-hosted hardware for private data compliance and zero marginal token cost.
            </p>
            <div className="pt-3 border-t border-navy-800/80 space-y-1.5 text-xs font-mono text-slate-300">
              <div className="flex justify-between"><span>llama3:8b Local</span><span className="text-slate-500">MODERATE</span></div>
              <div className="flex justify-between"><span>mistral:7b Local</span><span className="text-slate-500">SIMPLE</span></div>
              <div className="flex justify-between"><span>deepseek-coder</span><span className="text-slate-500">COMPLEX</span></div>
            </div>
          </div>
        </div>
      </section>

      {/* System Architecture Overview */}
      <section id="architecture" className="py-20 bg-navy-900/50 border-y border-navy-800/60">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="text-center space-y-3 max-w-2xl mx-auto">
            <span className="px-3 py-1 rounded-full text-xs font-bold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 uppercase tracking-wider">
              Architecture Overview
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
              High-Throughput Modular Pipeline
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-5 rounded-2xl bg-navy-950 border border-navy-800/80 space-y-2">
              <span className="text-xs font-mono text-brand-cyan font-bold">STAGE 01</span>
              <h4 className="font-bold text-sm text-white">Ingestion &amp; Cache Check</h4>
              <p className="text-xs text-slate-400">SHA-256 normalized hash lookup against Redis in-memory cache.</p>
            </div>
            <div className="p-5 rounded-2xl bg-navy-950 border border-navy-800/80 space-y-2">
              <span className="text-xs font-mono text-purple-400 font-bold">STAGE 02</span>
              <h4 className="font-bold text-sm text-white">NLP Feature Extraction</h4>
              <p className="text-xs text-slate-400">Extracts token counts, syntax density, code tags, and reasoning flags.</p>
            </div>
            <div className="p-5 rounded-2xl bg-navy-950 border border-navy-800/80 space-y-2">
              <span className="text-xs font-mono text-emerald-400 font-bold">STAGE 03</span>
              <h4 className="font-bold text-sm text-white">Policy-Based Routing</h4>
              <p className="text-xs text-slate-400">Selects model meeting tier capability with lowest cost / latency trade-off.</p>
            </div>
            <div className="p-5 rounded-2xl bg-navy-950 border border-navy-800/80 space-y-2">
              <span className="text-xs font-mono text-amber-400 font-bold">STAGE 04</span>
              <h4 className="font-bold text-sm text-white">Execution &amp; Telemetry</h4>
              <p className="text-xs text-slate-400">Safe invocation, quality verification, SQL logging, and cache population.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Cost Optimization Comparison Section */}
      <section id="pricing" className="py-20 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 w-full space-y-10">
        <div className="text-center space-y-3 max-w-2xl mx-auto">
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 uppercase tracking-wider">
            Financial Impact
          </span>
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Proven Cost Optimization
          </h2>
          <p className="text-sm text-slate-400">
            Compare monthly expenditure on standard single-model architecture vs OptiRoute AI gateway.
          </p>
        </div>

        <div className="p-6 sm:p-8 rounded-2xl bg-navy-900/90 border border-navy-800/90 shadow-2xl overflow-x-auto">
          <table className="w-full text-left text-xs min-w-[550px]">
            <thead>
              <tr className="border-b border-navy-800 text-slate-400 uppercase text-[10px] tracking-wider">
                <th className="py-3 px-4">Monthly Request Volume</th>
                <th className="py-3 px-4">Standard Flagship (GPT-4o)</th>
                <th className="py-3 px-4">OptiRoute AI Multi-Routing</th>
                <th className="py-3 px-4 text-right">Net Savings (INR ₹)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60 font-mono text-slate-200">
              <tr>
                <td className="py-4 px-4 font-sans font-semibold text-white">50,000 Prompts / mo</td>
                <td className="py-4 px-4 text-slate-400">₹41,750</td>
                <td className="py-4 px-4 text-brand-cyan font-bold">₹6,260</td>
                <td className="py-4 px-4 text-right text-emerald-400 font-extrabold">+₹35,490 (85.0%)</td>
              </tr>
              <tr>
                <td className="py-4 px-4 font-sans font-semibold text-white">250,000 Prompts / mo</td>
                <td className="py-4 px-4 text-slate-400">₹208,750</td>
                <td className="py-4 px-4 text-brand-cyan font-bold">₹35,480</td>
                <td className="py-4 px-4 text-right text-emerald-400 font-extrabold">+₹173,270 (83.0%)</td>
              </tr>
              <tr>
                <td className="py-4 px-4 font-sans font-semibold text-white">1,000,000 Prompts / mo</td>
                <td className="py-4 px-4 text-slate-400">₹835,000</td>
                <td className="py-4 px-4 text-brand-cyan font-bold">₹150,300</td>
                <td className="py-4 px-4 text-right text-emerald-400 font-extrabold">+₹684,700 (82.0%)</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* CTA Footer Banner */}
      <section className="py-16 px-4 sm:px-6 lg:px-8 max-w-5xl mx-auto w-full text-center">
        <div className="p-8 sm:p-12 rounded-3xl bg-gradient-to-r from-brand-blue/20 via-navy-900 to-purple-600/20 border border-brand-blue/30 space-y-6 shadow-2xl">
          <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Ready to cut your LLM expenses by up to 85%?
          </h2>
          <p className="text-sm text-slate-300 max-w-xl mx-auto">
            Test your prompts inside the interactive AI Playground or integrate via standard REST endpoints in minutes.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
            <NavLink
              to="/playground"
              className="flex items-center gap-2 px-6 py-3 rounded-xl bg-brand-blue hover:bg-blue-600 text-white font-bold text-xs shadow-lg shadow-brand-blue/30 transition transform hover:-translate-y-0.5"
            >
              <Terminal className="w-4 h-4" />
              <span>Launch AI Playground</span>
            </NavLink>
            <NavLink
              to="/register"
              className="px-6 py-3 rounded-xl bg-navy-800 hover:bg-navy-700 text-slate-200 text-xs font-bold border border-navy-600 transition"
            >
              Create Free Account
            </NavLink>
          </div>
        </div>
      </section>

      {/* Modern Footer */}
      <footer className="border-t border-navy-800/80 bg-navy-950 py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-6 text-xs text-slate-500">
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-tr from-brand-blue to-brand-cyan flex items-center justify-center text-white font-bold text-xs">
              <Zap className="w-4 h-4" />
            </div>
            <span className="font-bold text-slate-300">OptiRoute AI Platform</span>
            <span>—</span>
            <span>Cost-Aware Multi-LLM Routing</span>
          </div>

          <div className="flex items-center gap-6">
            <NavLink to="/dashboard" className="hover:text-slate-300 transition-colors">Dashboard</NavLink>
            <NavLink to="/playground" className="hover:text-slate-300 transition-colors">Playground</NavLink>
            <NavLink to="/routing" className="hover:text-slate-300 transition-colors">Routing</NavLink>
            <NavLink to="/models" className="hover:text-slate-300 transition-colors">Models</NavLink>
            <NavLink to="/subscription" className="hover:text-slate-300 transition-colors">Plans (₹ INR)</NavLink>
          </div>

          <div className="flex items-center gap-2 text-slate-400">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>All Systems Normal</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

