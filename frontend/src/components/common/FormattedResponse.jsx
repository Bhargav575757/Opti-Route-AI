import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSanitize, { defaultSchema } from 'rehype-sanitize';
import rehypeHighlight from 'rehype-highlight';
import 'highlight.js/styles/github-dark.css';
import { Copy, Check } from 'lucide-react';

// Allow highlight.js className attributes (e.g. language-python, hljs-keyword) safely
const sanitizeSchema = {
  ...defaultSchema,
  attributes: {
    ...defaultSchema.attributes,
    code: [...(defaultSchema.attributes?.code || []), ['className']],
    span: [...(defaultSchema.attributes?.span || []), ['className']],
    pre: [...(defaultSchema.attributes?.pre || []), ['className']],
  },
};

// Strip decorative emojis from prose only, strictly preserving fenced & inline code
const stripDecorativeEmojisOutsideCode = (text) => {
  if (!text) return '';
  const emojiRegex = /\p{Extended_Pictographic}/gu;
  const parts = text.split(/(```[\s\S]*?```|`[^`\n]+`)/g);
  return parts
    .map((part, idx) => (idx % 2 === 1 ? part : part.replace(emojiRegex, '')))
    .join('')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
};

function CodeBlock({ className, children, ...props }) {
  const [copied, setCopied] = useState(false);
  const match = /language-(\w+)/.exec(className || '');
  const lang = match ? match[1] : 'code';

  const extractText = (node) => {
    if (typeof node === 'string') return node;
    if (Array.isArray(node)) return node.map(extractText).join('');
    if (node?.props?.children) return extractText(node.props.children);
    return '';
  };

  const handleCopyCode = () => {
    const raw = extractText(children).replace(/\n$/, '');
    navigator.clipboard.writeText(raw);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="my-3 rounded-xl overflow-hidden border border-navy-700/80 bg-[#0d1117] shadow-md">
      <div className="flex items-center justify-between px-3.5 py-1.5 bg-navy-900/90 border-b border-navy-800 text-[11px] font-mono text-slate-400">
        <span className="uppercase tracking-wider font-semibold text-brand-cyan">{lang}</span>
        <button
          type="button"
          onClick={handleCopyCode}
          className="flex items-center gap-1 px-2 py-0.5 rounded bg-navy-800 hover:bg-navy-700 text-slate-300 hover:text-white transition"
        >
          {copied ? (
            <>
              <Check className="w-3 h-3 text-emerald-400" />
              <span className="text-emerald-400">Copied</span>
            </>
          ) : (
            <>
              <Copy className="w-3 h-3" />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <pre className="p-3.5 overflow-x-auto text-xs sm:text-[13px] leading-relaxed font-mono m-0">
        <code className={className} {...props}>
          {children}
        </code>
      </pre>
    </div>
  );
}

export default function FormattedResponse({ content }) {
  const cleaned = stripDecorativeEmojisOutsideCode(content);

  return (
    <div className="formatted-markdown text-sm text-slate-200 leading-relaxed break-words space-y-2">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[[rehypeSanitize, sanitizeSchema], rehypeHighlight]}
        components={{
          h1: ({ children }) => (
            <h1 className="text-lg sm:text-xl font-bold text-white mt-4 mb-2 tracking-tight border-b border-navy-800/80 pb-1.5">
              {children}
            </h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-base sm:text-lg font-bold text-white mt-4 mb-2 tracking-tight">
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-sm sm:text-base font-semibold text-brand-cyan mt-3 mb-1.5">
              {children}
            </h3>
          ),
          h4: ({ children }) => (
            <h4 className="text-sm font-semibold text-slate-100 mt-2.5 mb-1">
              {children}
            </h4>
          ),
          p: ({ children }) => (
            <p className="my-2 leading-relaxed text-slate-200">{children}</p>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold text-white">{children}</strong>
          ),
          em: ({ children }) => (
            <em className="italic text-slate-200">{children}</em>
          ),
          ul: ({ children }) => (
            <ul className="list-disc pl-5 my-2 space-y-1.5 text-slate-200 marker:text-brand-cyan">
              {children}
            </ul>
          ),
          ol: ({ children }) => (
            <ol className="list-decimal pl-5 my-2 space-y-1.5 text-slate-200 marker:text-brand-cyan marker:font-semibold">
              {children}
            </ol>
          ),
          li: ({ children }) => (
            <li className="leading-relaxed pl-1">{children}</li>
          ),
          blockquote: ({ children }) => (
            <blockquote className="my-2.5 border-l-3 border-brand-cyan/70 bg-navy-950/60 pl-3.5 pr-3 py-2 rounded-r-lg text-slate-300 italic">
              {children}
            </blockquote>
          ),
          hr: () => <div className="my-3" aria-hidden="true" />,
          a: ({ href, children }) => (
            <a
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="text-brand-cyan hover:underline font-medium"
            >
              {children}
            </a>
          ),
          table: ({ children }) => (
            <div className="my-3 overflow-x-auto rounded-xl border border-navy-800 bg-navy-950/70">
              <table className="w-full text-left border-collapse text-xs sm:text-sm">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-navy-900/90 text-slate-100 border-b border-navy-800">
              {children}
            </thead>
          ),
          tbody: ({ children }) => (
            <tbody className="divide-y divide-navy-800/70">{children}</tbody>
          ),
          tr: ({ children }) => (
            <tr className="hover:bg-navy-900/40 transition-colors">{children}</tr>
          ),
          th: ({ children }) => (
            <th className="px-3.5 py-2.5 font-semibold text-brand-cyan whitespace-nowrap">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="px-3.5 py-2 text-slate-200 align-top">{children}</td>
          ),
          pre: ({ children }) => <>{children}</>,
          code: ({ inline, className, children, ...props }) => {
            const isBlock = !inline && (className || String(children).includes('\n'));
            if (isBlock) {
              return (
                <CodeBlock className={className} {...props}>
                  {children}
                </CodeBlock>
              );
            }
            return (
              <code
                className="px-1.5 py-0.5 mx-0.5 rounded bg-navy-800/90 border border-navy-700/70 text-brand-cyan font-mono text-[12px]"
                {...props}
              >
                {children}
              </code>
            );
          },
        }}
      >
        {cleaned}
      </ReactMarkdown>
    </div>
  );
}
