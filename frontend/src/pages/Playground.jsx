import React, { useEffect, useState, useRef } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import DashboardLayout from '../components/layout/DashboardLayout';
import FormattedResponse from '../components/common/FormattedResponse';
import { promptService } from '../services/promptService';
import { chatService } from '../services/chatService';
import { modelService } from '../services/modelService';
import { formatINR } from '../utils/currency';
import api from '../services/api';
import {
  Plus,
  MessageSquare,
  Trash2,
  Send,
  Terminal,
  Zap,
  Cpu,
  RefreshCw,
  User,
  Bot,
  ChevronDown,
  ChevronUp,
  Copy,
  Check,
  ThumbsUp,
  ThumbsDown,
  AlertCircle,
  Paperclip,
  FileText,
  Folder,
  Image as ImageIcon,
  X,
  KeyRound,
  CheckCircle2,
  XCircle,
  Sparkles
} from 'lucide-react';

const IGNORED_DIRS = new Set(['node_modules', '.git', '__pycache__', '.venv', 'venv', 'dist', 'build', '.next']);
const TEXT_EXTENSIONS = new Set([
  'txt', 'md', 'csv', 'json', 'js', 'jsx', 'ts', 'tsx', 'py', 'html', 'css',
  'scss', 'yaml', 'yml', 'xml', 'sql', 'sh', 'bash', 'env', 'log', 'toml',
  'ini', 'cfg', 'java', 'c', 'cpp', 'h', 'go', 'rs', 'rb', 'php', 'swift'
]);

const isTextFile = (file) => {
  if (file.type && (file.type.startsWith('text/') || file.type === 'application/json')) return true;
  const ext = file.name.split('.').pop()?.toLowerCase() || '';
  return TEXT_EXTENSIONS.has(ext);
};

