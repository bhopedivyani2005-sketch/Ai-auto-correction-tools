"""
corrector.py
------------
Core correction engine for the AI Auto-Correction Tools project.

Pipeline:  Input Text  ->  Tokenise & Preprocess  ->  Spell Check (edit distance)
           ->  Grammar / Context Check  ->  Rank & Apply  ->  Highlight Changes  ->  Output

Spelling   : pyspellchecker (dictionary + Levenshtein edit distance)
Grammar    : 1) AI/ML  -> Transformer (T5) GEC model via HuggingFace  [primary]
             2) language_tool_python                                  [fallback]
             3) built-in confusion / context rules                    [fallback]
Real-word  : handled by the Transformer / LanguageTool; rules cover common cases.
"""

import re
import difflib

from spellchecker import SpellChecker

# --- AI/ML engine (Transformer T5 GEC via HuggingFace) -------------------------
# This is the primary, context-aware grammar corrector. Loaded lazily.
import ml_corrector

# language_tool_python is an optional secondary engine (needs Java).
try:
    import language_tool_python
    _LT = language_tool_python.LanguageTool("en-US")
    _HAS_LT = True
except Exception:
    _LT = None
    _HAS_LT = False


# Common real-word / grammar confusions handled without any heavy model.
# Each rule: (compiled regex, replacement).  \b = word boundary, case-insensitive
# where it makes sense.  These are intentionally conservative.
_CONFUSION_RULES = [
    (r"\bi\b", "I"),                                   # lowercase personal pronoun
    (r"\bteh\b", "the"),
    (r"\brecieve\b", "receive"),
    (r"\bdefinately\b", "definitely"),
    (r"\boccured\b", "occurred"),
    (r"\buntill\b", "until"),
    (r"\bthankyou\b", "thank you"),
    (r"\balot\b", "a lot"),
    (r"\bcant\b", "can't"),
    (r"\bdont\b", "don't"),
    (r"\bwont\b", "won't"),
    (r"\bim\b", "I'm"),
    (r"\bive\b", "I've"),
    (r"\bthier\b", "their"),
]

# Context rules that look at the following word (regex with a captured group).
_CONTEXT_RULES = [
    # "a" / "an" before a vowel sound
    (re.compile(r"\ba\s+([aeiouAEIOU]\w*)"), r"an \1"),
    (re.compile(r"\ban\s+([^aeiouAEIOU\s]\w*)"), r"a \1"),
    # doubled words: "the the" -> "the"
    (re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE), r"\1"),
]

_spell = SpellChecker(distance=2)

# Words we never want the spell checker to "correct" (keep as-is).
_PROTECTED = {"ai", "nlp", "api", "ui", "flask", "python"}

_WORD_RE = re.compile(r"[A-Za-z']+")


def _match_case(source: str, candidate: str) -> str:
    """Make the correction follow the capitalisation of the original word."""
    if source.isupper():
        return candidate.upper()
    if source[:1].isupper():
        return candidate[:1].upper() + candidate[1:]
    return candidate


def spell_correct(text: str):
    """Correct misspelled words using dictionary + edit distance.
    Returns (corrected_text, list_of_changes)."""
    changes = []

    def _fix(match):
        word = match.group(0)
        low = word.lower()
        # skip protected terms, very short tokens, words with apostrophes handled later
        if low in _PROTECTED or len(low) <= 1:
            return word
        if low in _spell:                      # already a valid word
            return word
        candidate = _spell.correction(low)
        if candidate and candidate != low:
            fixed = _match_case(word, candidate)
            changes.append({"type": "Spelling", "from": word, "to": fixed})
            return fixed
        return word

    corrected = _WORD_RE.sub(_fix, text)
    return corrected, changes


def _apply_regex_rules(text: str):
    """Apply the built-in confusion + context rules. Returns (text, changes)."""
    changes = []

    for pattern, repl in _CONFUSION_RULES:
        def _sub(m):
            orig = m.group(0)
            new = re.sub(pattern, repl, orig, flags=re.IGNORECASE)
            new = _match_case(orig, new) if new.lower() == new else new
            if new != orig:
                changes.append({"type": "Grammar", "from": orig, "to": new})
            return new
        text = re.sub(pattern, _sub, text, flags=re.IGNORECASE)

    for regex, repl in _CONTEXT_RULES:
        def _sub2(m):
            orig = m.group(0)
            new = regex.sub(repl, orig)
            if new != orig:
                changes.append({"type": "Grammar", "from": orig.strip(), "to": new.strip()})
            return new
        text = regex.sub(_sub2, text)

    return text, changes


