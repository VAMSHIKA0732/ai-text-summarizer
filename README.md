# 🤖 AI-Powered Text Summarizer

> **B.Tech Artificial Intelligence & Machine Learning — Internship Project**

A production-ready, full-stack web application that uses **Facebook BART-Large-CNN** (via Hugging Face Transformers) to automatically summarize text, articles, and documents into concise, meaningful summaries.

---

## 📸 Features at a Glance

| Feature | Description |
|---|---|
| 🧠 **AI Summarization** | Abstractive summaries using BART (facebook/bart-large-cnn) |
| 📄 **Document Upload** | Supports PDF, DOCX, and TXT files |
| 📏 **Length Control** | Short / Medium / Long summary options |
| 📋 **Copy & Download** | One-click copy or download as TXT |
| 🕐 **History** | SQLite-backed summary history with pagination |
| 🌙 **Dark Mode** | Persistent dark/light theme toggle |
| 📱 **Responsive** | Works on desktop, tablet, and mobile |
| 📊 **Word Stats** | Original / summary word count + % reduction |

---

## 🏗️ Technology Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript (Vanilla) |
| **Backend** | Python 3.10+, Flask 3.0 |
| **AI / NLP** | Hugging Face Transformers, BART-Large-CNN |
| **Text Processing** | NLTK (tokenization, extractive fallback) |
| **File Handling** | PyPDF2 (PDF), python-docx (DOCX) |
| **Database** | SQLite 3 |

---

## 📁 Project Structure

```
ai-text-summarizer/
│
├── backend/
│   ├── app.py              ← Flask application & all API routes
│   ├── summarizer.py       ← BART summarization engine + extractive fallback
│   ├── document_handler.py ← PDF / DOCX / TXT text extraction
│   └── database.py         ← SQLite ORM for history storage
│
├── templates/
│   └── index.html          ← Single-page application HTML
│
├── static/
│   ├── css/style.css       ← Full responsive stylesheet + dark mode
│   └── js/app.js           ← All frontend logic + API calls
│
├── uploads/                ← Temporary upload storage (auto-cleaned)
├── database/               ← SQLite database file
├── models/                 ← (Cache for downloaded HuggingFace model)
│
├── requirements.txt        ← Python dependencies
├── run.bat                 ← Windows one-click launcher
├── run.sh                  ← Linux / Mac launcher
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.10 or higher** — [Download here](https://www.python.org/downloads/)
- **pip** (included with Python)
- ~4 GB free disk space (for the BART model download on first run)
- Internet connection on first launch (to download the model)

---

### Step 1 — Clone or Download the Project

```bash
# If cloning from Git:
git clone <your-repo-url>
cd ai-text-summarizer

# Or simply navigate into the downloaded folder:
cd "ai-text-summarizer"
```

### Step 2 — Create a Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / Mac
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

> ⏳ This may take a few minutes. PyTorch is included for local CPU inference.

### Step 4 — Run the Application

**Windows:**
```bat
run.bat
```

**Linux / Mac:**
```bash
bash run.sh
```

**Manual:**
```bash
cd backend
python app.py        # Windows
python3 app.py       # Linux / Mac
```

### Step 5 — Open in Browser

Navigate to **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser.

---

## ⚠️ First-Run Model Download

On the **very first summarization request**, the application will automatically download the `facebook/bart-large-cnn` model (~1.6 GB) from Hugging Face.

- This requires an **internet connection** only once.
- Subsequent runs use the locally cached model (much faster).
- The download is handled transparently — just wait for the first summary to complete.
- If the download fails (no internet), the app falls back to an **extractive summarizer** (no model required).

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/summarize/text` | Summarize plain text |
| `POST` | `/api/summarize/document` | Summarize an uploaded file |
| `GET`  | `/api/history` | Get summary history (paginated) |
| `DELETE` | `/api/history/<id>` | Delete a specific summary |
| `DELETE` | `/api/history` | Clear all history |
| `GET`  | `/api/health` | Health check / model status |

### Example — Text Summarization

```bash
curl -X POST http://127.0.0.1:5000/api/summarize/text \
     -H "Content-Type: application/json" \
     -d '{"text": "Your long text here...", "length": "medium"}'
```

**Response:**
```json
{
  "success": true,
  "summary": "Concise AI-generated summary...",
  "original_words": 500,
  "summary_words": 80,
  "reduction_percent": 84.0,
  "length_option": "medium"
}
```

---

## 🎨 UI Sections

1. **Home / Dashboard** — Stats overview, feature cards, how-it-works steps
2. **Text Summarizer** — Paste text, choose length, get AI summary
3. **Document Summarizer** — Upload PDF/DOCX/TXT, extract & summarize
4. **Summary History** — Browse, copy, download, or delete past summaries
5. **About Project** — Tech stack, features, and project info

---

## 🛠️ Troubleshooting

| Issue | Solution |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again in your virtualenv |
| First summary is very slow | Model is downloading (~1.6 GB) — be patient, it's a one-time step |
| `Model Status: Extractive` | BART model hasn't loaded yet, or transformers/torch not installed |
| Port 5000 already in use | Change `port=5000` to another port in `backend/app.py` |
| PDF extraction returns empty | The PDF may contain scanned images — OCR not supported |
| `CORS error` in browser | Make sure the Flask server is running and flask-cors is installed |

---

## 📦 Core Dependencies

```
flask==3.0.3           - Web framework
flask-cors==4.0.1      - Cross-Origin Resource Sharing
transformers==4.41.2   - Hugging Face model library
torch==2.3.1           - PyTorch (CPU inference for BART)
sentencepiece==0.2.0   - Tokenizer for BART
nltk==3.8.1            - Natural Language Toolkit
PyPDF2==3.0.1          - PDF text extraction
python-docx==1.1.2     - DOCX text extraction
Werkzeug==3.0.3        - Flask utilities & file handling
```

---

## 📌 Project Information

- **Project Type:** B.Tech AI & ML Internship Project
- **AI Model:** `facebook/bart-large-cnn` (Bidirectional and Auto-Regressive Transformer)
- **Summarization Type:** Abstractive (generates new sentences, not just extracts)
- **Fallback:** TF-IDF-based extractive summarization (when BART unavailable)
- **Storage:** SQLite (local, no external DB required)

---

## 📄 License

This project is built for educational purposes as part of a B.Tech internship.

---

*Built with ❤️ using Python, Flask, and Hugging Face Transformers.*
