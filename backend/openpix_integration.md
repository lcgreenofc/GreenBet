OpenPix Integration (placeholder)
=================================
This project contains simulated PIX endpoints for demo purposes.
To integrate with OpenPix, do the following:

1) Create an OpenPix account (https://openpix.com.br/) and request API keys and sandbox credentials.
2) Set these environment variables in your Render/host:
   - OPENPIX_API_KEY (your API key)
   - OPENPIX_BASE_URL (e.g. https://api.openpix.com.br or sandbox URL provided by OpenPix)
3) Replace the function create_pix_charge in backend/main.py (search for 'create_pix_charge') with a real HTTP call:
   Example (Python requests):

       import requests, os
       def create_pix_charge_real(user_token, amount, reference=None):
           api_key = os.environ.get('OPENPIX_API_KEY')
           base = os.environ.get('OPENPIX_BASE_URL','https://api.openpix.com.br')
           headers = {'Authorization': f'Bearer {api_key}', 'Content-Type':'application/json'}
           payload = {'amount': amount, 'reference': reference}
           r = requests.post(base + '/charges', json=payload, headers=headers, timeout=10)
           r.raise_for_status()
           return r.json()

4) Configure webhook URL in OpenPix dashboard to point to your Render app endpoint:
   https://<your-app>.onrender.com/api/payments/openpix_webhook
5) Implement webhook verification according to OpenPix docs:
   https://developers.openpix.com.br/en/docs/webhook/api/webhook-api

Important:
- Use the OpenPix sandbox for tests before moving to production.
- Never commit API keys. Use Render environment variables or a secrets manager.
