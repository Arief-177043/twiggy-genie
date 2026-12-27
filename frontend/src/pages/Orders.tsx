import { useEffect, useState } from 'react'
import { api, sse, errorText } from '../services/api'
const steps = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']

export function Order({ first }: { first: any }) {
  const [o, setO] = useState(first)
  const [error, setError] = useState('')
  useEffect(() => {
    const stop = new AbortController()
    sse(`/orders/${first.order_id}/events`, (_, d) => setO((x: any) => ({ ...x, ...d })), undefined, stop.signal).catch(() => {})
    return () => stop.abort()
  }, [first.order_id])
  const cancel = () => api.post(`/orders/${o.order_id}/cancel`).then(r => setO({ ...o, ...r.data })).catch(e => setError(errorText(e)))
  return <li className="card p-5">
    <b>{o.restaurant}</b>, ₹{o.total}
    {o.items && <p className="text-sm text-neutral-600">{o.items.map((i: any) => `${i.qty} × ${i.name}`).join(', ')}</p>}
    {o.items && ['DELIVERED', 'CANCELLED'].includes(o.status) && <button className="chip mt-2" onClick={async () => {
      try { for (const i of o.items) await api.put('/cart', { dish_id: i.id, quantity: i.qty }); location.hash = 'cart' }
      catch (e) { setError(errorText(e)) } }}>Order again</button>}
    {o.status === 'CANCELLED' ? <p>Cancelled</p> : <ol className="grid grid-cols-5 gap-1 my-4 text-xs text-center">
      {steps.map((s, i) => <li key={s} aria-current={s === o.status ? 'step' : undefined} className={i <= steps.indexOf(o.status) ? 'font-bold' : 'text-neutral-500'}>
        <span className={`block h-2 rounded-full mb-2 ${i <= steps.indexOf(o.status) ? 'bg-orange-600' : 'bg-neutral-200'} ${s === o.status && s !== 'DELIVERED' ? 'animate-pulse' : ''}`} />{s.replaceAll('_', ' ').toLowerCase()}</li>)}
    </ol>}
    {['PLACED', 'ACCEPTED'].includes(o.status) && <button className="underline" onClick={cancel}>Cancel order</button>}
    {error && <p role="alert" className="text-red-700">{error}</p>}
  </li>
}

export default function Orders() {
  const [list, setList] = useState<any[] | null>(null)
  useEffect(() => { api.get('/orders').then(r => setList(r.data)).catch(() => setList([])) }, [])
  if (!list) return <p>Loading orders…</p>
  return list.length ? <ul className="space-y-3">{list.map(o => <Order key={o.order_id} first={o} />)}</ul> : <p>No orders yet.</p>
}
