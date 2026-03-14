# FedMed NLP — Federated Fine-Tuning for Medical Text Classification

A full-stack research platform for analyzing the effect of **privacy** and **data diversity** in federated fine-tuning of language models for medical text classification using the **PubMed 200k RCT** dataset.

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   React Frontend                     │
│  Dashboard | New Experiment | Detail | Compare       │
│  Recharts visualizations, live polling               │
└─────────────────┬───────────────────────────────────┘
                  │ HTTP / REST
┌─────────────────▼───────────────────────────────────┐
│                FastAPI Backend                       │
│  /api/v1/experiments  CRUD + background training     │
└──────┬──────────────────────────────┬───────────────┘
       │                              │
┌──────▼──────┐              ┌────────▼────────┐
│  SQLite DB  │              │  FL Engine       │
│  Experiments│              │  FLServer        │
│  Rounds     │              │  FLClient×N      │
│  Results    │              │  FedAvg + Opacus │
│  Stats      │              │  DistilBERT      │
└─────────────┘              └─────────────────┘
```

---

## 🗂️ Project Structure

```
federated-medical-nlp/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── api/
│   │   ├── routes.py            # REST endpoints
│   │   └── schemas.py           # Pydantic request/response models
│   ├── fl/
│   │   ├── server.py            # FLServer — orchestrates rounds
│   │   ├── client.py            # FLClient — local training + DP
│   │   └── data_loader.py       # PubMed loader, IID/Non-IID splits
│   ├── models/
│   │   └── bert_classifier.py   # DistilBERT wrapper, FedAvg
│   └── db/
│       └── models.py            # SQLAlchemy ORM models
│
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   ├── nginx.conf
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       ├── index.css
│       ├── utils/api.js          # Axios API client
│       ├── pages/
│       │   ├── Dashboard.jsx     # Overview + experiment list
│       │   ├── NewExperiment.jsx # Config form + launch
│       │   ├── ExperimentDetail.jsx  # Live progress + charts
│       │   └── Compare.jsx       # Side-by-side comparison
│       └── components/
│           ├── ui/
│           │   ├── Layout.jsx    # Sidebar navigation
│           │   └── Components.jsx # Reusable UI atoms
│           └── charts/
│               ├── TrainingCharts.jsx  # Loss/accuracy curves
│               └── MetricCharts.jsx    # Distribution, confusion matrix
│
├── docker-compose.yml
└── README.md
```

---

## 🚀 Quick Start

### Option 1: Docker Compose (Recommended)

```bash
git clone <repo>
cd federated-medical-nlp
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

### Option 2: Manual Setup

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start server
uvicorn main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend
npm install
npm run dev     # Starts on http://localhost:3000
```

---

## 🔬 Running Experiments

### Experiment Parameters

| Parameter | Description | Values |
|---|---|---|
| `num_clients` | Simulated hospitals | 2–20 |
| `num_rounds` | FL aggregation rounds | 1–50 |
| `data_split` | Distribution strategy | `iid` / `non_iid` |
| `privacy_enabled` | Use DP (Opacus) | true/false |
| `epsilon` | DP privacy budget | 0.1–100 |
| `noise_multiplier` | Gaussian noise σ | 0.1–5.0 |
| `max_grad_norm` | Gradient clip C | 0.1–10 |
| `model_name` | Base model | `distilbert-base-uncased` |

### Suggested Experiment Matrix

```
Exp 1: 5 clients, IID,     no DP     → Baseline FL
Exp 2: 5 clients, Non-IID, no DP     → Data heterogeneity effect
Exp 3: 5 clients, IID,     DP ε=10   → Mild privacy
Exp 4: 5 clients, IID,     DP ε=1    → Strong privacy
Exp 5: 10 clients, Non-IID, DP ε=5   → Combined effect
```

---

## 🧠 FL Algorithm

### FedAvg (McMahan et al., 2017)

```
For each round t:
  1. Server sends global weights W_t to all clients
  2. Each client i trains locally: W_i = LocalSGD(W_t, D_i)
  3. Server aggregates: W_{t+1} = Σ(n_i/N) * W_i
```

### Differential Privacy (Abadi et al., 2016)

```
For each gradient update:
  1. Clip gradients: g̃ = g / max(1, ||g||/C)
  2. Add noise: g̃ = g̃ + N(0, σ²C²I)
  3. Privacy cost tracked via Rényi DP accounting
```

---

## 📊 Dataset: PubMed 200k RCT

5-class sentence classification from medical abstracts:

| Class | Description | Example |
|---|---|---|
| BACKGROUND | Study context | "Randomized controlled trials are..." |
| OBJECTIVE | Research goal | "We aimed to determine whether..." |
| METHODS | Study design | "We enrolled 450 patients with..." |
| RESULTS | Findings | "The treatment group showed..." |
| CONCLUSIONS | Takeaways | "These findings support..." |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Recharts |
| Backend | FastAPI, Uvicorn, Pydantic v2 |
| ML | PyTorch, HuggingFace Transformers |
| Privacy | Opacus (DP-SGD) |
| Database | SQLite (SQLAlchemy ORM) |
| Deployment | Docker, Docker Compose, Nginx |

---

## 📈 API Endpoints

```
POST   /api/v1/experiments         Create + start experiment
GET    /api/v1/experiments         List all experiments
GET    /api/v1/experiments/{id}    Get experiment detail
GET    /api/v1/experiments/{id}/progress  Live progress
GET    /api/v1/experiments/{id}/rounds    All round metrics
DELETE /api/v1/experiments/{id}    Delete experiment
GET    /api/v1/stats/summary       Dashboard stats
```

Full docs at `/docs` (Swagger UI).
