import { useEffect, useState } from 'react'
import { Soup, Flame, CookingPot, Salad, Fish, IceCreamCone, Sandwich, Utensils, Star, Clock, Plus } from 'lucide-react'
import { api, errorText } from '../services/api'
import CartPanel from '../components/CartPanel'

const look: Record<string, [typeof Soup, string]> = {
  'South Indian': [Soup, 'bg-amber-100'], 'North Indian': [CookingPot, 'bg-orange-100'], Chinese: [Flame, 'bg-red-100'], 'Street Food': [Sandwich, 'bg-yellow-100'],
  Healthy: [Salad, 'bg-green-100'], Seafood: [Fish, 'bg-sky-100'], Biryani: [Utensils, 'bg-rose-100'], Desserts: [IceCreamCone, 'bg-pink-100'],
}

export function Restaurants() {
  const [list, setList] = useState<any[]>([])
  const [find, setFind] = useState('')
  const [f, setF] = useState({ cuisine: '', min_rating: 0, max_price_band: 4, max_eta: '', veg: false })
  useEffect(() => { api.get('/profile').then(p => api.get('/restaurants', { params: { city: p.data.city, ...f, cuisine: f.cuisine || undefined, max_eta: f.max_eta || undefined } })).then(r => setList(r.data)) }, [f])
  return <>
    <div className="grid sm:grid-cols-5 gap-2 mb-4">
      <select aria-label="Cuisine" onChange={e => setF({ ...f, cuisine: e.target.value })}><option value="">All cuisines</option>{['South Indian', 'North Indian', 'Chinese', 'Street Food', 'Healthy', 'Seafood', 'Biryani', 'Desserts'].map(c => <option key={c}>{c}</option>)}</select>
      <select aria-label="Rating" onChange={e => setF({ ...f, min_rating: +e.target.value })}><option value="0">Any rating</option><option value="4">4+</option></select>
      <select aria-label="Price" onChange={e => setF({ ...f, max_price_band: +e.target.value })}><option value="4">Any price</option><option value="1">₹</option><option value="2">Up to ₹₹</option></select>
      <input type="number" placeholder="Max minutes" aria-label="Max minutes" onChange={e => setF({ ...f, max_eta: e.target.value })} />
      <label className="flex gap-2 items-center"><input type="checkbox" className="!w-auto" onChange={e => setF({ ...f, veg: e.target.checked })} />Has veg dishes</label>
    </div>
    <input type="search" className="mb-4" placeholder="Search restaurants by name" aria-label="Search restaurants" value={find} onChange={e => setFind(e.target.value)} />
    {!list.length && <p>No restaurants to show.</p>}
    <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{list.filter(r => r.name.toLowerCase().includes(find.toLowerCase())).map(r => { const [Icon, tone] = look[r.cuisine] ?? [Utensils, 'bg-neutral-100']; return <a key={r.id} href={`#menu/${r.id}`} className={`card overflow-hidden hover:shadow-lg transition-shadow ${r.open_now ? '' : 'opacity-60'}`}>
      <div className={`${tone} h-24 grid place-items-center`}><Icon size={44} strokeWidth={1.5} /></div>
      <div className="p-4"><b className="text-lg">{r.name}</b><p className="text-neutral-600">{r.cuisine}</p>
        <p className="flex gap-4 text-sm mt-2"><span className="flex items-center gap-1"><Star size={14} />{r.rating}</span><span className="flex items-center gap-1"><Clock size={14} />{r.open_now ? `${r.min_eta} min or more` : 'Closed now'}</span></p></div></a> })}</div>
  </>
}

export function Menu({ id }: { id: string }) {
  const [dishes, setDishes] = useState<any[]>([])
  const [note, setNote] = useState('')
  const [hidden, setHidden] = useState<{ id: string; reason: string }[]>([])
  useEffect(() => { api.get(`/safety/${id}`).then(r => setHidden(r.data)).catch(() => {}) }, [id])
  const [term, setTerm] = useState('')
  const [sort, setSort] = useState('')
  const share = () => api.post('/group', { restaurant_id: id }).then(async r => { const link = `${location.origin}/#group/${r.data.token}`; const copied = await navigator.clipboard.writeText(link).then(() => true, () => false); setNote(copied ? "Group link copied. Paste it to your friends (valid 1 hour)." : `Share this link (valid 1 hour): ${link}`) }).catch(e => setNote(errorText(e)))
  const [version, setVersion] = useState(0)
  useEffect(() => { api.get('/profile').then(p => api.get(`/restaurants/${id}/menu`, { params: { diet: p.data.diet, exclude: p.data.allergens.join(',') } })).then(r => setDishes(r.data)) }, [id])
  const add = (d: string) => api.put('/cart', { dish_id: d, quantity: 1 }).then(() => { setNote('Added to cart.'); setVersion(v => v + 1) }).catch(e => setNote(errorText(e)))
  return <div className="grid md:grid-cols-[1fr_320px] gap-6">
    <ul className="space-y-3">{hidden.length > 0 && <li><details className="card p-4 !bg-green-50"><summary className="font-bold cursor-pointer">Genie Shield hid {hidden.length} dishes that don’t fit your diet or allergies</summary><ul className="text-sm mt-2 space-y-1">{hidden.map(h => <li key={h.id}>{h.reason}</li>)}</ul></details></li>}<li className="flex flex-wrap gap-2"><input type="search" className="!w-auto flex-1" placeholder="Search dishes" aria-label="Search dishes" onChange={e => setTerm(e.target.value.toLowerCase())} /><select className="!w-auto" aria-label="Sort dishes" onChange={e => setSort(e.target.value)}><option value="">Menu order</option><option value="price">Cheapest first</option><option value="prep_minutes">Quickest first</option></select><button className="chip" onClick={share}>Start group order</button></li>
      {dishes.filter(d => d.name.toLowerCase().includes(term)).sort((x, y) => sort ? x[sort] - y[sort] : 0).map(d => <li key={d.id} className="card flex items-center gap-3 p-4">
      <span className={`mark ${d.veg_type}`} role="img" aria-label={d.veg_type} />
      <span className="mr-auto"><b>{d.name}</b><small className="block text-neutral-600">₹{d.price}, {d.prep_minutes} min prep</small><span className="flex text-orange-600" aria-label={`Spice ${d.spice_level} of 5`}>{Array.from({ length: d.spice_level }, (_, i) => <Flame key={i} size={13} />)}</span></span>
      <button className="btn flex items-center gap-1" onClick={() => add(d.id)}><Plus size={16} />Add</button></li>)}</ul>
    <div><p role="status" className="break-all">{note}</p><CartPanel version={version} /></div>
  </div>
}
