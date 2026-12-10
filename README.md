# FixFlow

AI-assisted hostel maintenance complaint management for XIME Chennai.

Students report maintenance issues from their phone and track them until they confirm the fix. The warden sees every complaint in one place, with Gemini AI suggesting the category, priority and technician type. Technicians are contacted by phone outside the app.

> **Status:** under construction. See [docs/tasks.md](docs/tasks.md) for progress. Full setup and deployment instructions will be completed in task T10.

## Documentation
- [AGENTS.md](AGENTS.md): index of the spec-driven documents
- [docs/constitution.md](docs/constitution.md): permanent rules
- [docs/spec.md](docs/spec.md): product specification
- [docs/plan.md](docs/plan.md): technical plan
- [docs/tasks.md](docs/tasks.md): task list

## Quick start (local)
```bash
python -m venv .venv
.venv/Scripts/activate            # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
cp .env.example .env              # then fill in your own values
streamlit run app.py
```

Never commit `.env` or `.streamlit/secrets.toml`.
