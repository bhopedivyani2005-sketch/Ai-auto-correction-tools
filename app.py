"""
app.py
------
Flask backend + REST API for the AI Auto-Correction Tools web application.

Routes
    GET  /              -> serve the web interface
    POST /api/correct   -> JSON {"text": "..."}  ->  correction result
    GET  /api/status    -> engine / model status
"""

from flask import Flask, request, jsonify, render_template

import corrector
import ml_corrector

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/correct", methods=["POST"])
def api_correct():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    if not text.strip():
        return jsonify({"error": "No text provided."}), 400
    result = corrector.correct_text(text)
    return jsonify(result)


@app.route("/api/status")
def api_status():
    return jsonify({
        "ml": ml_corrector.status(),
        "languagetool": corrector._HAS_LT,
    })


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5050))
    print(f"AI Auto-Correction Tools — starting server on http://127.0.0.1:{port}")
    print("Grammar AI model:", ml_corrector.MODEL_NAME,
          "(loads on first correction request)")
    app.run(host="0.0.0.0", port=port, debug=False)
