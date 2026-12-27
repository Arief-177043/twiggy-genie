import { useEffect, useState } from 'react'
import { Minus, Plus, Trash2 } from 'lucide-react'
import { api, errorText } from '../services/api'

export default function CartPanel({ version = 0, incoming = null }: { version?: number; incoming?: any }) {
  const [cart, setCart] = useState<any>({ items: [] })
  const [preview, setPreview] = useState<any>(null)
  const [extra, setExtra] = useState(false)
  const [error, setError] = useState('')
  const [budget, setBudget] = useState(0)
  useEffect(() => { api.get('/profile').then(r => setBudget(r.data.budget)).catch(() => {}) }, [])
  const load = () => api.get('/cart').then(r => setCart(r.data)).catch(e => setError(errorText(e)))
  useEffect(() => { setPreview(null); load() }, [version])
  useEffect(() => { setPreview(incoming); setExtra(false) }, [incoming])
  useEffect(() => { const t = setInterval(load, 5000); return () => clearInterval(t) }, []) // picks up friends' additions
  useEffect(() => { if (preview && cart.quote && cart.quote.total !== preview.total) setPreview(null) }, [cart])
  async function act(fn: () => Promise<unknown>) { setError(''); try { await fn() } catch (e) { setError(errorText(e)) } load() }
  const set = (id: string, quantity: number) => { setPreview(null); act(() => api.put('/cart', { dish_id: id, quantity })) }
  const review = () => act(async () => { setPreview((await api.post('/orders/preview')).data); setExtra(false) })
  const confirm = () => act(async () => { const p = preview; setPreview(null); const r = await api.post('/orders', { confirmation_id: p.confirmation_id, confirm_high_value: extra }); location.hash = `confirmation/${r.data.order_id}` })
  const q = preview ?? cart.quote
  return <aside className="card p-5 h-fit shadow-lg shadow-orange-100 md:sticky md:top-20" aria-label="Cart">
    <h2 className="font-bold mb-2">{q?.restaurant ?? 'Your cart'}</h2>
    {!cart.items.length && <p>Your cart is empty.</p>}
    {cart.items.map((i: any) => <div key={i.id} className="flex items-center gap-2 py-2">
      <span className="mr-auto">{i.name}<small className="block">₹{i.price} × {i.qty} = ₹{i.price * i.qty}</small></span>
      <button onClick={() => set(i.id, i.qty - 1)} aria-label="Decrease"><Minus size={16} /></button>
      <button onClick={() => set(i.id, i.qty + 1)} aria-label="Increase"><Plus size={16} /></button>
      <button onClick={() => set(i.id, 0)} aria-label="Remove"><Trash2 size={16} /></button>
    </div>)}
    {(cart.chat_limits?.max_total || cart.chat_limits?.max_minutes) && <p className="ticket my-2">From chat: {cart.chat_limits.max_total ? `up to ₹${cart.chat_limits.max_total} ` : ''}{cart.chat_limits.max_minutes ? `within ${cart.chat_limits.max_minutes} min ` : ''}<button className="underline font-bold" onClick={() => act(() => api.delete('/limits'))}>Remove limit</button></p>}
    {(error || cart.problem) && <p role="alert" className="text-red-700">{error || cart.problem}</p>}
    {q && <p className="border-t pt-2 text-sm">Subtotal ₹{q.subtotal}<br />Tax ₹{q.tax}<br />Delivery ₹{q.delivery_fee}<br /><b className="text-lg">Total ₹{q.total}</b><br />Arrives in about {q.eta_minutes} min</p>}
    {q && budget > 0 && <div className="mt-2 text-xs"><div className="h-2 rounded-full bg-neutral-200 overflow-hidden" role="progressbar" aria-label="Budget used" aria-valuenow={Math.round(q.total)} aria-valuemax={budget}><div className={`h-full transition-all ${q.total > budget * 0.85 ? 'bg-orange-600' : 'bg-green-600'}`} style={{ width: `${Math.min(100, q.total / budget * 100)}%` }} /></div>₹{q.total} of your ₹{budget} budget</div>}
    {preview?.needs_high_value_confirmation && <label className="flex gap-2 my-2"><input type="checkbox" className="!w-auto" checked={extra} onChange={e => setExtra(e.target.checked)} />I confirm this order is over ₹2,000</label>}
    {!!cart.items.length && (preview
      ? <button className="btn w-full mt-2" onClick={confirm} disabled={preview.needs_high_value_confirmation && !extra}>Confirm and place order</button>
      : <button className="btn w-full mt-2" onClick={review} disabled={!!cart.problem}>Review order</button>)}
  </aside>
}
