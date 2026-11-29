"""
AI Summarization Engine
Uses Hugging Face Transformers (BART) for abstractive summarization,
with intelligent extractive summarization for CPU/fallback and variable length text.
"""

import logging
import math
import re

logger = logging.getLogger(__name__)

# Safe sentence tokenizer with regex fallback
def split_sentences(text: str) -> list:
    try:
        import nltk
        from nltk.tokenize import sent_tokenize
        sents = sent_tokenize(text)
        if sents:
            return sents
    except Exception:
        pass
    # Reliable regex sentence splitter fallback
    sents = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sents if s.strip()]


# ─── Summary length presets & ratios ──────────────────────────────────────────
LENGTH_CONFIG = {
    'short':  {'max_length': 80,  'min_length': 20, 'ratio': 0.35},
    'medium': {'max_length': 150, 'min_length': 40, 'ratio': 0.55},
    'long':   {'max_length': 280, 'min_length': 80, 'ratio': 0.75},
}

BART_MAX_WORDS = 700


class TextSummarizer:
    """Wraps Hugging Face summarization pipeline with dynamic scaling and extractive fallback."""

    def __init__(self):
        self.pipeline = None
        self.model_loaded = False
        self._load_model()

    # ------------------------------------------------------------------ load
    def _load_model(self):
        try:
            from transformers import pipeline
            logger.info("Attempting to load facebook/bart-large-cnn ...")
            self.pipeline = pipeline(
                'summarization',
                model='facebook/bart-large-cnn',
                device=-1  # CPU
            )
            self.model_loaded = True
            logger.info("BART model loaded successfully.")
        except Exception as e:
            logger.warning(f"BART model not loaded ({e}). Using optimized extractive summarizer.")
            self.pipeline = None
            self.model_loaded = False

    # --------------------------------------------------------------- public
    def summarize(self, text: str, length: str = 'medium') -> dict:
        """
        Summarize *text* (minimum 30 words) and return result with metadata.
        """
        cleaned = self._clean_text(text)
        words_in = len(cleaned.split())
        config = LENGTH_CONFIG.get(length, LENGTH_CONFIG['medium'])

        if self.pipeline and self.model_loaded:
            summary = self._bart_summarize(cleaned, config, length)
        else:
            summary = self._extractive_summarize(cleaned, config, length)

        words_out = len(summary.split())
        reduction = round((1 - words_out / max(words_in, 1)) * 100, 1)

        # Safety: ensure non-negative reduction
        if reduction < 0:
            reduction = 0.0

        return {
            'summary': summary,
            'original_words': words_in,
            'summary_words': words_out,
            'reduction_percent': reduction,
        }

    # ---------------------------------------------------------- BART helpers
    def _bart_summarize(self, text: str, config: dict, length_opt: str) -> str:
        """Dynamic length-aware BART summarization."""
        words = text.split()
        if len(words) <= BART_MAX_WORDS:
            return self._run_bart(text, config, len(words))

        # Split into chunks for large documents
        chunks = self._split_into_chunks(text, BART_MAX_WORDS)
        chunk_summaries = [self._run_bart(c, {'max_length': 100, 'min_length': 30, 'ratio': 0.5}, len(c.split())) for c in chunks]
        combined = ' '.join(chunk_summaries)

        if len(combined.split()) > BART_MAX_WORDS:
            combined = ' '.join(combined.split()[:BART_MAX_WORDS])
        return self._run_bart(combined, config, len(combined.split()))

    def _run_bart(self, text: str, config: dict, word_count: int) -> str:
        try:
            # Dynamically bound target length according to input size
            ratio = config.get('ratio', 0.55)
            target_max = max(18, min(config['max_length'], int(word_count * ratio)))
            target_min = max(8, min(config['min_length'], int(target_max * 0.45)))
            if target_min >= target_max:
                target_min = max(5, target_max - 5)

            result = self.pipeline(
                text,
                max_length=target_max,
                min_length=target_min,
                do_sample=False,
                truncation=True,
            )
            return result[0]['summary_text'].strip()
        except Exception as e:
            logger.error(f"BART inference error: {e}")
            return self._extractive_summarize(text, config)

    # ----------------------------------------------------- Extractive engine
    def _extractive_summarize(self, text: str, config: dict, length_opt: str = 'medium') -> str:
        """
        TF-IDF sentence ranking with proportional selection.
        Works effectively on text ranging from 30 words to thousands of words.
        """
        from collections import Counter

        try:
            from nltk.corpus import stopwords
            stop_words = set(stopwords.words('english'))
        except Exception:
            stop_words = {
                'the', 'is', 'in', 'at', 'of', 'on', 'and', 'a', 'an', 'to', 'it', 'for',
                'with', 'as', 'by', 'that', 'this', 'are', 'was', 'were', 'be', 'from',
                'or', 'but', 'not', 'have', 'has', 'had', 'which', 'its', 'their', 'they'
            }

        sentences = split_sentences(text)
        if not sentences:
            return text[:400]

        total_words = len(text.split())
        ratio = config.get('ratio', 0.55)

        # Word frequency analysis
        all_words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        filtered_words = [w for w in all_words if w not in stop_words]
        freq = Counter(filtered_words)

        if freq:
            max_freq = max(freq.values())
            weights = {w: v / max_freq for w, v in freq.items()}
        else:
            weights = {}

        # Sentence scoring based on word significance + position boost
        scores = {}
        for idx, sent in enumerate(sentences):
            sent_words = re.findall(r'\b[a-zA-Z]{3,}\b', sent.lower())
            if not sent_words:
                scores[sent] = 0
                continue
            base_score = sum(weights.get(w, 0.1) for w in sent_words) / math.sqrt(len(sent_words))
            # First and last sentences generally carry higher semantic weight
            position_bonus = 1.2 if (idx == 0 or idx == len(sentences) - 1) else 1.0
            scores[sent] = base_score * position_bonus

        # Determine target sentences and words
        num_sentences = len(sentences)
        if num_sentences <= 1:
            # Single long sentence: extract key clause if lengthy
            words = sentences[0].split()
            if len(words) > 35:
                # Truncate at natural clause punctuation (comma/semicolon)
                parts = re.split(r'[,;]\s+', sentences[0])
                if len(parts) >= 2:
                    return ', '.join(parts[:max(1, len(parts)-1)]) + '.'
            return sentences[0]

        # Ensure summary selects fewer sentences than original
        max_sents = max(1, min(num_sentences - 1, math.ceil(num_sentences * ratio)))
        target_words = max(15, min(config['max_length'], int(total_words * ratio)))

        ranked = sorted(sentences, key=lambda s: scores.get(s, 0), reverse=True)

        selected, current_words = [], 0
        for sent in ranked:
            wc = len(sent.split())
            if len(selected) >= max_sents:
                break
            if selected and (current_words + wc > target_words * 1.25):
                break
            selected.append(sent)
            current_words += wc

        if not selected:
            selected = [ranked[0]]

        # Preserve natural chronological sentence order
        ordered = [s for s in sentences if s in selected]
        return ' '.join(ordered)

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
        sentences = split_sentences(text)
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
