import { useState, FormEvent } from 'react'
import { api, errorText } from '../services/api'

export default function Auth({ done, initial }: { done: (token: string) => void; initial: boolean }) {
  const [signup, setSignup] = useState(initial)
  const [error, setError] = useState('')
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>
    const profile = { diet: f.diet, city: f.city, budget: Number(f.budget), allergens: (f.allergens ?? '').split(',').map(x => x.trim()).filter(Boolean) }
    try { done((await api.post(signup ? '/register' : '/login', { email: f.email, password: f.password, profile })).data.token) }
    catch (err) { setError(errorText(err)) }
  }
  return <main className="min-h-screen bg-[#fff4ec] grid place-items-center p-4"><div className="card w-full max-w-sm p-7 shadow-xl">
    <a href="#" className="brand font-extrabold text-orange-700">Twiggy Genie</a>
    <h1 className="text-4xl font-extrabold my-6">Tell the Genie what you’re craving.</h1>
    <form onSubmit={submit} className="space-y-3">
      <input name="email" type="email" required placeholder="Email" aria-label="Email" />
      <input name="password" type="password" minLength={8} required placeholder="Password (8+ characters)" aria-label="Password" />
      {signup && <>
        <select name="diet" aria-label="Diet"><option value="veg">Vegetarian</option><option value="nonveg">Non-vegetarian</option><option value="jain">Jain</option><option value="egg">Eggetarian</option></select>
        <select name="city" aria-label="City">{['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'].map(c => <option key={c}>{c}</option>)}</select>
        <input name="allergens" placeholder="Allergens, e.g. peanut, dairy" aria-label="Allergens" />
        <input name="budget" type="number" min="1" defaultValue="500" aria-label="Budget in rupees" />
      </>}
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className="btn w-full">{signup ? 'Create account' : 'Log in'}</button>
    </form>
    <button className="mt-4 underline" onClick={() => setSignup(!signup)}>{signup ? 'I already have an account' : 'Create an account'}</button>
  </div></main>
}
