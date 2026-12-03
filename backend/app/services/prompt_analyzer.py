import re
from typing import Dict, Any, List

class PromptAnalyzerService:
    REASONING_KEYWORDS = [
        "why", "explain", "reason", "derive", "architect", "design", "proof", 
        "compare", "contrast", "analyze", "evaluate", "optimize", "tradeoff",
        "trade-off", "implications", "consequences", "strategy", "formulate",
        "critique", "debate", "justify", "assess", "hypothesize", "differ",
        "difference", "differences", "versus", " vs ", "pros and cons"
    ]
    CODE_KEYWORDS = [
        "code", "function", "class", "script", "bug", "error", "exception",
        "html", "css", "implement", "refactor", "debug", "compile", "syntax",
        "algorithm", "data structure", "api", "endpoint", "middleware",
        "fallback", "routing engine", "monitoring"
    ]
    # Language names that signal code ONLY when combined with action words
    CODE_LANGUAGE_NAMES = [
        "python", "javascript", "typescript", "react", "sql", "c++", "rust",
        "java", "golang", "ruby", "swift", "kotlin", "scala", "php", "perl",
        "haskell", "node.js", "django", "flask", "fastapi", "vue", "angular"
    ]
    CODE_ACTION_WORDS = [
        "write", "create", "build", "implement", "make", "develop", "code",
        "fix", "debug", "refactor", "optimize", "convert", "transform",
        "generate", "script", "program", "function", "class", "method",
        "module", "component", "deploy", "configure", "set up", "setup"
    ]
    CONSTRAINT_KEYWORDS = [
        "must", "should not", "limit to", "maximum", "minimum", "in json", 
        "formatted as", "bullet points", "strictly", "no more than",
        "at most", "at least", "exactly", "word limit", "character limit",
        "in the format", "step by step", "line by line"
    ]
    CREATIVE_KEYWORDS = [
        "story", "poem", "essay", "write a letter", "narrative", "fiction",
        "dialogue", "blog post", "article", "creative"
    ]
    MATH_KEYWORDS = [
        "calculate", "compute", "solve", "equation", "integral", "derivative",
        "probability", "statistics", "matrix", "vector", "proof", "theorem"
    ]

    def analyze(self, prompt: str) -> Dict[str, Any]:
        prompt_clean = prompt.strip()
        words = re.findall(r'\w+', prompt_clean)
        word_count = len(words)
        char_length = len(prompt_clean)
        
        # Improved token estimation (~1.3 tokens per word for English)
        estimated_tokens = max(1, int(word_count * 1.3))
        
        lower_prompt = prompt_clean.lower()
        
        has_question = "?" in prompt_clean or any(
            w in lower_prompt for w in ["what", "who", "where", "when", "how", "why"]
        )
        
        # Improved code detection: word-boundary matching so 'capital' doesn't match 'api'
        def _has_keyword(keywords: List[str]) -> bool:
            for k in keywords:
                if re.search(r'(?<!\w)' + re.escape(k.strip()) + r'(?!\w)', lower_prompt):
                    return True
            return False

        has_direct_code_keyword = _has_keyword(self.CODE_KEYWORDS)
        has_code_block = "```" in prompt_clean
        has_language_with_action = _has_keyword(self.CODE_LANGUAGE_NAMES) and _has_keyword(self.CODE_ACTION_WORDS)
        has_code_request = has_direct_code_keyword or has_code_block or has_language_with_action
        
        requires_reasoning = _has_keyword(self.REASONING_KEYWORDS)
        has_constraints = _has_keyword(self.CONSTRAINT_KEYWORDS)
        has_creative = _has_keyword(self.CREATIVE_KEYWORDS)
        has_math = _has_keyword(self.MATH_KEYWORDS)
        
        sentence_count = len(re.split(r'[.!?]+', prompt_clean))
        sentence_count = max(1, sentence_count if prompt_clean[-1] not in ".!?" else sentence_count - 1)
        
        # Extract prominent keywords (improved stopword filtering)
        stopwords = {
            "there", "where", "about", "would", "could", "should", "their",
            "these", "those", "which", "being", "having", "doing", "going",
            "every", "other", "after", "before", "between", "through", "under",
            "above", "below", "again", "further", "still", "while", "during"
        }
        keywords = list(set([
            w.lower() for w in words 
            if len(w) > 4 and w.lower() not in stopwords
        ]))[:8]

        # Compute a composite complexity signal for downstream use
        complexity_signals = sum([
            has_code_request,
            requires_reasoning,
            has_constraints,
            has_creative,
            has_math,
            word_count > 50,
            word_count > 100,
            sentence_count > 3,
        ])

        return {
            "length": char_length,
            "word_count": word_count,
            "estimated_tokens": estimated_tokens,
            "has_question": has_question,
            "has_code_request": has_code_request,
            "requires_reasoning": requires_reasoning,
            "has_constraints": has_constraints,
            "has_creative": has_creative,
            "has_math": has_math,
            "sentence_count": sentence_count,
            "keywords": keywords,
            "complexity_signals": complexity_signals
        }

prompt_analyzer_service = PromptAnalyzerService()
