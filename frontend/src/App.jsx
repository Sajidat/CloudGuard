import React, { useEffect, useMemo, useState } from 'react'
import { ShieldCheck, LogOut, Plus, RefreshCw, Search, AlertTriangle, CheckCircle2, Clock3, LayoutDashboard, X, History, Server } from 'lucide-react'
import { api, getToken, setToken } from './api'

const priorityLabel = { LOW: 'Faible', MEDIUM: 'Moyenne', HIGH: 'Élevée', CRITICAL: 'Critique' }
const statusLabel = { OPEN: 'Ouvert', IN_PROGRESS: 'En cours', RESOLVED: 'Résolu' }

function Login({ onLogin }) {
  const [email, setEmail] = useState('admin@cloudguard.local')
  const [password, setPassword] = useState('CloudGuard2026!')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e) {
    e.preventDefault(); setError(''); setBusy(true)
    try { const data = await api('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }); setToken(data.access_token); await onLogin() }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <main className="login-wrap"><form className="login-card" onSubmit={submit}>
    <div className="brand-mark"><ShieldCheck size={30}/></div><p className="eyebrow">PLATEFORME DE GESTION IT</p>
    <h1>CloudGuard</h1><p className="muted">Connectez-vous à votre espace de supervision.</p>
    <label>Adresse e-mail<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required /></label>
    <label>Mot de passe<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required /></label>
    {error && <div className="error">{error}</div>}<button className="primary full" disabled={busy}>{busy ? 'Connexion…' : 'Se connecter'}</button>
    <div className="demo-hint">Démo : admin@cloudguard.local / CloudGuard2026!</div>
  </form></main>
}

function IncidentModal({ services, users, role, onClose, onCreated }) {
  const [form, setForm] = useState({ title:'', description:'', priority:'MEDIUM', service_id: services[0]?.id || '', assigned_to:'' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const change = e => setForm({...form, [e.target.name]:e.target.value})
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('')
    try { await api('/incidents', { method:'POST', body:JSON.stringify({...form, assigned_to:form.assigned_to || null}) }); onCreated() }
    catch(err) { setError(err.message) } finally { setBusy(false) }
  }
  return <div className="overlay" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><form className="modal" onSubmit={submit}>
    <div className="modal-head"><div><p className="eyebrow">NOUVEAU SIGNALEMENT</p><h2>Créer un incident</h2></div><button type="button" className="icon-btn" onClick={onClose}><X/></button></div>
    <label>Titre<input name="title" minLength="4" maxLength="180" value={form.title} onChange={change} required placeholder="Ex. Indisponibilité du serveur"/></label>
    <label>Description<textarea name="description" minLength="5" maxLength="5000" rows="4" value={form.description} onChange={change} required placeholder="Décrivez le problème, son impact et les éléments observés…"/></label>
    <div className="form-grid"><label>Priorité<select name="priority" value={form.priority} onChange={change}>{Object.entries(priorityLabel).map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
    <label>Service<select name="service_id" value={form.service_id} onChange={change} required>{services.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label></div>
    {role==='ADMIN' && <label>Affecter à un technicien (facultatif)<select name="assigned_to" value={form.assigned_to} onChange={change}><option value="">Non affecté</option>{users.filter(u=>u.role==='TECHNICIAN').map(u=><option key={u.id} value={u.id}>{u.name}</option>)}</select></label>}
    {error && <div className="error">{error}</div>}<div className="modal-actions"><button type="button" className="secondary" onClick={onClose}>Annuler</button><button className="primary" disabled={busy}>{busy?'Création…':'Créer l’incident'}</button></div>
  </form></div>
}

function HistoryModal({ incident, onClose }) {
  const [items,setItems] = useState([]), [error,setError] = useState('')
  useEffect(()=>{ api(`/incidents/${incident.id}/history`).then(setItems).catch(e=>setError(e.message)) },[incident.id])
  return <div className="overlay" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><section className="modal">
    <div className="modal-head"><div><p className="eyebrow">TRAÇABILITÉ</p><h2>Historique de l’incident</h2><p className="muted">{incident.title}</p></div><button className="icon-btn" onClick={onClose}><X/></button></div>
    {error && <div className="error">{error}</div>}{items.length===0&&!error?<p className="muted">Aucun événement enregistré.</p>:<div className="timeline">{items.map(h=><div className="timeline-item" key={h.id}><b>{h.action}</b><span>{h.before_value||'—'} → {h.after_value||'—'}</span><small>{h.actor_name} · {new Date(h.created_at).toLocaleString('fr-FR')}</small></div>)}</div>}
  </section></div>
}

export default function App() {
  const [user,setUser] = useState(null), [data,setData] = useState([]), [services,setServices] = useState([]), [users,setUsers] = useState([])
  const [stats,setStats] = useState({total:0,open:0,in_progress:0,resolved:0,critical:0})
  const [search,setSearch] = useState(''), [status,setStatus] = useState(''), [priority,setPriority] = useState('')
  const [modal,setModal] = useState(false), [history,setHistory] = useState(null), [error,setError] = useState(''), [loading,setLoading] = useState(false)
  const [toast,setToast] = useState('')
  async function loadUser() {
    try { const me=await api('/auth/me'); setUser(me); await Promise.all([loadData(), loadMeta()]) }
    catch { setToken(null); setUser(null) }
  }
  async function loadMeta() { const [s,u]=await Promise.all([api('/services'),api('/users')]); setServices(s); setUsers(u) }
  async function loadData() {
    setLoading(true); setError('')
    try {
      const params=new URLSearchParams()
      if(status) params.set('status',status); if(priority) params.set('priority',priority); if(search.trim()) params.set('search',search.trim())
      const [inc,st]=await Promise.all([api(`/incidents?${params}`),api('/dashboard')]); setData(inc); setStats(st)
    } catch(e) { setError(e.message) } finally { setLoading(false) }
  }
  useEffect(()=>{ if(getToken()) loadUser() },[])
  useEffect(()=>{ if(user) { const t=setTimeout(loadData,250); return ()=>clearTimeout(t) } },[search,status,priority,user])
  async function refresh() { await loadData(); setToast('Données actualisées'); setTimeout(()=>setToast(''),2200) }
  async function update(id, patch) {
    try { await api(`/incidents/${id}`,{method:'PATCH',body:JSON.stringify(patch)}); await loadData(); setToast('Modification enregistrée'); setTimeout(()=>setToast(''),2200) }
    catch(e) { setError(e.message) }
  }
  if(!user) return <Login onLogin={loadUser}/>
  const canEdit = user.role !== 'SUPERVISOR'
  return <div className="app-shell">
    <aside className="sidebar"><div className="side-brand"><div className="brand-mark small"><ShieldCheck/></div><span>CloudGuard</span></div>
      <div className="nav-active"><LayoutDashboard size={18}/> Vue générale</div>
      <div className="side-bottom"><div className="avatar">{user.name.slice(0,1).toUpperCase()}</div><div className="user-mini"><b>{user.name}</b><small>{user.role}</small></div><button className="icon-btn logout" title="Déconnexion" onClick={()=>{setToken(null);setUser(null)}}><LogOut size={18}/></button></div>
    </aside>
    <main className="main">
      <header className="topbar"><div><p className="eyebrow">CENTRE DE SUPERVISION</p><h1>Tableau de bord</h1></div><div className="top-actions"><span className="role-chip">{user.role}</span><button className="secondary" onClick={refresh}><RefreshCw size={16}/> Actualiser</button><button className="primary" onClick={()=>setModal(true)}><Plus size={17}/> Nouvel incident</button></div></header>
      <section className="welcome"><div><h2>Bonjour {user.name.split(' ')[0]} 👋</h2><p>Voici l’état actuel de vos incidents et services.</p></div><div className="welcome-icon"><Server size={28}/></div></section>
      <section className="stats-grid">
        <Stat icon={<LayoutDashboard/>} label="Total incidents" value={stats.total}/>
        <Stat icon={<AlertTriangle/>} label="Ouverts" value={stats.open} tone="amber"/>
        <Stat icon={<Clock3/>} label="En cours" value={stats.in_progress} tone="blue"/>
        <Stat icon={<CheckCircle2/>} label="Résolus" value={stats.resolved} tone="green"/>
      </section>
      <section className="panel"><div className="panel-head"><div><h2>Incidents récents</h2><p className="muted">{data.length} résultat(s) affiché(s) · {stats.critical} critique(s) au total</p></div></div>
        <div className="filters"><div className="searchbox"><Search size={17}/><input placeholder="Rechercher un incident…" value={search} onChange={e=>setSearch(e.target.value)}/></div>
          <select value={status} onChange={e=>setStatus(e.target.value)}><option value="">Tous les statuts</option>{Object.entries(statusLabel).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select>
          <select value={priority} onChange={e=>setPriority(e.target.value)}><option value="">Toutes les priorités</option>{Object.entries(priorityLabel).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select>
        </div>
        {error&&<div className="error page-error">{error}</div>}
        <div className="table-wrap"><table><thead><tr><th>Incident</th><th>Service</th><th>Priorité</th><th>Statut</th><th>Responsable</th><th>Créé le</th><th>Actions</th></tr></thead>
          <tbody>{loading?<tr><td colSpan="7" className="empty">Chargement…</td></tr>:data.length===0?<tr><td colSpan="7" className="empty">Aucun incident ne correspond aux filtres.</td></tr>:data.map(i=><tr key={i.id}>
            <td><b>{i.title}</b><small className="subline">{i.description}</small></td><td>{i.service_name}</td>
            <td><span className={`priority ${i.priority.toLowerCase()}`}>{priorityLabel[i.priority]}</span></td>
            <td>{canEdit?<select className="inline-select" value={i.status} onChange={e=>update(i.id,{status:e.target.value})}>{Object.entries(statusLabel).map(([v,l])=><option key={v} value={v}>{l}</option>)}</select>:<span className={`status ${i.status.toLowerCase()}`}>{statusLabel[i.status]}</span>}</td>
            <td>{i.assignee_name||<span className="muted">Non affecté</span>}</td><td>{new Date(i.created_at).toLocaleDateString('fr-FR')}</td>
            <td><button className="icon-btn" title="Voir l’historique" onClick={()=>setHistory(i)}><History size={17}/></button></td>
          </tr>)}</tbody></table></div>
      </section>
      <footer>CloudGuard · Environnement de démonstration · Données synthétiques</footer>
    </main>
    {modal&&<IncidentModal services={services} users={users} role={user.role} onClose={()=>setModal(false)} onCreated={async()=>{setModal(false);await loadData();setToast('Incident créé avec succès');setTimeout(()=>setToast(''),2500)}}/>}
    {history&&<HistoryModal incident={history} onClose={()=>setHistory(null)}/>}
    {toast&&<div className="toast">{toast}</div>}
  </div>
}
function Stat({icon,label,value,tone=''}) { return <div className="stat-card"><div className={`stat-icon ${tone}`}>{icon}</div><div><small>{label}</small><strong>{value}</strong></div></div> }
