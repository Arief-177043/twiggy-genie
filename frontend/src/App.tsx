import { useEffect, useState } from 'react'
import { LogOut } from 'lucide-react'
import { api } from './services/api'
import Auth from './pages/Auth'
import Genie from './pages/Genie'
import Orders, { Order } from './pages/Orders'
import { Restaurants, Menu } from './pages/Browse'
import { Landing, Dashboard, Profile } from './pages/Account'
import Group from './pages/Group'
import CartPanel from './components/CartPanel'

function Confirmation({ id }: { id: string }) {
  const [o, setO] = useState<any>(null)
  useEffect(() => { api.get('/orders').then(r => setO(r.data.find((x: any) => x.order_id === id))) }, [id])
  return <><h1 className="text-3xl font-bold mb-4">Order placed</h1>{o && <ul><Order first={o} /></ul>}</>
}
const links = [['dashboard', 'Home'], ['chat', 'Genie'], ['restaurants', 'Restaurants'], ['cart', 'Cart'], ['orders', 'Orders'], ['profile', 'Profile']]

export default function App() {
  const [hash, setHash] = useState(location.hash.slice(1))
  useEffect(() => { const f = () => setHash(location.hash.slice(1)); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }, [])
  const [page, id] = hash.split('/')
  if (page === 'group') return <Group token={id} />
  if (!sessionStorage.token) {
    if (page !== 'login' && page !== 'signup') return <Landing />
    return <Auth key={page} initial={page === 'signup'} done={t => { sessionStorage.token = t; location.hash = 'dashboard' }} />
  }
  const out = async () => { await api.post('/logout').catch(() => {}); sessionStorage.clear(); location.hash = 'login' }
  const view = page === 'chat' ? <Genie /> : page === 'restaurants' ? <Restaurants /> : page === 'menu' ? <Menu id={id} />
    : page === 'cart' ? <CartPanel /> : page === 'orders' ? <Orders /> : page === 'confirmation' ? <Confirmation id={id} />
    : page === 'profile' ? <Profile /> : <Dashboard />
  return <>
    <header className="sticky top-0 z-10 bg-white/90 backdrop-blur border-b border-neutral-200">
      <nav className="max-w-6xl mx-auto px-4 py-3 flex gap-1 items-center overflow-x-auto whitespace-nowrap"><a href="#dashboard" className="brand text-xl font-extrabold text-orange-700 mr-auto">Twiggy Genie</a>
        {links.map(([h, t]) => <a key={h} href={`#${h}`} className={`px-3 py-1.5 rounded-full ${page === h ? 'bg-[#1f2128] text-white' : 'hover:bg-orange-50'}`}>{t}</a>)}
        <button onClick={out} aria-label="Log out" className="p-2"><LogOut size={18} /></button></nav></header>
    <div className="max-w-6xl mx-auto p-4 md:py-8">{view}</div>
  </>
}
