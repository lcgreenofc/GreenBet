GreenBet - Starter Demo (Preto & Verde, Futurista)
================================================
This is a **demo** starter package for your GreenBet project.
IMPORTANT: **All games are demo / free-play** and NOT certified for real-money gambling.

Structure:
- backend/ (FastAPI demo server)
  - main.py
  - greenbet.db (created on first run)
  - requirements.txt
- frontend/ (single-file demo site: index.html)

How to run (local machine):
1) Backend:
   - create Python venv, install requirements: pip install -r backend/requirements.txt
   - run: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
2) Frontend:
   - open frontend/index.html in your browser (or serve with any static server)
   - The frontend expects the backend at http://localhost:8000

Next steps to integrate production providers (after you already have legal/regulatory):
- Replace demo games with licensed providers (Pragmatic Play, Evolution, Spribe, etc.)
- Integrate payment gateway for PIX: OpenPix, Pay4Fun, or any acquirer
- Add KYC flow and AML checks
- Obtain RNG certification for games
- Harden hosting: use AWS/GCP, TLS, WAF, rate limits, audits

Deliverables in this zip:
- Full demo site and backend at /greenbet_starter
- This README


ADDITIONAL FEATURES ADDED:
- Admin backoffice (backend endpoints + simple admin_frontend/index.html)
- Simulated PIX payment endpoints (/api/payments/create_pix and /api/payments/webhook_simulate)
- React/Vite frontend scaffold in frontend_react/
- Postman collection: postman_collection.json

IMPORTANT: These are demo implementations. For production:
- Replace payment simulation with real provider SDK/API calls and secure webhook endpoints (OpenPix/Pay4Fun/etc.)
- Use HTTPS, proper admin auth, and environment secrets
- Integrate certified game providers and RNG auditing


FINAL PACKAGE (greenbet_final) ADDED Docker + Render deploy guide + OpenPix placeholders.
