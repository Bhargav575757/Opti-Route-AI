import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import { promptService } from '../services/promptService';
import { 
  MessageSquare, 
  ThumbsUp, 
  ThumbsDown, 
  Star, 
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';

export default function Feedback() {
  const [feedbackList, setFeedbackList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [ratingFilter, setRatingFilter] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const fetchFeedback = async () => {
    setLoading(true);
    try {
      const data = await promptService.getFeedback();
      setFeedbackList(data);
    } catch (err) {
      console.error("Feedback fetch error:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFeedback();
  }, []);

  const positiveCount = feedbackList.filter(f => f.rating === 1).length;
  const negativeCount = feedbackList.filter(f => f.rating === -1).length;
  const totalCount = feedbackList.length;
  const satisfactionRate = totalCount > 0 ? Math.round((positiveCount / totalCount) * 100) : 100;

  const filteredList = feedbackList.filter(f => {
    const matchesRating = ratingFilter === 'ALL' || 
      (ratingFilter === 'POSITIVE' && f.rating === 1) ||
      (ratingFilter === 'NEGATIVE' && f.rating === -1);
    const matchesSearch = !searchQuery ||
      (f.request_id && f.request_id.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (f.comment && f.comment.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (f.model && f.model.toLowerCase().includes(searchQuery.toLowerCase()));
    return matchesRating && matchesSearch;
  });

  return (
    <DashboardLayout 
      title="User Feedback & Response Sentiment" 
      subtitle="Audit user satisfaction ratings, response quality benchmarks, and accuracy comments"
    >
      <div className="space-y-6 max-w-6xl mx-auto">
        {/* Sentiment Summary Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Satisfaction Score</span>
            <div className="flex items-center gap-2">
              <h3 className="text-2xl font-extrabold text-white font-mono tracking-tight">{satisfactionRate}%</h3>
              <span className="text-xs font-semibold text-emerald-400">Positive</span>
            </div>
            <p className="text-xs text-slate-400">Based on user ratings</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Positive Ratings</span>
            <div className="flex items-center gap-2">
              <h3 className="text-2xl font-extrabold text-emerald-400 font-mono tracking-tight">{positiveCount}</h3>
              <ThumbsUp className="w-4 h-4 text-emerald-400" />
            </div>
            <p className="text-xs text-slate-400">Accurate &amp; cost-effective</p>
          </div>

          <div className="p-5 rounded-2xl bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 shadow-lg space-y-1">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Negative Ratings</span>
            <div className="flex items-center gap-2">
              <h3 className="text-2xl font-extrabold text-rose-400 font-mono tracking-tight">{negativeCount}</h3>
              <ThumbsDown className="w-4 h-4 text-rose-400" />
            </div>
            <p className="text-xs text-slate-400">Flagged for auto-escalation</p>
          </div>
        </div>

        {/* Filter Bar */}
        <div className="p-4 rounded-2xl bg-navy-900/80 border border-navy-800/80 backdrop-blur-xl flex flex-wrap items-center justify-between gap-4 shadow-lg">
          <div className="flex items-center gap-2">
            {['ALL', 'POSITIVE', 'NEGATIVE'].map(tab => (
              <button
                key={tab}
                type="button"
                onClick={() => setRatingFilter(tab)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                  ratingFilter === tab
                    ? 'bg-brand-blue text-white shadow-sm'
                    : 'bg-navy-950 text-slate-400 hover:text-white border border-navy-800'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <div className="relative w-64">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search feedback..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-navy-950 border border-navy-800 rounded-xl pl-8 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-brand-blue"
              />
            </div>
            <button
              onClick={fetchFeedback}
              className="p-2 rounded-xl bg-navy-950 border border-navy-800 text-slate-400 hover:text-white transition"
              title="Refresh feedback"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Audit Table */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 shadow-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse min-w-[700px]">
              <thead>
                <tr className="border-b border-navy-800/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider">
                  <th className="py-2.5 px-3">Sentiment</th>
                  <th className="py-2.5 px-3">Request ID</th>
                  <th className="py-2.5 px-3">Model</th>
                  <th className="py-2.5 px-3">Quality Score</th>
                  <th className="py-2.5 px-3">User Comment</th>
                  <th className="py-2.5 px-3 text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800/50 text-slate-300 font-medium">
                {filteredList.length === 0 ? (
                  <tr>
                    <td colSpan="6" className="py-10 text-center text-slate-500">
                      No feedback entries found.
                    </td>
                  </tr>
                ) : (
                  filteredList.map((fb) => (
                    <tr key={fb.id} className="hover:bg-navy-850/50 transition">
                      <td className="py-3 px-3 font-semibold">
                        {fb.rating === 1 ? (
                          <span className="flex items-center gap-1.5 text-emerald-400 text-xs">
                            <ThumbsUp className="w-3.5 h-3.5" /> Positive (+1)
                          </span>
                        ) : (
                          <span className="flex items-center gap-1.5 text-rose-400 text-xs">
                            <ThumbsDown className="w-3.5 h-3.5" /> Negative (-1)
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-3 font-mono text-[11px] text-brand-cyan">
                        {fb.request_id}
                      </td>
                      <td className="py-3 px-3 font-mono text-slate-300">
                        {fb.model || 'multi-model'}
                      </td>
                      <td className="py-3 px-3 font-mono text-emerald-400 font-bold">
                        {fb.quality_score ? `${fb.quality_score}%` : 'PASS'}
                      </td>
                      <td className="py-3 px-3 text-slate-300 italic max-w-xs truncate">
                        {fb.comment || '—'}
                      </td>
                      <td className="py-3 px-3 text-slate-400 font-mono text-[10px] text-right">
                        {fb.created_at ? new Date(fb.created_at).toLocaleDateString() : 'Recent'}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
