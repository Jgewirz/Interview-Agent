# Interview Agent Frontend Prototype

A locally-hosted web interface for testing the AI-powered mock interview platform.

## Quick Start

```bash
# From the interview-agent directory
python run_frontend.py
```

This will:
1. Start the FastAPI server on `http://localhost:8000`
2. Automatically open your browser to the frontend

## Manual Start

```bash
cd interview-agent
uvicorn api.main:app --reload
```

Then open: http://localhost:8000/app

## Features

### Interview Configuration Form
- **10 Industry Sectors**: Technology, Healthcare, Finance, Consulting, Sales, Marketing, HR, Legal, Operations, Education
- **Role Selection**: Dynamic roles based on selected sector
- **Experience Levels**: Intern through Director
- **Question Count**: 3-10 questions per session

### Interview Simulation
- Real-time question display with type badges (Behavioral, Technical, Situational, General)
- Context hints for interviewers
- Follow-up question suggestions
- Timer to track response time
- Rich text input for answers

### Evaluation & Feedback
- **Dimension Scoring**: Communication, Relevance, Depth, Examples, Structure
- **STAR Analysis**: Automatic detection of STAR elements in behavioral answers
- **Instant Feedback**: Strengths and areas for improvement
- **Overall Assessment**: Score (1-5) and performance band

### Session Summary
- Total questions answered
- Average score
- Time spent
- Aggregated strengths and improvement areas
- Recommendations for next steps

## API Endpoints (v2)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v2/sectors` | GET | List all industry sectors |
| `/api/v2/sectors/{slug}/roles` | GET | Get roles for a sector |
| `/api/v2/levels` | GET | List experience levels |
| `/api/v2/interview/start` | POST | Start a new interview session |
| `/api/v2/interview/evaluate` | POST | Evaluate an answer |
| `/api/v2/interview/{id}/summary` | GET | Get session summary |

## Technical Notes

- Pure HTML/CSS/JS frontend (no build step required)
- FastAPI backend with async PostgreSQL
- Questions pulled from database with fallback defaults
- Deterministic scoring for prototype (LLM scoring available in full version)

## Customization

### Adding Sectors
Edit `api/routes/frontend.py` and add to `SECTORS_DATA`:

```python
"new_sector": {
    "name": "Display Name",
    "description": "Description of the sector",
    "formality_level": "moderate",
    "roles": ["role_1", "role_2"],
    "competencies": ["competency_1", "competency_2"]
}
```

### Styling
All styles are in the `<style>` block of `index.html`. Key CSS variables:

```css
--primary: #2563eb;
--success: #10b981;
--warning: #f59e0b;
--error: #ef4444;
```
