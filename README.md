# Finance Tracker

A personal finance tracker with income/expense tracking, categories, and monthly budgets.

## Features
- User registration & login (JWT)
- Track income and expenses
- 9 default categories (auto-created on register)
- Monthly budgets with progress bars
- Dashboard with spending stats and charts
- Filter transactions by type and category

## Tech Stack
- **Backend**: FastAPI + Python
- **Database**: PostgreSQL + SQLAlchemy
- **Frontend**: HTML/CSS + Jinja2
- **Auth**: JWT + bcrypt

## Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Create database
psql -U postgres -c "CREATE DATABASE financetracker;"

# Configure .env
cp .env.example .env
# Edit .env with your DB password and secret key

# Run
uvicorn app.main:app --reload --port 8010
```

Open `http://127.0.0.1:8010`
