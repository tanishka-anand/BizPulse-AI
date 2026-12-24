# BizPulse AI

**AI-Powered Business Intelligence and Decision Support Platform**

BizPulse AI transforms business data into actionable insights through interactive dashboards, business analytics, natural-language SQL, AI-assisted analysis and automated reporting.

## Project Overview

BizPulse AI is a business intelligence application designed to help users explore operational and financial performance, identify patterns, understand business metrics and support data-driven decisions.

The platform combines Python-based analytics, DuckDB, interactive visualisations and an AI-powered analyst interface.

## Key Features

### 1. Overview
- Business KPI monitoring.
- Revenue and profitability analysis.
- Product and category performance.
- Store-level performance.
- Inventory overview.
- Interactive analytical filters.

### 2. Intelligence
- Business performance insights.
- Profitability analysis.
- Inventory risk analysis.
- Product and category analysis.
- Year-over-year comparisons.
- Anomaly identification.

### 3. Recommendations
- Data-driven business recommendations.
- Identification of potential business risks.
- Prioritised recommendations based on analytical findings.

### 4. Reports
- Business performance reporting.
- Automated report generation.
- PDF report generation and download.

### 5. AI Analyst
- Natural-language business questions.
- AI-assisted SQL generation.
- Database query execution.
- Business data analysis and explanations.
- Structured query results.

## Live Application

**Try BizPulse AI:** [Launch the Live Application](https://bizpulse-ai-t3nnxeatfzennzrxuza4xf.streamlit.app/)

Explore interactive business dashboards, AI-powered insights, inventory analysis, natural-language SQL querying, and automated reports.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Application framework | Streamlit |
| Data processing | Pandas, NumPy |
| Analytical database | DuckDB |
| Data visualisation | Plotly |
| SQL validation | SQLGlot |
| AI integration | Groq |
| PDF generation | ReportLab |
| Excel support | OpenPyXL |

## Project Structure

```text
BizPulse-AI/
│
├── app/
│   ├── main.py
│   ├── database.py
│   ├── chatbot.py
│   ├── llm.py
│   ├── query_engine.py
│   ├── sql_generator.py
│   ├── sql_engine.py
│   ├── report_generator.py
│   ├── report_pdf.py
│   │
│   ├── pages/
│   │   ├── overview.py
│   │   ├── intelligence.py
│   │   ├── recommendations.py
│   │   ├── reports.py
│   │   └── ai_analyst.py
│   │
│   └── shared/
│       └── components.py
│
├── data/
│   └── bizpulse.duckdb
│
├── reports/
├── tests/
├── .streamlit/
│   └── config.toml
│
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites
- Python 3.12
- Git
- A Groq API key for AI-powered functionality

### 1. Clone the repository

```bash
git clone https://github.com/tanishka-anand/BizPulse-AI.git
cd BizPulse-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Never commit API keys or secret credentials to GitHub.

### 5. Run the application

```bash
python -m streamlit run app/main.py
```

The application will open in your browser.

## Database

BizPulse AI uses DuckDB as its analytical database.

The application database is located at:

```text
data/bizpulse.duckdb
```

The database contains the processed business dataset used by the application's analytics and SQL query engine.

Raw source datasets are not required for normal application execution once the database has been prepared.

## Testing

Run the automated test suite:

```bash
python -m pytest
```

Compile the application:

```bash
python -m compileall -q app
```

## Data and Methodology Considerations

- Revenue calculations based on product list prices and units sold should be interpreted as estimated revenue, not necessarily realised transaction revenue.
- Inventory figures represent the available inventory snapshot and do not establish historical demand.
- Identified anomalies and recommendations are analytical signals that require business validation.
- Business insights should be interpreted in the context of the dataset's coverage and assumptions.

## Security

- API credentials are stored in environment variables.
- `.env` is excluded from version control.
- Streamlit secrets are excluded from version control.
- The application database is maintained separately from the raw source files.

## Project Status

BizPulse AI is an independently developed, ongoing business intelligence platform. It is actively being developed and enhanced with AI-powered analytics, business insights, natural-language SQL querying and automated reporting.

## Author

**Tanishka Anand**

GitHub: https://github.com/tanishka-anand

---

*BizPulse AI — Intelligence for better business decisions.*
