"""
ml_corrector.py
---------------
AI / ML grammar-correction engine using a Transformer (T5) sequence-to-sequence
model from HuggingFace Transformers + PyTorch.

This is the "deep learning" core of the project (as described in the synopsis:
Transformer models such as BERT / T5 / GECToR for context-aware Grammatical Error
Correction). The model treats correction as a translation task:

        "grammar: <incorrect sentence>"  ->  "<corrected sentence>"

The model is loaded lazily (only on first use) so the web app starts instantly.
If transformers/torch or the model weights are not available, `AVAILABLE` stays
False and the main pipeline falls back to LanguageTool / rule-based correction.
"""

import re

# Default public GEC model (T5-based, ~850 MB). Override with env MODEL_NAME.
import os
MODEL_NAME = os.environ.get("GEC_MODEL", "vennify/t5-base-grammar-correction")

AVAILABLE = False          # becomes True once the model is loaded successfully
_tokenizer = None
_model = None
_torch = None
_load_error = None


def _try_import():
    """Check that transformers + torch can be imported (no model download yet)."""
    global _torch
    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM  # noqa: F401
        _torch = torch
        return True
    except Exception as e:                       # pragma: no cover
        global _load_error
        _load_error = f"transformers/torch not installed: {e}"
        return False


def load_model():
    """Load the tokenizer + model once (downloads weights on first run)."""
    global _tokenizer, _model, AVAILABLE, _load_error
    if AVAILABLE:
        return True
    if not _try_import():
        return False
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        _model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
        _model.eval()
        AVAILABLE = True
        return True
    except Exception as e:                       # pragma: no cover
        _load_error = f"could not load model '{MODEL_NAME}': {e}"
        AVAILABLE = False
        return False


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def correct(text: str):
    """Run the Transformer GEC model sentence-by-sentence.
    Returns (corrected_text, available_flag). If the model is not ready the
    original text is returned unchanged with available=False."""
    if not AVAILABLE and not load_model():
        return text, False

    sentences = _SENT_SPLIT.split(text.strip())
    outputs = []
    for sent in sentences:
        if not sent.strip():
            continue
        prompt = "grammar: " + sent
        inputs = _tokenizer([prompt], return_tensors="pt",
                            max_length=256, truncation=True)
        with _torch.no_grad():
            ids = _model.generate(**inputs, max_length=256, num_beams=4,
                                  early_stopping=True)
        fixed = _tokenizer.decode(ids[0], skip_special_tokens=True)
        outputs.append(fixed.strip())
    return " ".join(outputs), True


def status():
    """Human-readable status for the UI / logs."""
    if AVAILABLE:
        return {"ready": True, "model": MODEL_NAME}
    return {"ready": False, "model": MODEL_NAME, "note": _load_error or "not loaded yet"}


if __name__ == "__main__":
    print("Loading model:", MODEL_NAME)
    ok = load_model()
    print("Loaded:", ok, status())
    if ok:
        print(correct("he go to school every day and dont like it"))
