# 🧠 AI Auto-Correction Tools
### Intelligent Spelling, Grammar & Contextual Text Correction System

A web-based tool that automatically detects and corrects **spelling** and
**grammatical / contextual** errors in text using **NLP + a Transformer (T5) AI model**,
highlights the changes, and lets you copy or download the corrected text — all
processed **locally** on your machine (privacy-friendly).

> **MCA Project-1** · Department of Computer Applications · Medicaps University, Indore
> (Aug–Dec 2026) · Guide: **Himanshu Kaushal**
>
> 👩‍💻 **Gitanjali Kumari Chourasiya** (En25ca5030035) — *Backend*
> 👩‍💻 **Divyani Bhope** (En25ca5030031) — *Frontend*

---

## 📸 Screenshots

**Home page**
![Home page](docs/screenshot-home.png)

**Live correction result** (red = removed, green = corrected)
![Result](docs/screenshot-result.png)

---

## ✨ Features
- ✅ Spelling & typo correction (dictionary + edit distance)
- ✅ Grammar, tense & subject–verb agreement correction (AI model)
- ✅ Context / real-word errors (e.g. *their → there*, *form → from*)
- ✅ Changes highlighted + detailed change list + statistics
- ✅ Copy or download the corrected text
- ✅ 100% local & private — no text sent to external servers

### Correction pipeline
```
Input Text → Tokenise & Preprocess → Spell Check (edit distance)
           → Grammar / Context Check (AI Transformer model)
           → Rank & Apply → Highlight Changes → Display & Copy/Download
```

---

## 🛠️ Tech stack / Dependencies

| Layer | Technology |
|-------|------------|
| Language | **Python 3** (3.8+) |
| Backend / API | **Flask** |
| Frontend | HTML, CSS, JavaScript |
| Spelling | **pyspellchecker** (dictionary + Levenshtein edit distance) |
| **AI / ML grammar** | **HuggingFace Transformers + PyTorch** (T5 GEC model) |
| Tokeniser | **sentencepiece** |
| Fallback grammar | language_tool_python / built-in rules *(optional)* |

**Python packages** (see `requirements.txt`):
```
Flask
pyspellchecker
transformers
torch
sentencepiece
language-tool-python   # optional
```

---

## 🚀 How to run locally (step by step)

### 1. Prerequisites
- **Python 3.8 or higher** installed → check with:
  ```bash
  python3 --version
  ```
- Internet connection on **first run only** (to download the AI model, ~850 MB, cached after that).

### 2. Get the project
```bash
git clone https://github.com/gitanjalikumarichourasiya-prog/ai-auto-correction-tools.git
cd ai-auto-correction-tools
```

### 3. (Recommended) Create a virtual environment
```bash
python3 -m venv venv

# activate it:
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 4. Install the dependencies
```bash
pip install -r requirements.txt
```
> This installs Flask, pyspellchecker, transformers, torch and sentencepiece.
> `torch` is a large download — allow a few minutes the first time.

### 5. Start the server
```bash
python app.py
```
You should see:
```
AI Auto-Correction Tools — starting server on http://127.0.0.1:5050
```

### 6. Open the website
Open your browser and go to:
```
http://127.0.0.1:5050/
```
Type or paste some text, click **✦ Correct Text**, and see the corrections.

> ⏳ The **first** correction loads the AI model (takes a few seconds). After that it is fast.

---

## 🧪 Try these example sentences
| Wrong | Corrected |
|-------|-----------|
| he go to school evry day and dont like it | He goes to school every day and doesn't like it. |
| the childrens is playing in the park and they was very happy | The children are playing in the park and they were very happy. |
| i has recieved you're letter and i will definately reply tommorow | I have received your letter and will definitely reply tomorrow. |

---

## 🔌 API Reference

**`POST /api/correct`**
```json
// request
{ "text": "i recieve teh mesage" }

// response
{
  "original": "...",
  "corrected": "...",
  "changes": [{"type": "Spelling", "from": "recieve", "to": "receive"}],
  "highlight": "<span class='del'>...</span> <span class='ins'>...</span>",
  "stats": {"words": 4, "spelling": 2, "grammar": 1, "engine": "AI/ML Transformer ..."}
}
```

**`GET /api/status`** → AI model / engine readiness.

---

## 📁 Project structure
```
ai-auto-correction-tools/
├── app.py                 # Flask server + REST API
├── corrector.py           # full pipeline: spelling + grammar + diff/highlight
├── ml_corrector.py        # AI/ML Transformer (T5) grammar engine
├── requirements.txt       # dependencies
├── templates/index.html   # web page
├── static/style.css       # styling
├── static/script.js       # frontend logic
└── docs/                  # screenshots
```

---

## 🧰 Troubleshooting
- **Port 5050 already in use?** Run on another port:
  ```bash
  PORT=8000 python app.py      # macOS/Linux
  ```
  (On macOS, port 5000 is used by AirPlay — that's why we use 5050.)
- **AI model not loading / no internet?** The app still works using the built-in
  rule-based grammar fallback (spelling + common fixes).
- **`torch` install is slow?** It's a large library; let it finish once — it's cached afterwards.

---

## 📝 License
Educational project — Medicaps University MCA Project-1.
