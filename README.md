# NIDAAN
### Grievance Root-Cause Intelligence & Repeat-Complaint Prevention Platform

**Beyond Resolution. Towards Prevention.**

NIDAAN is an AI-powered grievance intelligence platform designed to help government departments identify recurring public-service problems, discover their potential root causes, and prevent repeated complaints through data-driven insights.

Instead of simply tracking whether a complaint has been resolved, NIDAAN focuses on understanding **why the same problem keeps happening**.

---

## 🚀 The Problem

Traditional grievance management systems primarily focus on registering, assigning, and resolving individual complaints.

However, resolving individual complaints does not necessarily eliminate the underlying problem.

For example:
- Citizens repeatedly report water supply disruptions in the same locality.
- Complaints are marked as resolved after temporary arrangements.
- The same issue reappears after a few days.
- The underlying infrastructure or service-delivery problem remains unresolved.

This creates a cycle of recurring complaints and repeated administrative effort.

## 💡 Our Solution

NIDAAN introduces an intelligence layer that analyses grievance data to identify recurring patterns, detect potential root causes, generate actionable recommendations, and monitor the effectiveness of preventive interventions.

### Our Core Workflow

**DETECT → DIAGNOSE → PRIORITISE → ACT → VERIFY**

1. **Detect:** Identify duplicate, similar, and recurring complaints.
2. **Diagnose:** Analyse patterns and identify potential root causes.
3. **Prioritise:** Highlight critical issues based on recurrence, severity, and trends.
4. **Act:** Recommend preventive actions for relevant departments.
5. **Verify:** Measure whether interventions reduce recurring complaints.

---

## ✨ Key Features

### 1. AI-Powered Complaint Analysis
- Analyse grievance descriptions using NLP.
- Support Hindi and English complaint processing.
- Identify similar and near-duplicate complaints.
- Detect recurring patterns across locations and departments.

### 2. Root Cause Intelligence
- Identify potential causes behind recurring complaints.
- Categorise causes into:
  - Asset Failure
  - Capacity Gap
  - Process Gap
  - Staff Resource Gap
  - Information Gap
  - Policy Gap
- Display supporting evidence and confidence levels.
- Allow human verification of AI-generated insights.

### 3. Repeat Complaint Detection
- Identify complaints that reappear after resolution.
- Track recurring issues across locations and services.
- Detect possible temporary or ineffective resolutions.

### 4. Closure Integrity Analysis
- Analyse complaint closure patterns.
- Identify repeated closure remarks.
- Detect possible mismatches between complaints and closure descriptions.
- Highlight signals that may indicate ineffective resolution.

### 5. Geographic Intelligence
- Visualise complaint hotspots across districts and localities.
- Identify geographical concentrations of recurring issues.
- Explore location-based grievance patterns.

### 6. Early Warning System
- Monitor unusual increases in complaint frequency.
- Detect emerging service-delivery problems.
- Generate alerts for potentially critical issues.

### 7. Intervention Management
- Generate preventive action recommendations.
- Track proposed and approved interventions.
- Monitor implementation progress.
- Maintain intervention history.

### 8. Impact Verification
- Compare complaint patterns before and after interventions.
- Measure changes in repeat complaint rates.
- Identify whether previously recurring problems continue.
- Generate analytical reports.

### 9. Role-Based Access Control

NIDAAN provides dedicated interfaces for three user roles:

| Role | Responsibilities |
|---|---|
| Administrator | Platform management, user management, department management, permissions and audit logs |
| Department Official | Complaint investigation, root-cause verification, intervention approval and impact monitoring |
| Analyst | Data preparation, pattern detection, AI analysis and analytical reporting |

A common authentication system provides access to role-specific dashboards with backend-enforced permissions.

---

## 🧠 What Makes NIDAAN Different?

| Traditional Grievance Systems | NIDAAN |
|---|---|
| Focus on individual complaints | Focus on recurring problem patterns |
| Track complaint resolution | Analyse resolution effectiveness |
| Identify complaint categories | Identify potential root causes |
| Respond after complaints occur | Detect emerging problems |
| Close individual tickets | Support preventive interventions |
| Track resolution status | Measure recurrence and intervention impact |

**NIDAAN aims to move grievance management from reactive complaint handling towards proactive problem prevention.**

---

## 🏗️ System Architecture

NIDAAN is designed around four major components:

```text
              GRIEVANCE DATA
                    |
                    ▼
          DATA INGESTION LAYER
          CSV / Excel / API
                    |
                    ▼
          DATA PROCESSING LAYER
          PII Redaction
          Text Normalisation
          Data Validation
                    |
                    ▼
          AI / INTELLIGENCE ENGINE
          NLP & Similarity Detection
          Issue Case Detection
          Root Cause Analysis
          Repeat Complaint Detection
          Early Warning Analysis
                    |
                    ▼
          INTELLIGENCE & ACTION LAYER
          Priority Assessment
          Recommendations
          Intervention Tracking
          Impact Verification
                    |
                    ▼
             NIDAAN DASHBOARD
          Admin | Official | Analyst
```

---

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, TypeScript, Vite |
| Styling | Tailwind CSS, Shadcn UI |
| Icons | Lucide React |
| Charts | Recharts |
| Maps | Leaflet |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI / ML | Python, Scikit-learn |
| NLP | Text Processing, TF-IDF, Cosine Similarity |
| Authentication | JWT, Role-Based Access Control |
| Testing | Pytest |
| Version Control | Git & GitHub |

---

## 📂 Project Structure

```text
NIDAAN/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── assets/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── intelligence/
│   │   └── database/
│   └── requirements.txt
│
├── tests/
│
├── docs/
│
├── .env.example
├── .gitignore
└── README.md
```

*The structure above represents the intended project organisation and should be adjusted to match the actual repository.*

---

## ⚙️ Getting Started

### Prerequisites

Make sure you have installed:

- Node.js (LTS)
- Python 3.11+
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
```

```bash
cd YOUR_REPOSITORY
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Backend Setup

Open another terminal:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

### 4. Environment Configuration

Create a `.env` file using `.env.example` and configure the required environment variables.

Example:

```env
DATABASE_URL=postgresql://username:password@localhost:5432/nidaan
SECRET_KEY=your_secret_key
```

Never commit actual credentials, API keys, or secret values to GitHub.

---

## 🔐 Security & Responsible AI

NIDAAN follows a privacy-first and human-in-the-loop approach.

- Personally identifiable information should be redacted before analysis.
- Access to information is controlled through role-based permissions.
- AI-generated root causes are recommendations, not confirmed facts.
- Human verification is required before official interventions.
- No automated adverse action should be taken against citizens or government officials.
- Sensitive information should not appear in application logs.
- Demonstration datasets should contain synthetic or properly de-identified
