"""
AI Summarization Engine
Uses Hugging Face Transformers (BART) for abstractive summarization,
with NLTK-based extractive fallback for very long documents.
"""

import logging
import math
import re
import nltk
from nltk.tokenize import sent_tokenize

logger = logging.getLogger(__name__)

# Download required NLTK data on first run
def _ensure_nltk():
    for pkg in ['punkt', 'punkt_tab', 'stopwords']:
        try:
            nltk.data.find(f'tokenizers/{pkg}' if 'punkt' in pkg else f'corpora/{pkg}')
        except LookupError:
            nltk.download(pkg, quiet=True)

_ensure_nltk()

# ─── Summary length presets ──────────────────────────────────────────────────
LENGTH_PRESETS = {
    'short':  {'max_length': 80,  'min_length': 30},
    'medium': {'max_length': 150, 'min_length': 60},
    'long':   {'max_length': 280, 'min_length': 100},
}

# BART can handle at most ~1024 tokens (~750 words). We chunk longer text.
BART_MAX_WORDS = 700


class TextSummarizer:
    """Wraps a Hugging Face summarization pipeline with chunking support."""

    def __init__(self):
        self.pipeline = None
        self.model_loaded = False
        self._load_model()

    # ------------------------------------------------------------------ load
    def _load_model(self):
        try:
            from transformers import pipeline
            logger.info("Loading facebook/bart-large-cnn … (first run may take a few minutes)")
            self.pipeline = pipeline(
                'summarization',
                model='facebook/bart-large-cnn',
                device=-1          # CPU; change to 0 for GPU
            )
            self.model_loaded = True
            logger.info("BART model loaded successfully.")
        except Exception as e:
            logger.warning(f"Could not load BART model: {e}. Falling back to extractive summarizer.")
            self.pipeline = None
            self.model_loaded = False

    # --------------------------------------------------------------- public
    def summarize(self, text: str, length: str = 'medium') -> dict:
        """
        Summarize *text* and return a result dict with metadata.
        """
        cleaned = self._clean_text(text)
        words_in = len(cleaned.split())
        preset = LENGTH_PRESETS.get(length, LENGTH_PRESETS['medium'])

        if self.pipeline and self.model_loaded:
            summary = self._bart_summarize(cleaned, preset)
        else:
            summary = self._extractive_summarize(cleaned, preset)

        words_out = len(summary.split())
        reduction = round((1 - words_out / max(words_in, 1)) * 100, 1)

        return {
            'summary': summary,
            'original_words': words_in,
            'summary_words': words_out,
            'reduction_percent': reduction,
        }

    # ---------------------------------------------------------- BART helpers
    def _bart_summarize(self, text: str, preset: dict) -> str:
        """Chunk-aware BART summarization."""
        words = text.split()
        if len(words) <= BART_MAX_WORDS:
            return self._run_bart(text, preset)

        # Split into chunks, summarize each, then summarize the concat
        chunks = self._split_into_chunks(text, BART_MAX_WORDS)
        chunk_summaries = [self._run_bart(c, {'max_length': 120, 'min_length': 40}) for c in chunks]
        combined = ' '.join(chunk_summaries)

        # Final summary of combined chunk summaries
        if len(combined.split()) > BART_MAX_WORDS:
            combined = ' '.join(combined.split()[:BART_MAX_WORDS])
        return self._run_bart(combined, preset)

    def _run_bart(self, text: str, preset: dict) -> str:
        try:
            result = self.pipeline(
                text,
                max_length=preset['max_length'],
                min_length=preset['min_length'],
                do_sample=False,
                truncation=True,
            )
            return result[0]['summary_text'].strip()
        except Exception as e:
            logger.error(f"BART inference error: {e}")
            return self._extractive_summarize(text, preset)

    # ----------------------------------------------------- Extractive fallback
    def _extractive_summarize(self, text: str, preset: dict) -> str:
        """Simple TF-IDF-inspired extractive summarization."""
        from collections import Counter
        from nltk.corpus import stopwords

        try:
            stop_words = set(stopwords.words('english'))
        except Exception:
            stop_words = set()

        sentences = sent_tokenize(text)
        if not sentences:
            return text[:500]

        # Word frequencies (excluding stop-words)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        freq = Counter(w for w in words if w not in stop_words)
        if not freq:
            return ' '.join(sentences[:3])

        max_freq = max(freq.values())
        freq = {w: v / max_freq for w, v in freq.items()}

        # Score each sentence
        scores = {}
        for sent in sentences:
            sent_words = re.findall(r'\b[a-zA-Z]{3,}\b', sent.lower())
            scores[sent] = sum(freq.get(w, 0) for w in sent_words)

        # Pick top sentences (preserve original order)
        target_words = preset['max_length']
        ranked = sorted(sentences, key=lambda s: scores.get(s, 0), reverse=True)

        selected, word_count = [], 0
        for sent in ranked:
            wc = len(sent.split())
            if word_count + wc > target_words * 1.3:
                break
            selected.append(sent)
            word_count += wc

        # Restore original order
        ordered = [s for s in sentences if s in selected]
        return ' '.join(ordered) if ordered else sentences[0]

    # ---------------------------------------------------------------- utils
    @staticmethod
    def _clean_text(text: str) -> str:
        """Remove excessive whitespace and non-printable characters."""
        text = re.sub(r'\r\n|\r', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'[^\x20-\x7E\n]', '', text)
        return text.strip()

    @staticmethod
    def _split_into_chunks(text: str, max_words: int) -> list:
        """Split text into sentence-aware chunks of at most *max_words* words."""
        sentences = sent_tokenize(text)
        chunks, current, count = [], [], 0
        for sent in sentences:
            wc = len(sent.split())
            if count + wc > max_words and current:
                chunks.append(' '.join(current))
                current, count = [], 0
            current.append(sent)
            count += wc
        if current:
            chunks.append(' '.join(current))
        return chunks
