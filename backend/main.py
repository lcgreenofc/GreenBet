from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from fastapi.middleware.cors import CORSMiddleware
import random, time, sqlite3, hashlib, os, secrets

app = FastAPI(title='GreenBet Demo API')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

DB = os.path.join(os.path.dirname(__file__), 'greenbet.db')

def get_db():
    conn = sqlite3.connect(DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

# Initialize simple DB
def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT,
            balance REAL DEFAULT 1000.0
        )
    ''')
    conn.commit()
    conn.close()

init_db()

class RegisterIn(BaseModel):
    username: str
    password: str

class LoginIn(BaseModel):
    username: str
    password: str

class BetIn(BaseModel):
    token: str
    amount: float
    extras: Optional[dict] = {}

TOKENS = {}  # token -> user_id (simple demo)

def hash_password(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()

@app.post('/api/register')
def register(data: RegisterIn):
    conn = get_db(); cur = conn.cursor()
    try:
        cur.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (data.username, hash_password(data.password)))
        conn.commit()
        return {'ok': True, 'msg': 'registered'}
    except Exception as e:
        raise HTTPException(status_code=400, detail='username taken')

@app.post('/api/login')
def login(data: LoginIn):
    conn = get_db(); cur = conn.cursor()
    cur.execute('SELECT id, password_hash FROM users WHERE username=?', (data.username,))
    user = cur.fetchone()
    if not user or user['password_hash'] != hash_password(data.password):
        raise HTTPException(status_code=401, detail='invalid credentials')
    token = secrets.token_hex(16)
    TOKENS[token] = user['id']
    return {'token': token}

def get_user_by_token(token: str):
    uid = TOKENS.get(token)
    if not uid: return None
    conn = get_db(); cur = conn.cursor()
    cur.execute('SELECT id, username, balance FROM users WHERE id=?', (uid,))
    return cur.fetchone()

@app.get('/api/me')
def me(token: str):
    user = get_user_by_token(token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    return {'id': user['id'], 'username': user['username'], 'balance': user['balance']}

def update_balance(user_id: int, delta: float):
    conn = get_db(); cur = conn.cursor()
    cur.execute('UPDATE users SET balance = balance + ? WHERE id=?', (delta, user_id))
    conn.commit()
    cur.execute('SELECT balance FROM users WHERE id=?', (user_id,))
    return cur.fetchone()['balance']

# --- Demo game: Dice (1-6) - user bets on target number, payout 5x on exact hit
@app.post('/api/game/dice')
def play_dice(b: BetIn):
    user = get_user_by_token(b.token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if b.amount <= 0 or b.amount > user['balance']:
        raise HTTPException(status_code=400, detail='invalid amount')
    target = int(b.extras.get('target', 6))
    roll = random.randint(1,6)
    win = 0.0
    if roll == target:
        win = b.amount * 5.0
    # settle
    net = win - b.amount
    new_balance = update_balance(user['id'], net)
    return {'roll': roll, 'win': win, 'balance': new_balance}

# --- Crash (simple alg): multiplier grows; server picks crash point
@app.post('/api/game/crash')
def play_crash(b: BetIn):
    user = get_user_by_token(b.token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if b.amount <= 0 or b.amount > user['balance']:
        raise HTTPException(status_code=400, detail='invalid amount')
    # server picks crash multiplier between 1.0 and 20.0 (demo)
    crash = round(random.random()*19.0 + 1.0, 2)
    # user can set cashout in extras
    cashout = float(b.extras.get('cashout', 1.0))
    win = 0.0
    if cashout <= crash:
        win = b.amount * cashout
    net = win - b.amount
    new_balance = update_balance(user['id'], net)
    return {'crash': crash, 'cashout': cashout, 'win': win, 'balance': new_balance}

# --- Mines (demo): user picks K cells from N, server reveals mines
@app.post('/api/game/mines')
def play_mines(b: BetIn):
    user = get_user_by_token(b.token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if b.amount <= 0 or b.amount > user['balance']:
        raise HTTPException(status_code=400, detail='invalid amount')
    picks = b.extras.get('picks', [])  # list of indexes user picks
    size = int(b.extras.get('size', 25))
    mines = int(b.extras.get('mines', 3))
    # generate mine positions
    mine_positions = set(random.sample(range(size), mines))
    hit = any(int(p) in mine_positions for p in picks)
    # payout formula (demo): for each safe pick multiply by 1.3
    safe = len(picks) - sum(1 for p in picks if int(p) in mine_positions)
    multiplier = (1.3 ** safe)
    win = 0.0 if hit else b.amount * multiplier
    net = win - b.amount
    new_balance = update_balance(user['id'], net)
    return {'mine_positions': list(mine_positions) if os.environ.get('GREENBET_SHOW_MINES','1')=='1' else [], 'hit': hit, 'win': round(win,2), 'balance': new_balance}

# --- Plinko (demo): ball falls into slot 0..9; payout depends on slot
@app.post('/api/game/plinko')
def play_plinko(b: BetIn):
    user = get_user_by_token(b.token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if b.amount <= 0 or b.amount > user['balance']:
        raise HTTPException(status_code=400, detail='invalid amount')
    slot = random.randint(0,9)
    payouts = [0,0.5,1,1.2,1.5,2,2.5,3,5,10]
    win = b.amount * payouts[slot]
    net = win - b.amount
    new_balance = update_balance(user['id'], net)
    return {'slot': slot, 'payout_mult': payouts[slot], 'win': round(win,2), 'balance': new_balance}

# --- Roulette (demo): bet_type: number or color (red/black)
@app.post('/api/game/roulette')
def play_roulette(b: BetIn):
    user = get_user_by_token(b.token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if b.amount <= 0 or b.amount > user['balance']:
        raise HTTPException(status_code=400, detail='invalid amount')
    bet = b.extras.get('bet', {})
    number = random.randint(0,36)
    red = set([1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36])
    color = 'red' if number in red else 'black'
    win = 0.0
    if bet.get('type') == 'number' and int(bet.get('number',-1))==number:
        win = b.amount * 35.0
    elif bet.get('type') == 'color' and bet.get('color')==color:
        win = b.amount * 2.0
    net = win - b.amount
    new_balance = update_balance(user['id'], net)
    return {'number': number, 'color': color, 'win': win, 'balance': new_balance}

# --- Simple slot (3 reels) demo
@app.post('/api/game/slot')
def play_slot(b: BetIn):
    user = get_user_by_token(b.token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if b.amount <= 0 or b.amount > user['balance']:
        raise HTTPException(status_code=400, detail='invalid amount')
    symbols = ['A','B','C','D','7']
    reels = [random.choice(symbols) for _ in range(3)]
    win = 0.0
    if reels.count('7')==3:
        win = b.amount * 50
    elif reels.count('A')==3:
        win = b.amount * 10
    elif len(set(reels))==1:
        win = b.amount * 5
    net = win - b.amount
    new_balance = update_balance(user['id'], net)
    return {'reels': reels, 'win': win, 'balance': new_balance}

# Simple deposit/withdraw (demo: deposit increases balance, withdraw decreases)
@app.post('/api/deposit')
def deposit(token: str, amount: float):
    user = get_user_by_token(token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if amount <= 0: raise HTTPException(status_code=400, detail='invalid amount')
    new_bal = update_balance(user['id'], amount)
    return {'balance': new_bal}

@app.post('/api/withdraw')
def withdraw(token: str, amount: float):
    user = get_user_by_token(token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if amount <= 0 or amount > user['balance']: raise HTTPException(status_code=400, detail='invalid amount')
    new_bal = update_balance(user['id'], -amount)
    return {'balance': new_bal}



# --- Transactions table & KYC flags ---
def init_more_db():
    conn = get_db(); cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            amount REAL,
            timestamp INTEGER,
            metadata TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS kyc (
            user_id INTEGER PRIMARY KEY,
            status TEXT DEFAULT 'pending',
            info TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_more_db()

def log_transaction(user_id, ttype, amount, metadata=None):
    conn = get_db(); cur = conn.cursor()
    cur.execute('INSERT INTO transactions (user_id, type, amount, timestamp, metadata) VALUES (?, ?, ?, ?, ?)',
                (user_id, ttype, amount, int(time.time()), json.dumps(metadata or {})))
    conn.commit()

# --- Admin endpoints ---
@app.get('/api/admin/users')
def admin_list_users(admin_key: str):
    # simple admin auth using a static key for demo. Replace with real auth in production.
    if admin_key != os.environ.get('GREENBET_ADMIN_KEY','adminkey123'): raise HTTPException(status_code=401, detail='unauthorized')
    conn = get_db(); cur = conn.cursor()
    cur.execute('SELECT id, username, balance FROM users')
    users = [dict(x) for x in cur.fetchall()]
    return {'users': users}

@app.post('/api/admin/set_balance')
def admin_set_balance(admin_key: str, user_id: int, balance: float):
    if admin_key != os.environ.get('GREENBET_ADMIN_KEY','adminkey123'): raise HTTPException(status_code=401, detail='unauthorized')
    conn = get_db(); cur = conn.cursor()
    cur.execute('UPDATE users SET balance=? WHERE id=?',(balance,user_id)); conn.commit()
    return {'ok': True}

@app.get('/api/admin/transactions')
def admin_transactions(admin_key: str, limit: int = 100):
    if admin_key != os.environ.get('GREENBET_ADMIN_KEY','adminkey123'): raise HTTPException(status_code=401, detail='unauthorized')
    conn = get_db(); cur = conn.cursor()
    cur.execute('SELECT * FROM transactions ORDER BY id DESC LIMIT ?',(limit,))
    txs = [dict(x) for x in cur.fetchall()]
    return {'transactions': txs}

@app.post('/api/admin/kyc_update')
def admin_kyc_update(admin_key: str, user_id: int, status: str, info: str = ''):
    if admin_key != os.environ.get('GREENBET_ADMIN_KEY','adminkey123'): raise HTTPException(status_code=401, detail='unauthorized')
    conn = get_db(); cur = conn.cursor()
    cur.execute('REPLACE INTO kyc (user_id, status, info) VALUES (?,?,?)',(user_id,status,info))
    conn.commit()
    return {'ok': True}

@app.get('/api/admin/kyc_status')
def admin_kyc_status(admin_key: str, user_id: int):
    if admin_key != os.environ.get('GREENBET_ADMIN_KEY','adminkey123'): raise HTTPException(status_code=401, detail='unauthorized')
    conn = get_db(); cur = conn.cursor()
    cur.execute('SELECT status, info FROM kyc WHERE user_id=?',(user_id,))
    row = cur.fetchone()
    if not row: return {'status':'not_found'}
    return {'status': row['status'], 'info': row['info']}

# --- Payment integration (simulated) ---
# This includes endpoints that simulate creating a PIX charge and handling a webhook from a provider.
# Replace logic with the real provider SDK/API calls and secure webhooks for production.

@app.post('/api/payments/create_pix')
def create_pix_charge(token: str, amount: float, reference: str = None):
    user = get_user_by_token(token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if amount <= 0: raise HTTPException(status_code=400, detail='invalid amount')
    # Simulated PIX payload (in production, call OpenPix / Pay4Fun API)
    charge = {
        'pix_key': '000201....SIMULATEDPIXCODE'+str(int(time.time())),
        'expires_in': 3600,
        'amount': amount,
        'reference': reference or f'GNB-{user["id"]}-{int(time.time())}'
    }
    # Log a 'pending' transaction
    log_transaction(user['id'], 'deposit_pending', amount, {'provider':'simulated','charge':charge})
    return {'charge': charge}

@app.post('/api/payments/webhook_simulate')  # for testing: marks a pending deposit as paid
def payments_webhook_simulate(admin_key: str, user_id: int, amount: float):
    # admin-only testing endpoint: mark deposit completed
    if admin_key != os.environ.get('GREENBET_ADMIN_KEY','adminkey123'): raise HTTPException(status_code=401, detail='unauthorized')
    # credit user
    new_bal = update_balance(user_id, amount)
    log_transaction(user_id, 'deposit', amount, {'provider':'simulated','admin':'webhook_simulate'})
    return {'ok': True, 'balance': new_bal}

# --- Transaction logging for deposit/withdraw (update existing endpoints to log) ---
# We'll monkey-patch deposit/withdraw to also log transactions (demo-safe)
_old_deposit = deposit
_old_withdraw = withdraw

def _new_deposit(token: str, amount: float):
    user = get_user_by_token(token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if amount <= 0: raise HTTPException(status_code=400, detail='invalid amount')
    new_bal = update_balance(user['id'], amount)
    log_transaction(user['id'], 'deposit', amount, {'method':'manual'})
    return {'balance': new_bal}

def _new_withdraw(token: str, amount: float):
    user = get_user_by_token(token)
    if not user: raise HTTPException(status_code=401, detail='invalid token')
    if amount <= 0 or amount > user['balance']: raise HTTPException(status_code=400, detail='invalid amount')
    new_bal = update_balance(user['id'], -amount)
    log_transaction(user['id'], 'withdraw', amount, {'method':'manual'})
    return {'balance': new_bal}

# replace endpoints
globals()['deposit'] = _new_deposit
globals()['withdraw'] = _new_withdraw

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
