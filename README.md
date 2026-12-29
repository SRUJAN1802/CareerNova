# CareerNova

### AI-Powered Resume and Placement Preparation System

CareerNova is an intelligent placement preparation platform that helps students analyze their resumes, identify skill gaps, improve their professional profiles, and prepare for interviews through personalized AI-driven guidance.

## Features

- **Dynamic Resume Analysis:** Extracts resume sections, competencies, projects, strengths and weaknesses without predefined section templates.
- **Resume Scoring:** Evaluates resume quality using transparent scoring criteria.
- **Career Recommendations:** Recommends suitable job roles based on resume evidence.
- **Job Matching:** Compares resumes against job descriptions and identifies potential skill gaps.
- **Resume Optimization:** Suggests personalized improvements and applies user-approved changes.
- **GitHub Integration:** Analyzes public repositories and recommends relevant projects for resume inclusion.
- **Interview Preparation:** Dynamically generates technical, coding, aptitude and HR interview questions.
- **Answer Evaluation:** Evaluates interview responses and provides personalized feedback.
- **Study Resources:** Generates learning resources based on identified skills, skill gaps and interview performance.
- **Preparation Roadmap:** Creates personalized daily study schedules.
- **Progress Tracker:** Monitors learning activities, completed tasks and study time.
- **Report Generation:** Generates downloadable PDF resumes and placement preparation reports.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| Streamlit | Interactive user interface |
| CrewAI | AI agent framework |
| Google Gemini | Large language model |
| Gemini API | AI-powered content generation |
| SQLite | Data storage and persistence |
| GitHub REST API | Repository analysis |
| ReportLab | PDF generation |
| Git and GitHub | Version control |

## AI Agents

| Agent | Responsibility |
|---|---|
| Resume Analyst | Dynamic resume extraction and evaluation |
| Career Advisor | Career recommendations and skill gap analysis |
| Resume Optimizer | Personalized resume improvements |
| GitHub Analyst | Repository analysis and project recommendations |
| Interview Coach | Personalized interview question generation |
| Adaptive Interview Agent | Answer evaluation and adaptive preparation |
| Placement Strategist | Personalized placement guidance |
| Resource Agent | Learning resource generation |
| Roadmap Agent | Personalized preparation schedules |

## System Architecture

```mermaid
flowchart TD
    A[Student] --> B[CareerNova Streamlit Interface]
    B --> C[Resume Analysis]
    C --> D[Career Recommendations]
    D --> E[Job Matching and Skill Gap Analysis]
    C --> F[Resume Optimization]
    C --> G[GitHub Project Analysis]
    E --> H[Personalized Interview Preparation]
    G --> H
    H --> I[Answer Evaluation]
    I --> J[Personalized Study Resources]
    E --> J
    J --> K[Preparation Roadmap]
    K --> L[Progress Tracker]
    L --> M[Dashboard and Reports]
    F --> M
    G --> M

    C <--> N[SQLite Database]
    H <--> N
    J <--> N
    K <--> N
    L <--> N
```

## Project Structure

```text
PrepNPlace/
│
├── agents/
│   ├── resume_agent.py
│   ├── career_agent.py
│   ├── optimizer_agent.py
│   ├── github_analysis.py
│   ├── interview_agent.py
│   ├── adaptive_interview_agent.py
│   ├── placement_agent.py
│   ├── resource_agent.py
│   └── roadmap_agent.py
│
├── modules/
│   ├── career_module.py
│   ├── optimizer_module.py
│   ├── github_module.py
│   ├── interview_module.py
│   ├── resource_module.py
│   ├── roadmap_module.py
│   ├── progress_module.py
│   └── report_module.py
│
├── utils/
│   ├── resume_parser.py
│   ├── resume_scoring.py
│   ├── resume_optimizer.py
│   ├── job_scoring.py
│   ├── github_client.py
│   ├── interview_scoring.py
│   ├── question_diversity.py
│   ├── progress_scoring.py
│   └── pdf_generator.py
│
├── app.py
├── config.py
├── crew.py
├── database.py
├── career_database.py
├── optimizer_database.py
├── github_database.py
├── interview_database.py
├── resource_database.py
├── roadmap_database.py
├── progress_database.py
├── test_system.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/SRUJAN1802/PrepNPlace.git
cd PrepNPlace
```

### 2. Create a Python environment

```bash
conda create -n prepnplace python=3.12 -y
conda activate prepnplace
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using
`.env.example` as a reference.

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

Obtain a Gemini API key from
[Google AI Studio](https://aistudio.google.com/apikey).

Use a Gemini model supported by your API configuration.

A GitHub token is optional for public repository analysis.

Never commit actual API keys or credentials to GitHub.

### 5. Run the application

```bash
streamlit run app.py
```

Open CareerNova in your browser:

http://localhost:8501

## Application Workflow

1. Upload a PDF or DOCX resume.
2. Review and approve extracted resume information.
3. Generate a dynamic resume analysis.
4. Explore suitable career recommendations.
5. Compare the resume against a target job description.
6. Identify potential skill gaps and approve resume improvements.
7. Analyze GitHub projects and approve relevant integrations.
8. Practice personalized interview questions.
9. Evaluate answers and identify learning priorities.
10. Generate personalized learning resources.
11. Create a preparation roadmap based on available study time.
12. Track preparation progress.
13. Download optimized resumes and placement reports.

## Key Highlights

- No predefined resume section templates.
- No fixed interview question bank.
- Resume and job-specific preparation guidance.
- Adaptive preparation based on interview performance.
- Human approval before applying resume improvements.
- Persistent storage using SQLite.
- Transparent resume scoring and job compatibility criteria.

## Testing

Run the system integration checks:

```bash
python test_system.py
```

Test Gemini connectivity:

```bash
python test_gemini.py
```

Individual test scripts are also included for resume analysis,
career recommendations, GitHub integration, interview preparation,
resume optimization and PDF generation.

## Limitations

- New AI-generated results depend on Gemini API availability.
- GitHub repository retrieval is subject to API rate limits.
- AI-generated recommendations require human review.
- Resume quality and job compatibility scores are internal
  estimates, not actual employer ATS scores.
- Previously saved results remain available through local
  database persistence, provided the database is retained.

## Future Enhancements

- Multi-LLM fallback architecture.
- Voice-based mock interviews.
- Coding execution and automated evaluation.
- Company-specific placement preparation.
- User authentication and multi-user support.
- Cloud deployment enhancements.

## Author

**Kamidi Srujan**

M.Tech – VNR Vignana Jyothi Institute of Engineering and Technology

GitHub: [SRUJAN1802](https://github.com/SRUJAN1802)
