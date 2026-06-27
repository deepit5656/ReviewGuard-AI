# 🔍 ReviewGuard-AI AI

**AI-powered fake product review detection platform with explainable AI, sentiment analysis, trust scoring, and a modern full-stack architecture.**

> Built as a flagship AI/ML portfolio project demonstrating full-stack engineering, NLP, and production-ready machine learning practices.

---

## 🎯 What It Does

ReviewGuard-AI analyses product reviews and tells you:

| Signal | Description |
|---|---|
| **FAKE / GENUINE** | Binary classification with calibrated probability |
| **Confidence Score** | How certain the model is (0–100%) |
| **Trust Score (0–100)** | Multi-signal credibility composite metric |
| **Sentiment** | POSITIVE / NEGATIVE / NEUTRAL (VADER) |
| **Rating Mismatch** | Flags 5-star negative reviews and vice versa |
| **XAI Explanation** | Exact keywords and reasons driving the prediction |
| **Suspicious Flags** | Excessive caps, promotional language, repetition, etc. |
| **Duplicate Detection** | Near-identical review clusters flagged with cosine similarity |

---

## 🏗️ Architecture

```
ReviewGuard-AI/
├── backend/
│   ├── api/                    # FastAPI route handlers
│   │   ├── auth.py             # Register, login, /me
│   │   ├── predict.py          # POST /predict, POST /upload
│   │   ├── analytics.py        # GET /analytics/dashboard, /models
│   │   ├── history.py          # GET/DELETE /history
│   │   ├── health.py           # GET /api/health
│   │   └── dependencies.py     # FastAPI Depends() injection
│   ├── ml/
│   │   ├── preprocessor.py     # NLTK lemmatisation + feature extraction
│   │   ├── sentiment.py        # VADER sentiment + rating consistency
│   │   ├── explainer.py        # XAI via TF-IDF × LinearSVC coefficients
│   │   ├── trust_scorer.py     # Multi-signal Trust Score (0–100)
│   │   ├── duplicate_detector.py  # Cosine similarity duplicate detection
│   │   └── inference.py        # Unified prediction pipeline
│   ├── training/
│   │   └── train.py            # Model training + evaluation + artifact saving
│   ├── models/
│   │   └── schemas.py          # Pydantic v2 request/response schemas
│   ├── services/
│   │   ├── auth_service.py     # JWT + bcrypt auth logic
│   │   └── analysis_service.py # Orchestration: ML + DB
│   ├── database/
│   │   ├── connection.py       # Motor async MongoDB driver
│   │   └── repositories/       # User + Analysis CRUD operations
│   ├── utils/
│   │   ├── config.py           # Pydantic Settings from .env
│   │   ├── logging_config.py   # Rotating file + console logging
│   │   └── helpers.py          # Pure utility functions
│   ├── tests/                  # pytest unit tests
│   └── main.py                 # FastAPI app + lifespan startup/shutdown
├── frontend/
│   └── src/
│       ├── pages/              # Home, Predict, Upload, Dashboard, History, Models, Login, Register
│       ├── components/         # Navbar, PredictionCard, TrustScoreGauge
│       ├── context/            # AuthContext (JWT state)
│       └── services/api.js     # Axios client with interceptors
├── ml_artifacts/               # Trained models (.joblib) + metrics.json
├── requirements.txt
└── .env.example
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- MongoDB (local or Atlas)

### 1. Clone & Setup

```bash
cd ReviewGuard-AI
cp .env.example .env
# Edit .env — set MONGODB_URL if not using localhost
```

### 2. Install Backend Dependencies

```bash
pip install -r requirements.txt
```

### 3. Train the Model

```bash
cd backend
python -m training.train
```

> ⏱️ Takes ~3–8 minutes on CPU. Saves models to `ml_artifacts/`.

### 4. Start the Backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

API docs available at: **http://localhost:8000/docs**

### 5. Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: **http://localhost:5173**

---

## 🔌 REST API

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | No | System health check |
| `POST` | `/api/auth/register` | No | Create account |
| `POST` | `/api/auth/login` | No | Get JWT tokens |
| `GET` | `/api/auth/me` | Yes | Current user profile |
| `POST` | `/api/predict` | Optional | Single review analysis |
| `POST` | `/api/upload` | Optional | CSV batch analysis |
| `GET` | `/api/analytics/dashboard` | Optional | Aggregate stats |
| `GET` | `/api/analytics/models` | No | Model comparison metrics |
| `GET` | `/api/history` | Optional | Paginated prediction history |
| `DELETE` | `/api/history/{id}` | Yes | Delete a record |

### Example: Single Prediction

```bash
curl -X POST http://localhost:8000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "review_text": "Amazing product! Best purchase ever! Highly recommend!!!",
    "rating": 5
  }'
