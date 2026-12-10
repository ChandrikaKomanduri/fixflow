# CLAUDE.md

Claude Code instructions for FixFlow. Start with [AGENTS.md](AGENTS.md) and the four files in `docs/`.

## Working agreement
- One task from `docs/tasks.md` at a time. Stop and wait for approval after each task.
- Explain changes in simple language. Report real test results only. Never fabricate results, bug reports or commits.
- Any SQL the owner must run in Supabase is explained step by step before they are asked to run it.

## Hard rules (see docs/constitution.md)
- Never read, print, hardcode or commit secret values. `.env` and `.streamlit/secrets.toml` are git-ignored; `.env.example` holds placeholders only.
- The app uses only `SUPABASE_PUBLISHABLE_KEY`. Never use the Supabase secret or service-role key.
- Admin credentials come from environment variables (tests only) and never appear in committed files.
- Before **every** commit, scan the staged diff for keys, passwords and real email addresses. `database/promote_admin.sql` must keep its `REPLACE_WITH_...` placeholders; edit them only in the Supabase SQL Editor.
- Permissions are enforced in Postgres (RLS + SECURITY DEFINER functions), not only in the UI.
- Only the redacted complaint description goes to Gemini.
- No per-user Supabase client in `st.cache_resource`. Keep it in `st.session_state`.

## Commands
```bash
python -m venv .venv && .venv/Scripts/activate      # Windows (bash)
pip install -r requirements.txt -r requirements-dev.txt
streamlit run app.py
python -m pytest tests
```

## Conventions
- Business constants live in `config/constants.py` and are mirrored in `database/setup.sql`.
- Dates are displayed as DD/MM/YYYY, 12-hour clock, IST. Complaint IDs are displayed as `FF-0001`.
- Commit messages: `docs:`, `feat:`, `fix:`, `test:`, `chore:`, `deploy:`.
