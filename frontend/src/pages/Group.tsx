import { useEffect, useState } from 'react'
import { Plus } from 'lucide-react'
import { api, errorText } from '../services/api'

export default function Group({ token }: { token: string }) {
  const [data, setData] = useState<any>(null)
  const [note, setNote] = useState('')
  const [avoid, setAvoid] = useState<string[]>([])
  const load = () => api.get(`/group/${token}`).then(r => setData(r.data)).catch(e => setNote(errorText(e)))
  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t) }, [token])
  const add = (id: string) => api.post(`/group/${token}/items`, { dish_id: id }).then(() => { setNote('Added to the group cart.'); load() }).catch(e => setNote(errorText(e)))
  if (!data) return <p className="p-6">{note || 'Loading the group order…'}</p>
  return <main className="max-w-xl mx-auto p-4">
    <h1 className="text-3xl font-extrabold">Group order at {data.restaurant}</h1>
    <p className="my-3">Add what you want. The host reviews and places the order.</p>
    <div className="flex flex-wrap gap-2 mb-3" aria-label="Hide dishes containing">{['peanut', 'tree_nut', 'dairy', 'gluten', 'soy', 'egg', 'shellfish'].map(a => <button key={a} aria-pressed={avoid.includes(a)} className={`chip ${avoid.includes(a) ? '!bg-orange-200' : ''}`} onClick={() => setAvoid(avoid.includes(a) ? avoid.filter(x => x !== a) : [...avoid, a])}>No {a.replace('_', ' ')}</button>)}</div>
    <p role="status" className="min-h-6">{note}</p>
    <ul className="space-y-3">{data.dishes.filter((d: any) => !d.allergens.some((a: string) => avoid.includes(a))).map((d: any) => <li key={d.id} className="card p-4 flex items-center gap-3">
      <span className={`mark ${d.veg_type}`} role="img" aria-label={d.veg_type} /><span className="mr-auto"><b>{d.name}</b><small className="block">₹{d.price}{d.in_cart ? `, ${d.in_cart} in cart` : ''}</small></span>
      <button className="btn" onClick={() => add(d.id)}><Plus size={16} />Add</button></li>)}</ul>
  </main>
}
