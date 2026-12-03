import React, { useState } from 'react';
import { ThumbsUp, ThumbsDown, Zap, Clock, Cpu, Check } from 'lucide-react';
import { promptService } from '../../services/promptService';
import FormattedResponse from '../common/FormattedResponse';

export default function ResponseCard({ result }) {
  const [feedbackSent, setFeedbackSent] = useState(null);

  if (!result) return null;

  const handleRating = async (rating) => {
    try {
      await promptService.submitFeedback({
        request_id: result.request_id,
        rating,
        comment: null
      });
      setFeedbackSent(rating);
    } catch (e) {
      console.error("Feedback error:", e);
    }
  };

  return (
    <div className="bg-navy-900/90 border border-navy-800 rounded-xl p-6 space-y-4 shadow-lg">
      {/* Header Info Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-800/80 pb-4">
        <div className="flex items-center gap-3">
          <span className="text-xs font-bold text-slate-400 uppercase">FINAL GENERATED RESPONSE</span>
          <span className="px-3 py-1 rounded-md text-xs font-semibold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 flex items-center gap-1.5 font-mono">
            <Cpu className="w-3.5 h-3.5" />
            {result.final_model}
          </span>
          {result.cache_hit && (
            <span className="px-2.5 py-0.5 rounded text-xs font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 flex items-center gap-1">
              <Zap className="w-3.5 h-3.5" /> CACHED
            </span>
          )}
        </div>

        {/* Metrics Pill Grid */}
        <div className="flex items-center gap-4 text-xs font-mono text-slate-300">
          <div className="flex items-center gap-1" title="Latency">
            <Clock className="w-3.5 h-3.5 text-brand-cyan" />
            <span>{Math.round(result.latency_ms)}ms</span>
          </div>
          <div className="flex items-center gap-1 text-emerald-400 font-semibold font-mono" title="Cost Saved in INR">
            <span>₹</span>
            <span>Saved ₹{((result.cost_saved_inr || (result.cost_saved * 83.50)) || 0).toFixed(4)}</span>
          </div>
          <div className="text-slate-400">
            Tokens: <span className="text-white">{result.total_tokens}</span>
          </div>
        </div>
      </div>

      {/* Model Selection & Why Reason Box */}
      {result.routing_reason && (
        <div className="bg-navy-950/90 border border-brand-blue/30 rounded-lg p-3.5 space-y-1">
          <div className="flex items-center gap-2 text-xs font-bold text-brand-cyan uppercase tracking-wider">
            <span>Why {result.final_model} was chosen:</span>
            <span className="px-2 py-0.5 rounded bg-brand-blue/20 text-brand-cyan text-[10px] font-mono">{result.complexity}</span>
          </div>
          <p className="text-xs text-slate-300 leading-relaxed font-sans">
            {result.routing_reason}
          </p>
        </div>
      )}

      {/* Main Response Output Box */}
      <div className="bg-navy-950/80 border border-navy-800/80 rounded-lg p-5 font-sans text-sm text-slate-200 leading-relaxed">
        <FormattedResponse content={result.response} />
      </div>

      {/* Feedback Widget */}
      <div className="flex items-center justify-between pt-2">
        <div className="text-xs text-slate-400">
          Was this response accurate and cost-effective?
        </div>

        <div className="flex items-center gap-2">
          {feedbackSent !== null ? (
            <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1">
              <Check className="w-3.5 h-3.5" /> Feedback recorded!
            </span>
          ) : (
            <>
              <button
                type="button"
                onClick={() => handleRating(1)}
                className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-emerald-500/20 text-slate-300 hover:text-emerald-400 border border-navy-700 hover:border-emerald-500/40 text-xs font-semibold transition"
              >
                <ThumbsUp className="w-3.5 h-3.5" /> Good Response
              </button>
              <button
                type="button"
                onClick={() => handleRating(-1)}
                className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-rose-500/20 text-slate-300 hover:text-rose-400 border border-navy-700 hover:border-rose-500/40 text-xs font-semibold transition"
              >
                <ThumbsDown className="w-3.5 h-3.5" /> Poor Response
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
