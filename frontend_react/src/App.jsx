import React, {useState} from 'react'

const API = 'http://localhost:8000/api'

export default function App(){
  const [token,setToken] = useState(null)
  const [user,setUser] = useState(null)
  const [msg,setMsg] = useState('')

  async function register(u,p){
    const res = await fetch(API + '/register',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({username:u,password:p})})
    const j = await res.json(); setMsg(JSON.stringify(j))
  }
  async function login(u,p){
    const res = await fetch(API + '/login',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({username:u,password:p})})
    const j = await res.json(); setToken(j.token); fetchProfile(j.token)
  }
  async function fetchProfile(t){
    const res = await fetch(API + '/me?token=' + (t||token)); const j = await res.json(); setUser(j)
  }

  return <div className="page">
    <header><div className="logo">GreenBet</div><div className="tag">Demo Futurista</div></header>
    <div className="container">
      <Auth onRegister={register} onLogin={login} msg={msg} />
      {user && <Profile user={user} />}
      <div className="games">
        <div className="game">Jogos demo integrados (vice demo)</div>
      </div>
    </div>
  </div>
}

function Auth({onRegister,onLogin,msg}){
  const [u,setU]=useState(''); const [p,setP]=useState('');
  return <div className="card auth">
    <h3>Entrar / Registrar</h3>
    <input placeholder="usuário" value={u} onChange={e=>setU(e.target.value)} />
    <input placeholder="senha" value={p} onChange={e=>setP(e.target.value)} />
    <div className="row">
      <button onClick={()=>onRegister(u,p)}>Registrar</button>
      <button onClick={()=>onLogin(u,p)}>Entrar</button>
    </div>
    <div className="msg">{msg}</div>
  </div>
}

function Profile({user}){
  return <div className="card profile">
    <div><strong>{user.username}</strong></div>
    <div>Saldo: R$ {user.balance.toFixed(2)}</div>
  </div>
}
