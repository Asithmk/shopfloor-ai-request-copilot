# 🏭 ShopFloor AI Request Copilot

**AI-assisted manufacturing IT request analysis, requirements structuring and routing with human-in-the-loop approval.**

An independent portfolio prototype demonstrating how AI can help structure incoming production IT requests, identify missing information, recommend responsible teams and support human review.

> **Project status:** Working prototype  
> **Data:** Synthetic example requests  
> **Purpose:** Educational and portfolio project — not affiliated with BMW or any other manufacturer.

---

## 1. Overview

Production environments generate IT requests involving workstation connectivity, barcode scanners, manufacturing applications, access management and data systems.

Unstructured requests can make it difficult for IT teams to understand the issue, assess its urgency, identify missing information and determine ownership.

The ShopFloor AI Request Copilot explores how an LLM-powered workflow can support this process.

Users submit a production IT request. The system analyses the description and generates structured recommendations, which a human reviewer can validate before approval.

## 2. Key Features

### AI-assisted request analysis
- Analyses incoming production IT requests using the Groq API.
- Uses an OpenAI-compatible SDK interface.
- Provides rule-based fallback analysis if the LLM is unavailable.
- Classifies requests into manufacturing IT categories.
- Recommends priority and responsible teams.

### Requirements structuring
- Generates concise request summaries.
- Extracts structured requirements.
- Identifies missing information.
- Suggests clarification questions.
- Recommends next steps.
- Generates proposed acceptance criteria.

### Similarity-based duplicate detection
- Compares incoming requests with existing requests.
- Identifies potentially similar submissions.
- Allows users to save or cancel a submission after reviewing matches.

### Human-in-the-loop review
- Allows reviewers to validate AI recommendations.
- Supports category, priority and team corrections.
- Records reviewer names, comments, decisions and timestamps.
- Supports Pending, Approved and Changes Requested decisions.

### Audit history and reporting
- Maintains a persistent SQLite review history.
- Preserves multiple decisions for the same request.
- Provides a request register CSV export.
- Provides a complete review audit history CSV export.

### Request management
- Displays request overview and dashboard metrics.
- Tracks request status.
- Stores requests and review decisions persistently.

## 3. Application Workflow

```mermaid
flowchart TD
    A[Production IT Request] --> B[Duplicate Detection]
    B --> C[AI Request Analysis]
    C --> D[Classification and Priority]
    D --> E[Requirements Structuring]
    E --> F[Missing Information and Next Steps]
    F --> G[Human Review]
    G --> H{Review Decision}
    H -->|Approved| I[Approved Recommendation]
    H -->|Changes Requested| J[Correction Required]
    H -->|Pending| K[Awaiting Review]
    I --> L[Audit History]
    J --> L
    K --> L
    L --> M[CSV Export]
```

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and processing |
| Streamlit | Interactive web interface |
| Groq API | LLM-powered request analysis |
| OpenAI-compatible SDK | API communication |
| SQLite | Persistent request and audit storage |
| Pandas | Data handling and CSV exports |
| Pytest | Automated testing |

## 5. Request Categories

The prototype supports:

- Network & Connectivity
- Production Application
- Hardware & Workstation
- Data & Reporting
- Access & Identity
- Automation & Integration
- General IT Request

Suggested routing teams include Network Operations, Manufacturing Applications, Workplace / Shop Floor Support, Data & Analytics, Identity & Access Management and IT Automation & Integration.

## 6. Example Use Case

**Incoming request:** Intermittent connection at assembly workstation.

An operator reports that the Ethernet connection at workstation 14 disconnects several times during each shift, delaying assembly operations.

The system can recommend:

| Field | Example result |
|---|---|
| Category | Network & Connectivity |
| Priority | High |
| Responsible team | Network Operations |
| Business area | Assembly |

The AI-generated recommendations can then be checked and approved by a human reviewer.

## 7. Project Structure

```text
shopfloor-ai-request-copilot/
│
├── app.py
├── analyzer.py
├── storage.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── data/
│   ├── sample_requests.json
│   └── requests.db
│
└── tests/
    └── test_analyzer.py
```

The SQLite database is generated and maintained locally. Do not commit API keys or private configuration files.

## 8. Installation and Setup

### Requirements

- Python 3.10 or later
- A Groq API key (optional; rule-based fallback is available)

### Clone the repository

```bash
git clone https://github.com/Asithmk/shopfloor-ai-request-copilot.git
cd shopfloor-ai-request-copilot
```

### Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows**
```bash
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
OPENAI_MODEL=openai/gpt-oss-120b
```

Keep `.env` private and never commit your API key.

### Run the application

```bash
streamlit run app.py
```

## 9. Testing

Run the automated tests:

```bash
python -m pytest -q
```

The analyzer tests validate core request-analysis behaviour.

## 10. Screenshots

Add screenshots of the following application views:

1. Main dashboard and request metrics
2. New request submission
3. AI-generated request analysis
4. Request board
5. Human review and approval
6. Audit history and CSV export

Store screenshots in a `screenshots/` directory and reference them here.

Example:

```markdown
![Dashboard](screenshots/dashboard.png)
![AI Analysis](screenshots/ai-analysis.png)
![Human Review](screenshots/human-review.png)
![Audit History](screenshots/audit-history.png)
```

## 11. Limitations

This is an independent educational prototype using synthetic data.

- No connection to real manufacturing environments.
- No integration with Jira or ServiceNow.
- No production-system or factory-network integration.
- Reviewer names are manually entered and are not authenticated identities.
- AI recommendations require human validation.
- LLM availability depends on the configured API and its usage limits.

The audit history records decisions saved through the application's review workflow. It is not a tamper-proof enterprise audit system.

## 12. Future Improvements

- Jira or ServiceNow integration.
- More advanced semantic duplicate detection.
- Configurable routing rules.
- Role-based reviewer authentication.
- Improved audit integrity and access controls.
- Evaluation of classification accuracy using a labelled test dataset.
- Deployment and monitoring.

## 13. Author

**Asith MK**  
B.Sc. Information Engineering Student  
Technical University of Munich (TUM)

Interested in:
- Artificial Intelligence and LLM applications
- Requirements Engineering
- Manufacturing IT
- Cloud Computing
- Data Engineering and Automation

[GitHub](https://github.com/Asithmk)

---

*Built as an independent portfolio project to explore AI-assisted requirements analysis and human-centred workflow automation in manufacturing IT.*