```

Response:
```json
{
  "prediction": "FAKE",
  "confidence": 0.9123,
  "trust_score": 14.5,
  "sentiment": "POSITIVE",
  "sentiment_score": 0.8779,
  "explanation": {
    "top_fake_keywords": ["amazing", "best", "highly", "recommend"],
    "top_genuine_keywords": [],
    "reasons": [
      "The model is highly confident (91%) this review is computer-generated.",
      "Contains 4 promotional or superlative words...",
      "Uses 3 exclamation marks — excessive punctuation is a common fake review signal."
    ],
    "suspicious_flags": [
      {"flag": "Heavy use of promotional / superlative language", "severity": "high"},
      {"flag": "Excessive exclamation marks", "severity": "medium"}
    ],
    "rating_sentiment_mismatch": false
  },
  "word_count": 8
}
```

---

## 🧠 Machine Learning Details

### Models Trained

| Model | Accuracy | F1 Score | ROC-AUC |
|---|---|---|---|
| TF-IDF + LinearSVC ⭐ | ~88.5% | ~88.4% | ~95.1% |
| TF-IDF + Logistic Regression | ~86.2% | ~86.1% | ~93.8% |
| TF-IDF + ComplementNB | ~84.1% | ~84.0% | ~91.2% |

### Why LinearSVC?

- **Fastest** on sparse TF-IDF matrices (no kernel computation)
- **Explainable** — linear coefficients map directly to feature importance
- **CalibratedClassifierCV** wrapping provides calibrated probability scores
- SVM's margin maximisation is particularly effective for text with high-dimensional sparse features

### Trust Score Formula

```
Trust Score = 
  model_genuine_prob × 40     (max 40 pts)
  + sentiment_consistency × 20 (max 20 pts)
  + length_quality × 15        (max 15 pts)
  + lexical_quality × 15       (max 15 pts)
  + flag_absence × 10          (max 10 pts)
  - duplicate_penalty           (up to -15 pts)
```

### XAI Approach

TF-IDF coefficient-based explanation (no LIME dependency):
- `contribution_i = tfidf_score_i × svm_weight_i`
- Positive contributions → push toward FAKE
- Negative contributions → push toward GENUINE
- Top 8 tokens displayed as keyword highlights

---

## 🔒 Security

- Passwords hashed with **bcrypt** (passlib)
- **JWT** authentication with configurable expiry
- Environment variables for all secrets (never hardcoded)
- Input validation via Pydantic v2
- File upload size limit (10 MB)

---

## 🧪 Running Tests

```bash
cd backend
pytest tests/ -v
```

---

## 🔮 Future Scope

- [ ] Sentence-transformers / BERT embedding comparison
- [ ] Real-time WebSocket streaming for batch analysis progress
- [ ] Product URL scraping (Amazon, eBay)
- [ ] Multi-language support
- [ ] Model retraining API endpoint
- [ ] Export results as PDF report
- [ ] Docker + docker-compose deployment

---

## 📋 Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI, Uvicorn, Python 3.10+ |
| Database | MongoDB (Motor async driver) |
| ML | scikit-learn, NLTK, TextBlob |
| Auth | JWT (python-jose), bcrypt (passlib) |
| Frontend | React 18, Vite, Tailwind CSS v4 |
| Charts | Recharts |
| HTTP Client | Axios |
| Validation | Pydantic v2 |
| Logging | Python logging (rotating file handler) |

---

## 📄 License

MIT License — see LICENSE file for details.

---

*ReviewGuard-AI AI — Built for AI/ML internship portfolio demonstration.*