def grammar_correct(text: str):
    """Correct grammar / real-word errors.
    Priority: 1) AI/ML Transformer model  2) LanguageTool  3) built-in rules.
    Returns (corrected_text, list_of_changes)."""

    # 1) AI/ML Transformer (T5) GEC model -------------------------------------
    ml_out, ml_ok = ml_corrector.correct(text)
    if ml_ok and ml_out:
        # derive word-level changes between input and model output
        changes = _diff_changes(text, ml_out, "Grammar (AI)")
        return ml_out, changes

    # 2) LanguageTool ---------------------------------------------------------
    if _HAS_LT:
        matches = _LT.check(text)
        changes = []
        for m in matches:
            if m.replacements:
                bad = text[m.offset:m.offset + m.errorLength]
                good = m.replacements[0]
                changes.append({"type": "Grammar", "from": bad, "to": good,
                                "message": m.message})
        corrected = language_tool_python.utils.correct(text, matches)
        return corrected, changes

    # 3) Fallback: regex-based rules ------------------------------------------
    return _apply_regex_rules(text)


def _diff_changes(before: str, after: str, label: str):
    """Build a change list from word-level differences between two strings."""
    o, c = before.split(), after.split()
    sm = difflib.SequenceMatcher(None, o, c)
    changes = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        frm = " ".join(o[i1:i2])
        to = " ".join(c[j1:j2])
        if frm or to:
            changes.append({"type": label, "from": frm or "—", "to": to or "—"})
    return changes


def _tidy_spacing(text: str) -> str:
    """Fix spacing around punctuation and capitalise sentence starts."""
    text = re.sub(r"\s+([.,!?;:])", r"\1", text)        # no space before punctuation
    text = re.sub(r"([.,!?;:])([^\s])", r"\1 \2", text)  # space after punctuation
    text = re.sub(r"\s{2,}", " ", text).strip()

    # capitalise first letter of each sentence
    def _cap(m):
        return m.group(1) + m.group(2).upper()
    text = re.sub(r"(^|[.!?]\s+)([a-z])", _cap, text)
    return text


def build_highlight(original: str, corrected: str) -> str:
    """Return HTML showing deletions (red) and insertions (green) at word level."""
    o_words = original.split()
    c_words = corrected.split()
    sm = difflib.SequenceMatcher(None, o_words, c_words)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out.append(" ".join(o_words[i1:i2]))
        elif tag == "replace":
            out.append('<span class="del">' + " ".join(o_words[i1:i2]) + "</span>")
            out.append('<span class="ins">' + " ".join(c_words[j1:j2]) + "</span>")
        elif tag == "delete":
            out.append('<span class="del">' + " ".join(o_words[i1:i2]) + "</span>")
        elif tag == "insert":
            out.append('<span class="ins">' + " ".join(c_words[j1:j2]) + "</span>")
    return " ".join(p for p in out if p)


def correct_text(text: str) -> dict:
    """Full pipeline. Returns a dict with corrected text, changes, highlight and stats."""
    original = text.strip()
    if not original:
        return {"original": "", "corrected": "", "changes": [],
                "highlight": "", "stats": {"words": 0, "spelling": 0, "grammar": 0}}

    # 1) spelling
    after_spell, spell_changes = spell_correct(original)
    # 2) grammar / context
    after_grammar, grammar_changes = grammar_correct(after_spell)
    # 3) tidy spacing & capitalisation
    final = _tidy_spacing(after_grammar)

    changes = spell_changes + grammar_changes
    highlight = build_highlight(original, final)

    if ml_corrector.AVAILABLE:
        engine = f"AI/ML Transformer ({ml_corrector.MODEL_NAME})"
    elif _HAS_LT:
        engine = "LanguageTool"
    else:
        engine = "Built-in rules"

    stats = {
        "words": len(original.split()),
        "spelling": len(spell_changes),
        "grammar": len(grammar_changes),
        "engine": engine,
    }
    return {"original": original, "corrected": final, "changes": changes,
            "highlight": highlight, "stats": stats}


if __name__ == "__main__":
    demo = "i recieve teh mesage yestrday and it was definately a grammer mistke."
    import json
    print(json.dumps(correct_text(demo), indent=2))
