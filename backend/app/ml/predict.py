import os
import joblib
import logging
from typing import Tuple, Dict, Any

logger = logging.getLogger("optiroute.ml")

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model", "complexity_model.pkl")

_model_cache = None

ALGORITHMIC_KEYWORDS = [
    "binary search", "merge sort", "quicksort", "dynamic programming", "recursion",
    "time complexity", "space complexity", "without sorting", "second-largest",
    "second largest", "linked list", "binary tree", "graph", "dfs", "bfs",
    "decorator", "rate limiter", "token bucket", "lru cache", "thread safety",
    "middleware", "crud", "rest api", "graphql", "unit test", "pytest",
    "sql query", "joins", "pipeline", "scikit-learn", "gradient descent",
    "logistic regression", "random forest", "cap theorem", "solid principles"
]

COMPLEX_SYSTEM_KEYWORDS = [
    "distributed", "microservices", "fault tolerance", "load balancing",
    "enterprise", "rag system", "hybrid search", "reranking", "hallucination",
    "multi-provider", "multi-region", "active-active", "consensus", "raft",
    "cqrs", "event sourcing", "compiler", "zero-trust", "kubernetes operator",
    "backpropagation", "kkt conditions", "high-frequency", "1m tps", "scalability"
]


def get_model():
    global _model_cache
    if _model_cache is None:
        if os.path.exists(MODEL_PATH):
            try:
                _model_cache = joblib.load(MODEL_PATH)
                logger.info("ML complexity model loaded successfully.")
            except Exception as e:
                logger.warning(f"Could not load ML model: {e}")
                _model_cache = None
    return _model_cache


def predict_complexity(prompt: str, nlp_features: Dict[str, Any]) -> Tuple[str, float]:
    """
    Predicts prompt complexity: SIMPLE, MODERATE, COMPLEX.
    Evaluates reasoning, algorithmic difficulty, number of steps, and technical requirements
    rather than classifying every coding prompt as MODERATE.
    Returns (complexity_label, confidence_score)
    """
    model = get_model()
    ml_label = None
    ml_confidence = 0.0

    if model:
        try:
            probs = model.predict_proba([prompt])[0]
            classes = list(model.classes_)
            max_idx = probs.argmax()
            ml_label = str(classes[max_idx])
            ml_confidence = float(probs[max_idx])
        except Exception as e:
            logger.warning(f"Error during ML prediction: {e}")

    prompt_lower = prompt.lower()
    word_cnt = nlp_features.get("word_count", 0)
    requires_reasoning = nlp_features.get("requires_reasoning", False)
    has_code = nlp_features.get("has_code_request", False)
    has_constraints = nlp_features.get("has_constraints", False)
    has_math = nlp_features.get("has_math", False)
    complexity_signals = nlp_features.get("complexity_signals", 0)

    has_algorithmic = any(k in prompt_lower for k in ALGORITHMIC_KEYWORDS)
    complex_hits = sum(1 for k in COMPLEX_SYSTEM_KEYWORDS if k in prompt_lower)

    # ── 1. High-confidence COMPLEX patterns ──
    if word_cnt > 100 and complexity_signals >= 3:
        return ("COMPLEX", round(max(ml_confidence, 0.93), 2))

    if requires_reasoning and has_code and has_constraints:
        return ("COMPLEX", round(max(ml_confidence, 0.92), 2))

    if complex_hits >= 2 or (complex_hits >= 1 and (requires_reasoning or "build" in prompt_lower or "design" in prompt_lower or "architect" in prompt_lower)):
        return ("COMPLEX", round(max(ml_confidence, 0.91), 2))

    # ── 2. High-confidence MODERATE patterns (algorithmic / multi-step / comparison) ──
    if has_algorithmic:
        return ("MODERATE", round(max(ml_confidence, 0.88), 2))

    # ── 3. Simple non-coding or basic coding exercises ──
    if word_cnt < 12 and not requires_reasoning and not has_code and not has_math and not has_constraints:
        return ("SIMPLE", round(max(ml_confidence, 0.90), 2))

    # ── 4. ML model prediction ──
    if ml_label and ml_confidence >= 0.45:
        boosted_confidence = ml_confidence
        if ml_label == "COMPLEX" and complexity_signals >= 2:
            boosted_confidence = min(0.98, ml_confidence + 0.10)
        elif ml_label == "MODERATE" and (has_code or requires_reasoning):
            boosted_confidence = min(0.98, ml_confidence + 0.08)
        elif ml_label == "SIMPLE" and not has_algorithmic and complex_hits == 0 and word_cnt < 30:
            boosted_confidence = min(0.98, ml_confidence + 0.06)
        return (ml_label, round(boosted_confidence, 2))

    # ── 5. Fallback heuristics ──
    if has_code and (requires_reasoning or has_constraints):
        return ("COMPLEX", 0.80)
    if has_algorithmic or requires_reasoning or has_math:
        return ("MODERATE", 0.78)
    if word_cnt < 25:
        return ("SIMPLE", 0.82)
    elif word_cnt < 80:
        return ("MODERATE", 0.75)
    else:
        return ("COMPLEX", 0.78)
