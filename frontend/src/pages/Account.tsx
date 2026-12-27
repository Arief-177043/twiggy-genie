import { useEffect, useState, FormEvent } from 'react'
import { api, errorText } from '../services/api'

export function Landing() {
  return <div className="min-h-screen bg-[#1f2128] text-white">
    <header className="max-w-6xl mx-auto p-5 flex justify-between items-center"><b className="brand text-2xl">Twiggy Genie</b><a href="#login" className="font-bold">Log in</a></header>
    <main className="max-w-6xl mx-auto px-5 py-10 grid md:grid-cols-2 gap-12 items-center">
      <div><h1 className="text-5xl md:text-7xl font-extrabold leading-[1.02]">Say the craving. Skip the scrolling.</h1>
        <p className="my-7 text-lg text-neutral-300 max-w-md">Tell Genie what you feel like. Your diet, allergies and budget are checked before any order is placed.</p>
        <a className="btn" href="#signup">Create account</a></div>
      <figure className="bg-white text-[#1f2128] rounded-3xl p-5 space-y-3 md:rotate-1 shadow-2xl">
        <p className="ml-auto w-fit max-w-[85%] bg-[#1f2128] text-white rounded-2xl px-4 py-3">Something spicy under ₹300, no peanuts, I’m vegetarian</p>
        <p className="ticket">Searching restaurants</p><p className="ticket">Checking menus for peanuts</p>
        <p className="w-fit max-w-[85%] bg-orange-50 rounded-2xl px-4 py-3">I’ll show matching dishes and your total first. Nothing is ordered until you say yes.</p>
        <figcaption className="text-xs text-neutral-500">Example conversation</figcaption></figure>
    </main>
  </div>
}

export function Dashboard() {
  const [p, setP] = useState<any>(null)
  const [orders, setOrders] = useState<any[]>([])
  const [fav, setFav] = useState<any>(null)
  const [problem, setProblem] = useState('')
  useEffect(() => { api.get('/usual').then(r => setFav(r.data)).catch(() => {}) }, [])
  const reorder = async () => { try { for (const i of fav.items) await api.put('/cart', { dish_id: i.id, quantity: i.qty }); location.hash = 'cart' } catch (e) { setProblem(errorText(e)) } }
  useEffect(() => { api.get('/profile').then(r => setP(r.data)); api.get('/orders').then(r => setOrders(r.data.slice(0, 3))) }, [])
  if (!p) return <p>Loading…</p>
  return <><section className="rounded-3xl bg-[#1f2128] text-white p-8">
      <h1 className="text-4xl font-extrabold">What shall we eat in {p.city}?</h1>
      <p className="my-4 text-neutral-300">Diet: {p.diet}. Avoiding: {p.allergens.join(', ') || 'nothing'}. Budget: ₹{p.budget}.</p>
      <a className="btn mr-3" href="#chat">Ask Genie</a><a className="underline" href="#restaurants">Browse restaurants</a></section>
    {fav && <div className="card p-4 mt-4 flex flex-wrap gap-3 items-center"><span className="mr-auto"><b>Your usual from {fav.restaurant}</b><small className="block">{fav.items.map((i: any) => `${i.qty} × ${i.name}`).join(', ')}</small></span><button className="btn" onClick={reorder}>Add to cart</button><p role="alert">{problem}</p></div>}
    <h2 className="text-xl font-extrabold mt-8 mb-3">Recent orders</h2>
    {orders.length ? <div className="grid sm:grid-cols-3 gap-3">{orders.map(o => <a href="#orders" key={o.order_id} className="card p-4"><b>{o.restaurant}</b><p>₹{o.total}</p><p className="text-sm text-orange-700">{o.status.replaceAll('_', ' ').toLowerCase()}</p></a>)}</div> : <p>No orders yet. Your first one will show up here.</p>}</>
}

export function Profile() {
  const [p, setP] = useState<any>(null)
  const [note, setNote] = useState('')
  useEffect(() => { api.get('/profile').then(r => setP(r.data)) }, [])
  if (!p) return <p>Loading…</p>
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>
    const addresses = f.line ? [{ label: 'Home', line: f.line, lat: +f.lat, lng: +f.lng }] : []
    const body = { diet: f.diet, city: f.city, budget: +f.budget, max_minutes: f.max_minutes ? +f.max_minutes : null, allergens: new FormData(e.currentTarget).getAll('allergen'), addresses }
    try { setP((await api.put('/profile', body)).data); setNote('Saved.') } catch (err) { setNote(errorText(err)) }
  }
  const a = p.addresses?.[0]
  const field = (label: string, name: string, value: any, type = 'text') => <label className="block">{label}<input name={name} type={type} step="any" defaultValue={value ?? ''} /></label>
  return <form onSubmit={save} className="card p-6 shadow-lg grid md:grid-cols-2 gap-4 items-start">
    <header className="md:col-span-2"><h1 className="text-3xl font-extrabold">Your food profile</h1><p className="text-neutral-600">Genie checks every order against these.</p></header>
    <label className="block">Diet<select name="diet" defaultValue={p.diet}><option value="veg">Vegetarian</option><option value="nonveg">Non-vegetarian</option><option value="jain">Jain</option><option value="egg">Eggetarian</option></select></label>
    <label className="block">City<select name="city" defaultValue={p.city}>{['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'].map(c => <option key={c}>{c}</option>)}</select></label>
    <fieldset className="md:col-span-2"><legend>Allergens to avoid</legend><div className="flex flex-wrap gap-2 mt-1">{['peanut', 'tree_nut', 'dairy', 'gluten', 'soy', 'egg', 'shellfish'].map(a => <label key={a} className="chip cursor-pointer has-checked:!bg-orange-200"><input type="checkbox" name="allergen" value={a} defaultChecked={p.allergens.includes(a)} /> {a.replace('_', ' ')}</label>)}</div></fieldset>{field('Budget (₹)', 'budget', p.budget, 'number')}{field('Longest delivery time (minutes)', 'max_minutes', p.max_minutes, 'number')}
    {field('Address', 'line', a?.line)}{field('Latitude', 'lat', a?.lat, 'number')}{field('Longitude', 'lng', a?.lng, 'number')}
    <div className="md:col-span-2 flex flex-wrap gap-3"><button className="btn">Save profile</button>
      <button type="button" className="chip" onClick={e => { const f = e.currentTarget.form!; navigator.geolocation.getCurrentPosition(g => { (f.elements.namedItem('lat') as HTMLInputElement).value = String(g.coords.latitude); (f.elements.namedItem('lng') as HTMLInputElement).value = String(g.coords.longitude); setNote('Location filled in. Add your address, then save.') }, () => setNote('Could not read your location.')) }}>Use my location</button></div><p role="status">{note}</p>
  </form>
}
