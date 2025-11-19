Deploy on Render (step-by-step)
===============================
1) Create a GitHub repository and push the project root (greenbet_final) to it.
2) Sign up at https://render.com and connect your GitHub account.
3) Create a new Web Service:
   - Environment: Python 3
   - Build Command: pip install -r backend/requirements.txt
   - Start Command: uvicorn backend.main:app --host 0.0.0.0 --port $PORT
   - Set Environment Variables (in Render dashboard -> Environment):
     * OPENPIX_API_KEY = <your key>
     * OPENPIX_BASE_URL = <OpenPix base URL>
     * GREENBET_ADMIN_KEY = <strong-random-key>
4) (Optional) Add a free Postgres instance in Render and set DATABASE_URL to the provided URL. Update backend to use Postgres for production.
5) After deploy, Render gives you https://<your-service>.onrender.com — use this URL for OpenPix webhook setup.

References:
- Render FastAPI deploy docs: https://render.com/docs/deploy-fastapi
- Render free tier details: https://render.com/docs/free
- OpenPix webhook docs: https://developers.openpix.com.br/en/docs/webhook/api/webhook-api