const formatBytes = (bytes) => {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

const TIER_META = {
  SIMPLE: {
    label: 'Simple Models',
    subtitle: 'Fast, low-cost for Q&A & factual tasks',
    badgeClass: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    dotClass: 'bg-emerald-400'
  },
  MODERATE: {
    label: 'Moderate Models',
    subtitle: 'Balanced for coding, summaries & analysis',
    badgeClass: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    dotClass: 'bg-amber-400'
  },
  COMPLEX: {
    label: 'Complex Models',
    subtitle: 'Flagship reasoning, architecture & deep code',
    badgeClass: 'bg-purple-500/15 text-purple-400 border-purple-500/30',
    dotClass: 'bg-purple-400'
  }
};

export default function Playground() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [sessions, setSessions] = useState([]);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [sessionsError, setSessionsError] = useState(null);
  const [sourceFilter, setSourceFilter] = useState('ALL');
  const [activeSource, setActiveSource] = useState('Playground Chat');
  const [activeSessionId, setActiveSessionId] = useState(() => localStorage.getItem('optiroute_active_session'));
  const [messages, setMessages] = useState([]);
  const [inputPrompt, setInputPrompt] = useState('');
  const [strategy, setStrategy] = useState('cost_optimized');
  const [routingMode, setRoutingMode] = useState('auto'); // 'auto' or 'manual'
  const [manualTier, setManualTier] = useState('SIMPLE'); // 'SIMPLE' | 'MODERATE' | 'COMPLEX'
  const [manualMenuOpen, setManualMenuOpen] = useState(false);
  const [preferredModel, setPreferredModel] = useState('');
  const [modelsList, setModelsList] = useState([]);
  const [providerHealth, setProviderHealth] = useState(null);
  const [apiKeyMenuOpen, setApiKeyMenuOpen] = useState(false);
  const [forceNoCache, setForceNoCache] = useState(false);
  const [freeOnlyMode, setFreeOnlyMode] = useState(false);
  const [maxTokens, setMaxTokens] = useState(500);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [copiedId, setCopiedId] = useState(null);
  const [ratedMap, setRatedMap] = useState({});
  const [expandedReasonMap, setExpandedReasonMap] = useState({});

  // ChatGPT-style attachments
  const [attachments, setAttachments] = useState([]); // { id, kind: 'file'|'folder'|'image', name, size, previewUrl?, content?, fileCount?, filesSummary? }
  const [attachMenuOpen, setAttachMenuOpen] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);
  const folderInputRef = useRef(null);
  const imageInputRef = useRef(null);
  const attachMenuRef = useRef(null);
  const manualMenuRef = useRef(null);
  const apiKeyMenuRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  // Close popovers on outside click
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (attachMenuRef.current && !attachMenuRef.current.contains(e.target)) {
        setAttachMenuOpen(false);
      }
      if (manualMenuRef.current && !manualMenuRef.current.contains(e.target)) {
        setManualMenuOpen(false);
      }
      if (apiKeyMenuRef.current && !apiKeyMenuRef.current.contains(e.target)) {
        setApiKeyMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const fetchProviderHealth = async () => {
    try {
      const res = await api.get('/health');
      setProviderHealth(res.data);
    } catch (e) {
      console.error('Health check error:', e);
    }
  };

  const loadSessionsAndModels = async ({ paramSession = null, paramModel = null, isNewTestIntent = false } = {}) => {
    setSessionsLoading(true);
    setSessionsError(null);
    try {
      const mData = await modelService.getModels();
      setModelsList(mData);
      if (mData.length > 0 && !paramModel && !preferredModel) {
        setPreferredModel(mData[0].name);
      }

      const token = localStorage.getItem('optiroute_token');
      if (!token) {
        setSessions([]);
        setSessionsError('auth_required');
        return;
      }

      const sessData = await chatService.getSessions();
      setSessions(sessData);
      if (isNewTestIntent && !paramSession) {
        setActiveSessionId(null);
        localStorage.removeItem('optiroute_active_session');
        setMessages([]);
        return;
      }
      if (sessData.length > 0) {
        const savedId = paramSession || localStorage.getItem('optiroute_active_session');
        const target = sessData.find(s => s.session_id === savedId) || sessData[0];
        setActiveSessionId(target.session_id);
        localStorage.setItem('optiroute_active_session', target.session_id);
        const fullSess = await chatService.getSession(target.session_id);
        setMessages(fullSess.messages || []);
      }
    } catch (e) {
      if (e?.response?.status === 401) {
        setSessionsError('auth_required');
      } else {
        setSessionsError('Failed to load conversation history.');
      }
      console.error('Initial load error:', e);
    } finally {
      setSessionsLoading(false);
    }
  };

  useEffect(() => {
    const paramSession = searchParams.get('session');
    const paramPrompt = searchParams.get('prompt');
    const paramModel = searchParams.get('model');
    const paramSource = searchParams.get('source');
    const isNewTestIntent = Boolean(paramPrompt || paramModel);

    if (paramPrompt) setInputPrompt(paramPrompt);
    if (paramModel) {
      setRoutingMode('manual');
      setPreferredModel(paramModel);
    }
    if (paramSource) {
      setActiveSource(paramSource);
    }
    if (paramPrompt || paramModel || paramSource || paramSession) {
      setSearchParams({}, { replace: true });
    }

    loadSessionsAndModels({ paramSession, paramModel, isNewTestIntent });
    fetchProviderHealth();
  }, []);

  const isProviderLive = (provider) => {
    if (!providerHealth?.providers) return provider === 'mock';
    return Boolean(providerHealth.providers[provider]?.available);
  };

  const handleSelectSession = async (sessId) => {
    setActiveSessionId(sessId);
    localStorage.setItem('optiroute_active_session', sessId);
    setErrorMsg(null);
    try {
      const sessData = await chatService.getSession(sessId);
      setMessages(sessData.messages || []);
    } catch (e) {
      console.error(e);
    }
  };

  const handleNewChat = async () => {
    try {
      const newSess = await chatService.createSession('New Conversation');
      setSessions([newSess, ...sessions]);
      setActiveSessionId(newSess.session_id);
      localStorage.setItem('optiroute_active_session', newSess.session_id);
      setMessages([]);
      setAttachments([]);
      setErrorMsg(null);
    } catch (e) {
      if (e?.response?.status === 401) {
        setActiveSessionId(null);
        localStorage.removeItem('optiroute_active_session');
        setMessages([]);
      } else {
        console.error(e);
      }
    }
  };

  const handleDeleteSession = async (e, sessId) => {
    e.stopPropagation();
    if (!window.confirm('Delete this conversation permanently?')) return;
    try {
      await chatService.deleteSession(sessId);
      const filtered = sessions.filter(s => s.session_id !== sessId);
      setSessions(filtered);
      if (activeSessionId === sessId) {
        if (filtered.length > 0) {
          handleSelectSession(filtered[0].session_id);
        } else {
          setActiveSessionId(null);
          localStorage.removeItem('optiroute_active_session');
          setMessages([]);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleCopy = (text, id) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleFeedback = async (requestId, rating) => {
    try {
      await promptService.submitFeedback({
        request_id: requestId,
        rating,
        comment: null
      });
      setRatedMap(prev => ({ ...prev, [requestId]: rating }));
    } catch (err) {
      console.error('Feedback error:', err);
    }
  };

  const toggleReason = (id) => {
    setExpandedReasonMap(prev => ({ ...prev, [id]: !prev[id] }));
  };

  // ── Attachment Handlers (Files, Folders, Images) ──
  const processFiles = async (fileList, forceKind = null) => {
    const files = Array.from(fileList || []);
    if (files.length === 0) return;

    // Folder upload detection
    if (forceKind === 'folder' || (files.length > 1 && files[0]?.webkitRelativePath)) {
      const rootFolder = files[0]?.webkitRelativePath?.split('/')[0] || 'Uploaded Folder';
      const validFiles = files.filter(f => {
        const parts = (f.webkitRelativePath || f.name).split('/');
        return !parts.some(p => IGNORED_DIRS.has(p));
      });

      let totalSize = 0;
      const snippets = [];
      const treeLines = [];

      for (const f of validFiles.slice(0, 40)) {
        totalSize += f.size;
        const relPath = f.webkitRelativePath || f.name;
        treeLines.push(relPath);
        if (isTextFile(f) && f.size <= 50000 && snippets.length < 15) {
          try {
            const text = await f.text();
            snippets.push(`--- ${relPath} ---\n${text.slice(0, 3000)}`);
          } catch {
            // ignore unreadable file
          }
        }
      }

      setAttachments(prev => [
        ...prev,
        {
          id: `${Date.now()}-${Math.random()}`,
          kind: 'folder',
          name: rootFolder,
          size: totalSize,
          fileCount: validFiles.length,
          filesSummary: `Folder: ${rootFolder} (${validFiles.length} files)\nFiles:\n${treeLines.join('\n')}\n\n${snippets.join('\n\n')}`
        }
      ]);
      return;
    }

    // Individual files / images
    for (const file of files) {
      const isImg = forceKind === 'image' || file.type.startsWith('image/');
      if (isImg) {
        const previewUrl = URL.createObjectURL(file);
        const dims = await new Promise((resolve) => {
          const img = new window.Image();
          img.onload = () => resolve(`${img.width}x${img.height}`);
          img.onerror = () => resolve('unknown');
          img.src = previewUrl;
        });
        setAttachments(prev => [
          ...prev,
          {
            id: `${Date.now()}-${Math.random()}`,
            kind: 'image',
            name: file.name,
            size: file.size,
            mimeType: file.type || 'image/png',
            dimensions: dims,
            previewUrl
          }
        ]);
      } else {
        let content = '';
        if (isTextFile(file) && file.size <= 200000) {
          try {
            content = (await file.text()).slice(0, 12000);
          } catch {
            content = '[Binary or unreadable file]';
          }
        } else {
          content = `[Binary/large file: ${file.name}, ${formatBytes(file.size)}]`;
        }
        setAttachments(prev => [
          ...prev,
          {
            id: `${Date.now()}-${Math.random()}`,
            kind: 'file',
            name: file.name,
            size: file.size,
            content
          }
        ]);
      }
    }
  };

  const removeAttachment = (id) => {
    setAttachments(prev => prev.filter(a => a.id !== id));
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer?.files?.length) {
      await processFiles(e.dataTransfer.files);
    }
  };

  const handlePaste = async (e) => {
    const items = e.clipboardData?.items;
    if (!items) return;
    const pastedFiles = [];
    for (const item of items) {
      if (item.kind === 'file') {
        const file = item.getAsFile();
        if (file) pastedFiles.push(file);
      }
    }
    if (pastedFiles.length > 0) {
      await processFiles(pastedFiles);
    }
  };

  // Select best model inside a tier for Manual tier click
  const handleSelectManualTier = (tier) => {
    setRoutingMode('manual');
    setManualTier(tier);
    const tierModels = modelsList.filter(m => m.tier === tier && m.is_active !== false);
    if (tierModels.length > 0) {
      const liveMatch = tierModels.find(m => isProviderLive(m.provider) && m.provider !== 'mock');
      setPreferredModel((liveMatch || tierModels[0]).name);
    }
  };

  const handleSelectManualModel = (modelName, tier) => {
    setRoutingMode('manual');
    setManualTier(tier);
    setPreferredModel(modelName);
    setManualMenuOpen(false);
  };

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if ((!inputPrompt.trim() && attachments.length === 0) || loading) return;

    const rawText = inputPrompt.trim();
    const currentAttachments = [...attachments];

    // Build enriched prompt with attachment context for the LLM
    let combinedPrompt = rawText || 'Please analyze the attached item(s).';
    if (currentAttachments.length > 0) {
      const contextBlocks = currentAttachments.map(att => {
        if (att.kind === 'folder') {
          return `[Attached Folder: ${att.name} | ${att.fileCount} files]\n${att.filesSummary}`;
        }
        if (att.kind === 'image') {
          return `[Attached Image: ${att.name} | Type: ${att.mimeType} | Dimensions: ${att.dimensions} | Size: ${formatBytes(att.size)}]`;
        }
        return `[Attached File: ${att.name} | Size: ${formatBytes(att.size)}]\n\`\`\`\n${att.content}\n\`\`\``;
      });
      combinedPrompt = `${combinedPrompt}\n\n${contextBlocks.join('\n\n')}`;
    }

    setInputPrompt('');
    setAttachments([]);
    setLoading(true);
    setErrorMsg(null);

    const tempUserMsg = {
      id: Date.now(),
      role: 'user',
      content: rawText || `Sent ${currentAttachments.length} attachment(s)`,
      attachments: currentAttachments,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, tempUserMsg]);

    try {
      const effectiveSource = routingMode === 'manual' ? 'AI Test' : activeSource;
      const clientRequestKey = `pg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      const payload = {
        prompt: combinedPrompt,
        session_id: activeSessionId,
        force_no_cache: forceNoCache,
        free_only: freeOnlyMode,
        routing_strategy: strategy,
        max_tokens: parseInt(maxTokens) || 500,
        source: effectiveSource,
        client_request_key: clientRequestKey
      };

      if (routingMode === 'manual' && preferredModel) {
        payload.preferred_model = preferredModel;
      }

      const res = await promptService.processPrompt(payload);

      if (!activeSessionId && res.session_id) {
        setActiveSessionId(res.session_id);
        localStorage.setItem('optiroute_active_session', res.session_id);
      }

      const assistantMsg = {
        id: Date.now() + 1,
        role: 'assistant',
        content: res.response,
        model: res.final_model,
        provider: res.provider,
        complexity: res.complexity,
        complexity_confidence: res.complexity_confidence,
        routing_reason: res.routing_reason,
        cost_usd: res.cost_usd || res.cost,
        cost_inr: res.cost_inr || 0,
        cost_status: res.cost_status,
        cost_display: res.cost_display,
        benchmark_comparison: res.benchmark_comparison,
        routing_debug: res.routing_debug,
        quality_score: res.quality_score,
        cache_hit: res.cache_hit,
        latency_ms: res.latency_ms,
        request_id: res.request_id,
        source: res.source || effectiveSource,
        test_status: res.test_status || (res.cache_hit ? 'CACHED' : 'SUCCESS'),
        input_tokens: res.input_tokens || 0,
        output_tokens: res.output_tokens || 0,
        total_tokens: res.total_tokens || 0,
        tokens: res.nlp_features?.estimated_tokens || 0,
        created_at: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMsg]);
      chatService.getSessions().then(setSessions).catch(() => {});
    } catch (err) {
      console.error('Processing error:', err);
      setErrorMsg(err.response?.data?.detail || 'Execution failed. Check provider configuration or try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const selectedModelObj = modelsList.find(m => m.name === preferredModel);
  const liveProviderCount = providerHealth?.providers
    ? Object.entries(providerHealth.providers).filter(([k, v]) => k !== 'mock' && v.available).length
    : 0;

  return (
    <DashboardLayout
      title="Interactive AI Developer Playground"
      subtitle="Test prompt routing strategies, attach files/folders/images, and inspect live model & API key routing"
    >
      <div className="flex h-[calc(100vh-8.5rem)] rounded-2xl border border-navy-800/80 bg-navy-950/90 shadow-2xl overflow-hidden">
        {/* Left: Chat Session Threads Drawer */}
        <div className="w-64 bg-navy-900/90 border-r border-navy-800/80 flex flex-col select-none shrink-0 hidden md:flex">
          <div className="p-3 border-b border-navy-800/80">
            <button
              type="button"
              onClick={handleNewChat}
              className="w-full flex items-center justify-center gap-2 py-2 px-3.5 rounded-xl bg-gradient-to-r from-brand-blue to-blue-600 hover:from-blue-600 hover:to-brand-blue text-white font-bold text-xs shadow-md shadow-brand-blue/20 transition group"
            >
              <Plus className="w-4 h-4 group-hover:rotate-90 transition-transform" />
              <span>New Conversation</span>
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            <div className="px-2 py-1 text-[10px] font-bold uppercase text-slate-500 tracking-wider">
              Conversations ({sessions.length})
            </div>
            <div className="px-1 pb-2 flex flex-wrap gap-1">
              {[
                { key: 'ALL', label: 'All' },
                { key: 'Playground Chat', label: 'Chat' },
                { key: 'AI Test', label: 'AI Test' },
                { key: 'Model Evaluation', label: 'Eval' },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setSourceFilter(tab.key)}
                  className={`px-2 py-0.5 rounded-md text-[10px] font-semibold transition ${
                    sourceFilter === tab.key
                      ? 'bg-brand-blue text-white'
                      : 'bg-navy-950/70 text-slate-400 hover:text-slate-200 border border-navy-800/80'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            {sessionsLoading ? (
              <div className="p-4 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                <span>Loading history...</span>
              </div>
            ) : sessionsError === 'auth_required' ? (
              <div className="p-3 m-1 rounded-xl bg-navy-950/80 border border-navy-800 text-center space-y-2">
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  Sign in to save &amp; reopen your conversation history across refreshes.
                </p>
                <Link
                  to="/login"
                  className="inline-block px-3 py-1.5 rounded-lg bg-brand-blue hover:bg-blue-600 text-white text-[11px] font-bold transition"
                >
                  Sign In
                </Link>
              </div>
            ) : sessionsError ? (
              <div className="p-3 text-center text-xs text-rose-400">
                {sessionsError}
              </div>
            ) : sessions.length === 0 ? (
              <div className="p-4 text-center text-xs text-slate-500">
                No conversations yet. Start one above!
              </div>
            ) : (
              sessions
                .filter((sess) => sourceFilter === 'ALL' || (sess.source || 'Playground Chat') === sourceFilter)
                .map((sess) => {
                const isActive = sess.session_id === activeSessionId;
                const sessSource = sess.source || 'Playground Chat';
                const isTest = sessSource === 'AI Test' || sessSource === 'Model Evaluation';
                return (
                  <div
                    key={sess.session_id}
                    onClick={() => handleSelectSession(sess.session_id)}
                    className={`group flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-medium cursor-pointer transition ${
                      isActive
                        ? 'bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 font-semibold shadow-sm'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-navy-800/60'
                    }`}
                  >
                    <div className="min-w-0 flex-1 pr-1">
                      <div className="flex items-center gap-2 truncate">
                        <MessageSquare className="w-3.5 h-3.5 shrink-0" />
                        <span className="truncate">{sess.title}</span>
                      </div>
                      {isTest && (
                        <span className={`inline-block mt-1 px-1.5 py-0.2 rounded text-[9px] font-bold uppercase border ${
                          sessSource === 'Model Evaluation'
                            ? 'bg-purple-500/15 text-purple-400 border-purple-500/30'
                            : 'bg-amber-500/15 text-amber-400 border-amber-500/30'
                        }`}>
                          {sessSource}
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteSession(e, sess.session_id)}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-rose-500/20 hover:text-rose-400 transition shrink-0"
                      title="Delete thread"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right: Main Playground Workspace */}
        <div className="flex-1 flex flex-col min-w-0 bg-navy-950">
          {/* Top Control Bar */}
          <div className="p-3 px-4 sm:px-6 border-b border-navy-800/80 bg-navy-900/60 backdrop-blur-md flex flex-wrap items-center justify-between gap-3 text-xs relative z-20">
            {/* Strategy & Mode Controls */}
            <div className="flex flex-wrap items-center gap-3">
              {/* Routing Strategy Picker */}
              <div className="flex items-center gap-1.5">
                <span className="text-slate-400 font-semibold uppercase text-[10px]">Strategy:</span>
                <select
                  value={strategy}
                  onChange={(e) => setStrategy(e.target.value)}
                  className="bg-navy-950 border border-navy-800 rounded-lg px-2.5 py-1 text-xs font-semibold text-brand-cyan focus:outline-none focus:border-brand-blue cursor-pointer"
                >
                  <option value="cost_optimized">Cost Optimized (Lowest ₹)</option>
                  <option value="balanced">Balanced (Pareto Efficiency)</option>
                  <option value="performance_first">Performance First (Flagship)</option>
                </select>
              </div>

              {/* Mode Toggle: Auto-Route vs Manual (with 3-tier dropdown) */}
              <div className="relative flex items-center" ref={manualMenuRef}>
                <div className="flex items-center rounded-lg bg-navy-950 border border-navy-800 p-0.5">
                  <button
                    type="button"
                    onClick={() => {
                      setRoutingMode('auto');
                      setManualMenuOpen(false);
                    }}
                    className={`flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold transition ${
                      routingMode === 'auto'
                        ? 'bg-brand-blue text-white shadow-sm'
                        : 'text-slate-400 hover:text-white'
                    }`}
                    title="Models automatically select themselves based on prompt complexity"
                  >
                    <Sparkles className="w-3 h-3" />
                    <span>Auto-Route</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setRoutingMode('manual');
                      setManualMenuOpen(prev => !prev);
                    }}
                    className={`flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold transition ${
                      routingMode === 'manual'
                        ? 'bg-brand-blue text-white shadow-sm'
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <span>Manual</span>
                    <ChevronDown className={`w-3 h-3 transition-transform ${manualMenuOpen ? 'rotate-180' : ''}`} />
                  </button>
                </div>

                {/* Selected Manual Model Pill */}
                {routingMode === 'manual' && selectedModelObj && (
                  <button
                    type="button"
                    onClick={() => setManualMenuOpen(prev => !prev)}
                    className="ml-2 flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-navy-950 border border-brand-blue/40 text-xs text-white hover:border-brand-cyan transition"
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${isProviderLive(selectedModelObj.provider) ? 'bg-emerald-400' : 'bg-amber-400'}`} />
                    <span className="font-mono font-semibold">{selectedModelObj.display_name}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded border ${TIER_META[selectedModelObj.tier]?.badgeClass || 'text-slate-400'}`}>
                      {selectedModelObj.tier}
                    </span>
                  </button>
                )}

                {/* 3-Option Manual Dropdown (Simple / Moderate / Complex) */}
                {manualMenuOpen && (
                  <div className="absolute left-0 top-full mt-2 w-[360px] sm:w-[420px] rounded-2xl bg-navy-900 border border-navy-700/80 shadow-2xl p-3 space-y-3 z-50">
                    <div className="flex items-center justify-between px-1">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                        Choose Complexity Tier &amp; Model
                      </span>
                      <button
                        type="button"
                        onClick={() => {
                          setRoutingMode('auto');
                          setManualMenuOpen(false);
                        }}
                        className="text-[10px] font-semibold text-brand-cyan hover:underline"
                      >
                        Switch to Auto-Select
                      </button>
                    </div>

                    {/* 3 Tier Tabs */}
                    <div className="grid grid-cols-3 gap-1.5 bg-navy-950 p-1 rounded-xl border border-navy-800">
                      {['SIMPLE', 'MODERATE', 'COMPLEX'].map((tier) => {
                        const active = manualTier === tier;
                        return (
                          <button
                            key={tier}
                            type="button"
                            onClick={() => handleSelectManualTier(tier)}
                            className={`py-1.5 px-2 rounded-lg text-[11px] font-bold transition flex items-center justify-center gap-1.5 ${
                              active
                                ? 'bg-brand-blue text-white shadow'
                                : 'text-slate-400 hover:text-white hover:bg-navy-800/60'
                            }`}
                          >
                            <span className={`w-1.5 h-1.5 rounded-full ${TIER_META[tier].dotClass}`} />
                            <span>{tier.charAt(0) + tier.slice(1).toLowerCase()}</span>
                          </button>
                        );
                      })}
                    </div>

                    <div className="text-[11px] text-slate-400 px-1">
                      {TIER_META[manualTier].subtitle}
                    </div>

                    {/* Models inside Selected Tier */}
                    <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
                      {modelsList
                        .filter(m => m.tier === manualTier && m.is_active !== false)
                        .map(m => {
                          const live = isProviderLive(m.provider);
                          const isSelected = preferredModel === m.name;
                          return (
                            <button
                              key={m.id || m.name}
                              type="button"
                              onClick={() => handleSelectManualModel(m.name, manualTier)}
                              className={`w-full text-left p-2.5 rounded-xl border transition flex items-center justify-between gap-2 ${
                                isSelected
                                  ? 'bg-brand-blue/15 border-brand-blue/60 text-white'
                                  : 'bg-navy-950/70 border-navy-800 hover:border-navy-700 text-slate-200'
                              }`}
                            >
                              <div className="min-w-0">
                                <div className="font-semibold text-xs truncate">{m.display_name}</div>
                                <div className="text-[10px] text-slate-400 font-mono">
                                  {m.provider.toUpperCase()} • {m.name} • Cap {m.capability_score}%
                                </div>
                              </div>
                              <div className="shrink-0 flex items-center gap-1.5">
                                {m.provider === 'mock' ? (
                                  <span className="px-2 py-0.5 rounded-md bg-slate-800 text-slate-300 text-[10px] font-semibold">
                                    Mock
                                  </span>
                                ) : live ? (
                                  <span className="px-2 py-0.5 rounded-md bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 text-[10px] font-semibold">
                                    API Key ✓
                                  </span>
                                ) : (
                                  <span className="px-2 py-0.5 rounded-md bg-amber-500/15 text-amber-400 border border-amber-500/30 text-[10px] font-semibold">
                                    No Key (Mock)
                                  </span>
                                )}
                              </div>
                            </button>
                          );
                        })}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Right Settings + API Key Status Checker */}
            <div className="flex items-center gap-3">
              {/* API Keys Status Button */}
              <div className="relative" ref={apiKeyMenuRef}>
                <button
                  type="button"
                  onClick={() => setApiKeyMenuOpen(prev => !prev)}
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-[11px] font-semibold transition ${
                    liveProviderCount > 0
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20'
                      : 'bg-amber-500/10 border-amber-500/30 text-amber-400 hover:bg-amber-500/20'
                  }`}
                >
                  <KeyRound className="w-3.5 h-3.5" />
                  <span>API Keys ({liveProviderCount} Live)</span>
                </button>

                {apiKeyMenuOpen && (
                  <div className="absolute right-0 top-full mt-2 w-80 rounded-2xl bg-navy-900 border border-navy-700/80 shadow-2xl p-3.5 space-y-2.5 z-50">
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                        Model API Key Status
                      </span>
                      <button
                        type="button"
                        onClick={fetchProviderHealth}
                        className="text-[10px] text-brand-cyan hover:underline flex items-center gap-1"
                      >
                        <RefreshCw className="w-3 h-3" /> Refresh
                      </button>
                    </div>

                    <div className="space-y-1.5">
                      {['groq', 'grok', 'openrouter', 'gemini', 'cloudflare', 'openai', 'ollama'].map((prov) => {
                        const info = providerHealth?.providers?.[prov];
                        const ok = Boolean(info?.available);
                        const isAuthError = info?.status === 'auth_error';
                        const configured = info?.key_configured ?? Boolean(providerHealth?.[`${prov}_key_configured`]);
                        const badgeText = ok ? 'Reachable' : isAuthError ? 'Invalid Key' : configured ? 'Unreachable' : 'Missing';
                        const badgeClass = ok
                          ? 'bg-emerald-500/15 text-emerald-400'
                          : isAuthError
                          ? 'bg-rose-500/15 text-rose-400'
                          : configured
                          ? 'bg-amber-500/15 text-amber-400'
                          : 'bg-rose-500/15 text-rose-400';
                        const subtitleText = ok
                          ? 'Configured & Reachable'
                          : isAuthError
                          ? 'Authentication failed — check API key'
                          : configured
                          ? (prov === 'ollama' ? 'Local service unreachable' : 'Key configured, endpoint unreachable')
                          : 'Credential not configured';
                        return (
                          <div
                            key={prov}
                            className="flex items-center justify-between p-2 rounded-xl bg-navy-950/80 border border-navy-800"
                          >
                            <div className="min-w-0">
                              <div className="flex items-center gap-1.5">
                                {ok ? (
                                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                                ) : configured ? (
                                  <AlertCircle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                                ) : (
                                  <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                                )}
                                <span className="font-bold text-xs text-white uppercase">{prov}</span>
                              </div>
                              <div className="text-[10px] text-slate-400 truncate mt-0.5">
                                {subtitleText}
                              </div>
                            </div>
                            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md ${badgeClass}`}>
                              {badgeText}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              {/* Free-Only Mode Switch */}
              <label className="flex items-center gap-1.5 text-slate-300 font-medium cursor-pointer select-none" title="Only select ₹0.00 free models">
                <input
                  type="checkbox"
                  checked={freeOnlyMode}
                  onChange={(e) => setFreeOnlyMode(e.target.checked)}
                  className="rounded border-navy-700 bg-navy-950 text-emerald-500 focus:ring-0 w-3.5 h-3.5"
                />
                <span className="text-[11px] text-emerald-400 font-semibold">Free Only</span>
              </label>

              {/* Force No Cache Switch */}
              <label className="flex items-center gap-1.5 text-slate-300 font-medium cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={forceNoCache}
                  onChange={(e) => setForceNoCache(e.target.checked)}
                  className="rounded border-navy-700 bg-navy-950 text-brand-blue focus:ring-0 w-3.5 h-3.5"
                />
                <span className="text-[11px]">Bypass Cache</span>
              </label>

              {/* Max Tokens */}
              <div className="hidden sm:flex items-center gap-1 text-[11px] text-slate-400">
                <span>Tokens:</span>
                <input
                  type="number"
                  min="50"
                  max="2000"
                  step="50"
                  value={maxTokens}
                  onChange={(e) => setMaxTokens(e.target.value)}
                  className="w-16 bg-navy-950 border border-navy-800 rounded px-1.5 py-0.5 text-center font-mono text-white text-xs"
                />
              </div>
            </div>
          </div>

          {/* Messages Stream View */}
          <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-4 max-w-lg mx-auto">
                <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-brand-blue to-brand-cyan flex items-center justify-center text-white shadow-xl shadow-brand-blue/20">
                  <Terminal className="w-7 h-7" />
                </div>
                <div className="space-y-1">
                  <h3 className="text-lg font-bold text-white">AI Routing Console</h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Type a prompt or attach files, folders, or images below. OptiRoute AI automatically classifies complexity and selects the optimal model, or switch to Manual to pick Simple, Moderate, or Complex models.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full text-left pt-2">
                  <button
                    type="button"
                    onClick={() => setInputPrompt('Write a high-performance Python LRU Cache with thread safety locks.')}
                    className="p-3 rounded-xl bg-navy-900/80 hover:bg-navy-900 border border-navy-800 hover:border-brand-blue/40 text-xs text-slate-300 hover:text-white transition"
                  >
                    <span className="font-bold text-brand-cyan block">Complex Code</span>
                    <span className="text-[11px] text-slate-400 truncate block">LRU Cache with thread safety...</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setInputPrompt('What is the distance between the Earth and the Moon in kilometers?')}
                    className="p-3 rounded-xl bg-navy-900/80 hover:bg-navy-900 border border-navy-800 hover:border-emerald-500/40 text-xs text-slate-300 hover:text-white transition"
                  >
                    <span className="font-bold text-emerald-400 block">Simple Factual</span>
                    <span className="text-[11px] text-slate-400 truncate block">Distance to the Moon...</span>
                  </button>
                </div>
              </div>
            ) : (
              messages.map((msg, index) => {
                const isUser = msg.role === 'user';
                return (
                  <div
                    key={msg.id || index}
                    className={`flex gap-3 sm:gap-4 ${isUser ? 'justify-end' : 'justify-start'}`}
                  >
                    {!isUser && (
                      <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-brand-blue to-purple-600 flex items-center justify-center text-white shrink-0 mt-1 shadow-md">
                        <Bot className="w-4 h-4" />
                      </div>
                    )}

                    <div className={`max-w-3xl space-y-3 ${isUser ? 'w-auto' : 'w-full'}`}>
                      {/* User attachment previews inside message */}
                      {isUser && msg.attachments && msg.attachments.length > 0 && (
                        <div className="flex flex-wrap justify-end gap-2">
                          {msg.attachments.map(att => (
                            att.kind === 'image' ? (
                              <img
                                key={att.id}
                                src={att.previewUrl}
                                alt={att.name}
                                className="w-24 h-24 object-cover rounded-xl border border-brand-blue/40 shadow"
                              />
                            ) : (
                              <div
                                key={att.id}
                                className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-navy-900 border border-navy-700 text-xs text-slate-200"
                              >
                                {att.kind === 'folder' ? (
                                  <Folder className="w-3.5 h-3.5 text-amber-400" />
                                ) : (
                                  <FileText className="w-3.5 h-3.5 text-brand-cyan" />
                                )}
                                <span className="font-medium max-w-[140px] truncate">{att.name}</span>
                                {att.fileCount && (
                                  <span className="text-[10px] text-slate-400">({att.fileCount})</span>
                                )}
                              </div>
                            )
                          ))}
                        </div>
                      )}

                      {/* Message Content Bubble */}
                      <div
                        className={`p-4 sm:p-5 rounded-2xl leading-relaxed text-sm shadow-md ${
                          isUser
                            ? 'bg-brand-blue text-white rounded-br-none max-w-xl whitespace-pre-wrap font-sans'
                            : 'bg-navy-900/90 border border-navy-800/90 text-slate-100 rounded-tl-none font-sans'
                        }`}
                      >
                        {isUser ? msg.content : <FormattedResponse content={msg.content} />}
                      </div>

                      {/* Assistant Response Metadata Pill Bar */}
                      {!isUser && (
                        <div className="p-3.5 rounded-xl bg-navy-900/60 border border-navy-800/80 space-y-2 text-xs">
                          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-navy-800/60 pb-2.5">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="px-2.5 py-0.5 rounded-md bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 font-mono font-bold text-[11px] flex items-center gap-1">
                                <Cpu className="w-3 h-3" />
                                {msg.model || 'Unknown Model'}
                              </span>

                              {msg.cache_hit ? (
                                <span className="px-2.5 py-0.5 rounded-md bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 font-bold text-[10px] flex items-center gap-1">
                                  <Zap className="w-3 h-3" /> CACHE HIT (₹0.00)
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-md bg-slate-800 text-slate-400 font-mono text-[10px]">
                                  CACHE MISS
                                </span>
                              )}

                              {msg.complexity && (
                                <span className="px-2 py-0.5 rounded-md bg-purple-500/15 text-purple-400 border border-purple-500/25 font-bold text-[10px]">
                                  {msg.complexity}
                                  {msg.complexity_confidence != null && ` (${Math.round(msg.complexity_confidence * 100)}%)`}
                                </span>
                              )}

                              {msg.source && (
                                <span className={`px-2 py-0.5 rounded-md border font-bold text-[10px] ${
                                  msg.source === 'Model Evaluation'
                                    ? 'bg-purple-500/15 text-purple-400 border-purple-500/30'
                                    : msg.source === 'AI Test'
                                    ? 'bg-amber-500/15 text-amber-400 border-amber-500/30'
                                    : 'bg-slate-800/70 text-slate-300 border-navy-700'
                                }`}>
                                  {msg.source}
                                </span>
                              )}

                              {msg.test_status && (
                                <span className={`px-2 py-0.5 rounded-md border font-mono font-bold text-[10px] ${
                                  msg.test_status === 'FAILED'
                                    ? 'bg-rose-500/15 text-rose-400 border-rose-500/30'
                                    : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/25'
                                }`}>
                                  {msg.test_status}
                                </span>
                              )}
                            </div>

                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => handleCopy(msg.content, msg.id)}
                                className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 hover:text-white transition text-[11px]"
                                title="Copy text to clipboard"
                              >
                                {copiedId === msg.id ? (
                                  <>
                                    <Check className="w-3 h-3 text-emerald-400" />
                                    <span className="text-emerald-400 font-bold">Copied</span>
                                  </>
                                ) : (
                                  <>
                                    <Copy className="w-3 h-3" />
                                    <span>Copy</span>
                                  </>
                                )}
                              </button>

                              {msg.request_id && (
                                <>
                                  <button
                                    type="button"
                                    onClick={() => handleFeedback(msg.request_id, 1)}
                                    className={`p-1.5 rounded-lg border transition ${
                                      ratedMap[msg.request_id] === 1
                                        ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40'
                                        : 'bg-navy-800 border-navy-700 text-slate-400 hover:text-emerald-400'
                                    }`}
                                    title="Good Response"
                                  >
                                    <ThumbsUp className="w-3 h-3" />
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleFeedback(msg.request_id, -1)}
                                    className={`p-1.5 rounded-lg border transition ${
                                      ratedMap[msg.request_id] === -1
                                        ? 'bg-rose-500/20 text-rose-400 border-rose-500/40'
                                        : 'bg-navy-800 border-navy-700 text-slate-400 hover:text-rose-400'
                                    }`}
                                    title="Poor Response"
                                  >
                                    <ThumbsDown className="w-3 h-3" />
                                  </button>
                                </>
                              )}
                            </div>
                          </div>

                          <div className="flex flex-wrap items-center justify-between text-[11px] font-mono text-slate-400 gap-2">
                            <div className="flex items-center gap-4">
                              <span>
                                Actual Cost:{' '}
                                {msg.cost_status === 'pricing_unavailable' || msg.cost_status === 'usage_unavailable' ? (
                                  <strong className="text-amber-400 font-bold">Cost unavailable</strong>
                                ) : (
                                  <strong className="text-emerald-400 font-bold">
                                    {msg.cost_display || formatINR(msg.cost_inr || 0)}
                                  </strong>
                                )}
                              </span>
                              <span>Latency: <strong className="text-slate-200">{Math.round(msg.latency_ms || 0)}ms</strong></span>
                              {msg.quality_score && (
                                <span>Quality: <strong className="text-emerald-400">{msg.quality_score}%</strong></span>
                              )}
                            </div>

                            {msg.routing_reason && (
                              <button
                                type="button"
                                onClick={() => toggleReason(msg.id)}
                                className="text-brand-cyan hover:underline flex items-center gap-1 font-semibold"
                              >
                                {expandedReasonMap[msg.id] ? 'Hide Reason' : 'Why this model?'}
                                {expandedReasonMap[msg.id] ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                              </button>
                            )}
                          </div>

                          {/* TOKEN USAGE & COST SECTION (directly below every assistant response) */}
                          <div className="pt-2.5 border-t border-navy-800/60 space-y-2 text-[11px] font-mono text-slate-400">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-300 font-sans">
                                Token Usage &amp; Cost
                              </span>
                              <span className="text-[10px] text-slate-400">
                                Provider: <strong className="text-slate-200 uppercase">{msg.provider || 'N/A'}</strong> • Cache:{' '}
                                <strong className={msg.cache_hit ? 'text-emerald-400' : 'text-slate-300'}>
                                  {msg.cache_hit ? 'HIT' : 'MISS'}
                                </strong>
                              </span>
                            </div>

                            {msg.cache_hit ? (
                              <div className="text-[11px] text-emerald-400">
                                Input Tokens: <strong>0</strong> | Output Tokens: <strong>0</strong> | Total Tokens: <strong>0</strong> (Served from cache — no new inference)
                              </div>
                            ) : msg.input_tokens == null && msg.output_tokens == null ? (
                              <div className="text-[11px] text-amber-400">Token usage unavailable</div>
                            ) : (
                              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-slate-300">
                                <span>Input Tokens: <strong className="text-white">{msg.input_tokens ?? 0}</strong></span>
                                <span>Output Tokens: <strong className="text-white">{msg.output_tokens ?? 0}</strong></span>
                                <span>Total Tokens: <strong className="text-brand-cyan">{msg.total_tokens ?? ((msg.input_tokens || 0) + (msg.output_tokens || 0))}</strong></span>
                              </div>
                            )}

                            {msg.benchmark_comparison && msg.benchmark_comparison.benchmarks_available && (
                              <div className="space-y-1.5 pt-1">
                                <div className="text-[10px] text-slate-400 font-sans font-semibold">
                                  {msg.benchmark_comparison.is_cached_comparison
                                    ? `Cache-based Hypothetical ${msg.benchmark_comparison.detected_complexity || msg.complexity} Paid Equivalents:`
                                    : `Hypothetical ${msg.benchmark_comparison.detected_complexity || msg.complexity} Paid Equivalents (Not Paid API Calls):`}
                                </div>
                                {Array.isArray(msg.benchmark_comparison.benchmarks) && msg.benchmark_comparison.benchmarks.length > 0 && (
                                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                                    {msg.benchmark_comparison.benchmarks.map((bm) => (
                                      <div key={bm.model_key} className="p-2 rounded-lg bg-navy-950/70 border border-navy-800/80">
                                        <div className="font-sans font-semibold text-slate-200">{bm.display_name}</div>
                                        <div className="text-brand-cyan font-bold">{formatINR(bm.equivalent_cost_inr)}</div>
                                        {bm.estimated_savings_inr != null && (
                                          <div className="text-emerald-400">Est. Savings: {formatINR(bm.estimated_savings_inr)}</div>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            )}
                          </div>

                          {expandedReasonMap[msg.id] && msg.routing_reason && (
                            <div className="mt-2 p-3 rounded-lg bg-navy-950 border border-navy-800 text-[11px] text-slate-300 font-sans leading-relaxed space-y-2">
                              <div>
                                <span className="text-[10px] font-bold uppercase tracking-wider text-brand-cyan block mb-1">
                                  Routing Decision Explanation:
                                </span>
                                {msg.routing_reason}
                              </div>
                              {msg.routing_debug && (
                                <div className="pt-2 border-t border-navy-800/80 grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[10px] font-mono text-slate-400">
                                  <div>Complexity: <span className="text-slate-200">{msg.routing_debug.detected_complexity} ({Math.round((msg.routing_debug.confidence || 0) * 100)}%)</span></div>
                                  <div>Coding Detected: <span className="text-slate-200">{String(msg.routing_debug.coding_detected)}</span></div>
                                  <div>Strategy: <span className="text-slate-200">{msg.routing_debug.routing_strategy}</span></div>
                                  <div>Provider: <span className="text-slate-200">{msg.routing_debug.provider}</span></div>
                                  <div>Tokens: <span className="text-slate-200">{msg.routing_debug.input_tokens} in / {msg.routing_debug.output_tokens} out</span></div>
                                  <div>Cost Status: <span className="text-slate-200">{msg.routing_debug.cost_status}</span></div>
                                  {msg.routing_debug.candidate_models?.length > 0 && (
                                    <div className="sm:col-span-2 truncate" title={msg.routing_debug.candidate_models.join(', ')}>
                                      Candidates: <span className="text-slate-200">{msg.routing_debug.candidate_models.join(', ')}</span>
                                    </div>
                                  )}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      )}
                    </div>

                    {isUser && (
                      <div className="w-8 h-8 rounded-xl bg-navy-800 border border-navy-700 flex items-center justify-center text-slate-200 shrink-0 mt-1 shadow-md">
                        <User className="w-4 h-4" />
                      </div>
                    )}
                  </div>
                );
              })
            )}

            {loading && (
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-brand-blue to-purple-600 flex items-center justify-center text-white shrink-0 mt-1 shadow-md animate-pulse">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="p-4 rounded-2xl bg-navy-900 border border-navy-800 text-xs text-brand-cyan font-mono flex items-center gap-3">
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Evaluating prompt complexity &amp; dispatching to optimal LLM target...</span>
                </div>
              </div>
            )}

            {errorMsg && (
              <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Bottom ChatGPT-style Prompt Input Area */}
          <div
            className="p-4 border-t border-navy-800/80 bg-navy-900/60 backdrop-blur-md"
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            {/* Hidden File/Folder/Image Inputs */}
            <input
              ref={fileInputRef}
              type="file"
              multiple
              className="hidden"
              onChange={(e) => {
                processFiles(e.target.files, 'file');
                e.target.value = '';
              }}
            />
            <input
              ref={folderInputRef}
              type="file"
              webkitdirectory=""
              multiple
              className="hidden"
              onChange={(e) => {
                processFiles(e.target.files, 'folder');
                e.target.value = '';
              }}
            />
            <input
              ref={imageInputRef}
              type="file"
              accept="image/*"
              multiple
              className="hidden"
              onChange={(e) => {
                processFiles(e.target.files, 'image');
                e.target.value = '';
              }}
            />

            <form onSubmit={handleSubmit} className="relative flex flex-col">
              <div
                className={`rounded-2xl bg-navy-950 border transition-colors ${
                  isDragging ? 'border-brand-cyan bg-brand-blue/5' : 'border-navy-800 focus-within:border-brand-blue'
                }`}
              >
                {/* Attachment Previews Bar (inside chat box like ChatGPT) */}
                {attachments.length > 0 && (
                  <div className="flex flex-wrap gap-2 p-3 pb-1 border-b border-navy-800/60">
                    {attachments.map((att) => (
                      <div
                        key={att.id}
                        className="relative group flex items-center gap-2 bg-navy-900 border border-navy-700/80 rounded-xl px-2.5 py-1.5 text-xs text-slate-200"
                      >
                        {att.kind === 'image' ? (
                          <img
                            src={att.previewUrl}
                            alt={att.name}
                            className="w-9 h-9 rounded-lg object-cover border border-navy-700"
                          />
                        ) : att.kind === 'folder' ? (
                          <div className="w-8 h-8 rounded-lg bg-amber-500/15 flex items-center justify-center text-amber-400">
                            <Folder className="w-4 h-4" />
                          </div>
                        ) : (
                          <div className="w-8 h-8 rounded-lg bg-brand-blue/15 flex items-center justify-center text-brand-cyan">
                            <FileText className="w-4 h-4" />
                          </div>
                        )}
                        <div className="max-w-[140px]">
                          <div className="font-semibold truncate text-[11px]">{att.name}</div>
                          <div className="text-[10px] text-slate-400">
                            {att.kind === 'folder'
                              ? `${att.fileCount} files • ${formatBytes(att.size)}`
                              : formatBytes(att.size)}
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => removeAttachment(att.id)}
                          className="ml-1 p-0.5 rounded-full bg-navy-800 hover:bg-rose-500/20 text-slate-400 hover:text-rose-400 transition"
                          title="Remove attachment"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                {/* Textarea */}
                <textarea
                  rows="2"
                  value={inputPrompt}
                  onChange={(e) => setInputPrompt(e.target.value)}
                  onKeyDown={handleKeyDown}
                  onPaste={handlePaste}
                  placeholder={
                    isDragging
                      ? 'Drop files, folders, or images here...'
                      : 'Message OptiRoute AI — attach files, folders, or images (Enter to send, Shift+Enter for newline)...'
                  }
                  className="w-full bg-transparent px-4 pt-3 pb-1 text-xs sm:text-sm text-slate-100 placeholder-slate-500 focus:outline-none resize-none leading-relaxed"
                />

                {/* Bottom Action Bar inside Chat Box (ChatGPT-style +, quick icons, word count, Send) */}
                <div className="flex items-center justify-between px-3 pb-2.5 pt-1">
                  <div className="flex items-center gap-1.5 relative" ref={attachMenuRef}>
                    {/* + Attachment Popover Trigger */}
                    <button
                      type="button"
                      onClick={() => setAttachMenuOpen(prev => !prev)}
                      className="w-8 h-8 rounded-xl bg-navy-900 hover:bg-navy-800 border border-navy-800 text-slate-300 hover:text-white flex items-center justify-center transition"
                      title="Attach files, folders, or images"
                    >
                      <Paperclip className="w-4 h-4" />
                    </button>

                    {/* Quick inline buttons like ChatGPT */}
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="hidden sm:flex items-center gap-1 px-2.5 py-1 rounded-lg bg-navy-900/80 hover:bg-navy-800 border border-navy-800/80 text-[11px] text-slate-300 hover:text-white transition"
                    >
                      <FileText className="w-3.5 h-3.5 text-brand-cyan" />
                      <span>Files</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => folderInputRef.current?.click()}
                      className="hidden sm:flex items-center gap-1 px-2.5 py-1 rounded-lg bg-navy-900/80 hover:bg-navy-800 border border-navy-800/80 text-[11px] text-slate-300 hover:text-white transition"
                    >
                      <Folder className="w-3.5 h-3.5 text-amber-400" />
                      <span>Folders</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => imageInputRef.current?.click()}
                      className="hidden sm:flex items-center gap-1 px-2.5 py-1 rounded-lg bg-navy-900/80 hover:bg-navy-800 border border-navy-800/80 text-[11px] text-slate-300 hover:text-white transition"
                    >
                      <ImageIcon className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Images</span>
                    </button>

                    {/* Attachment Popover Menu */}
                    {attachMenuOpen && (
                      <div className="absolute left-0 bottom-full mb-2 w-56 rounded-2xl bg-navy-900 border border-navy-700/80 shadow-2xl p-1.5 space-y-1 z-50">
                        <button
                          type="button"
                          onClick={() => {
                            setAttachMenuOpen(false);
                            fileInputRef.current?.click();
                          }}
                          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-navy-800 text-xs text-slate-200 transition text-left"
                        >
                          <FileText className="w-4 h-4 text-brand-cyan" />
                          <div>
                            <div className="font-semibold">Upload Files</div>
                            <div className="text-[10px] text-slate-400">Code, PDF, TXT, JSON, CSV</div>
                          </div>
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setAttachMenuOpen(false);
                            folderInputRef.current?.click();
                          }}
                          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-navy-800 text-xs text-slate-200 transition text-left"
                        >
                          <Folder className="w-4 h-4 text-amber-400" />
                          <div>
                            <div className="font-semibold">Upload Folder</div>
                            <div className="text-[10px] text-slate-400">Analyze entire directory</div>
                          </div>
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setAttachMenuOpen(false);
                            imageInputRef.current?.click();
                          }}
                          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl hover:bg-navy-800 text-xs text-slate-200 transition text-left"
                        >
                          <ImageIcon className="w-4 h-4 text-emerald-400" />
                          <div>
                            <div className="font-semibold">Upload Images</div>
                            <div className="text-[10px] text-slate-400">PNG, JPG, WebP, SVG</div>
                          </div>
                        </button>
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-2.5">
                    <span className="text-[10px] text-slate-500 font-mono hidden sm:inline">
                      {routingMode === 'auto' ? 'Auto-Select Active' : `Manual: ${manualTier}`} • {inputPrompt.split(/\s+/).filter(Boolean).length} words
                    </span>
                    <button
                      type="submit"
                      disabled={(!inputPrompt.trim() && attachments.length === 0) || loading}
                      className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-blue hover:bg-blue-600 disabled:opacity-40 disabled:hover:bg-brand-blue text-white font-bold text-xs shadow-md shadow-brand-blue/20 transition group"
                    >
                      <span>Send</span>
                      <Send className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
                    </button>
                  </div>
                </div>
              </div>
            </form>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
