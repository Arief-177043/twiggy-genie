import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Send, Mic, Volume2, VolumeX } from 'lucide-react'
import { Order } from './Orders'
import { api, sse, errorText } from '../services/api'
import CartPanel from '../components/CartPanel'

const doing: Record<string, string> = { set_limits: 'Saving your limits', search_restaurants: 'Searching restaurants', get_menu: 'Reading the menu', add_to_cart: 'Updating your cart', view_cart: 'Checking your cart', preview_order: 'Pricing your order', place_order: 'Placing your order', track_order: 'Tracking your order' }
type Msg = { kind: 'user' | 'genie' | 'tool' | 'error'; text: string }
const Speech = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition
const hour = new Date().getHours()
const meal = hour < 11 ? 'breakfast' : hour < 16 ? 'lunch' : hour < 19 ? 'snack' : 'dinner'
const ideas = [`Suggest a ${meal} under ₹300`, 'Kuch spicy khana hai, no peanuts', 'A light meal in 30 minutes', 'Order my usual']

export default function Genie() {
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [version, setVersion] = useState(0)
  const [preview, setPreview] = useState<any>(null)
  const [voice, setVoice] = useState(false)
  const [listening, setListening] = useState(false)
  const [placed, setPlaced] = useState<any>(null)
  function listen() {
    const r = new Speech(); r.lang = 'en-IN'; setListening(true)
    r.onresult = (e: any) => send(e.results[0][0].transcript)
    r.onend = () => setListening(false); r.start()
  }
  const load = () => setVersion(v => v + 1)
  useEffect(() => { api.get('/chat/history').then(r => setMsgs(r.data.map((m: any) => ({ kind: m.role === 'user' ? 'user' : 'genie', text: m.content })))).catch(() => {}) }, [])
  const add = (m: Msg) => setMsgs(x => [...x, m])

  async function send(message: string) {
    if (!message.trim() || busy) return
    setBusy(true); setText(''); let said = ''; speechSynthesis.cancel(); add({ kind: 'user', text: message })
    try {
      await sse('/chat', (event, d) => {
        if (event === 'token') said += d
        if (event === 'tool' && d.name === 'place_order' && d.status === 'done') setPlaced(d.result)
        if (event === 'token') setMsgs(x => { const l = x[x.length - 1]; return l.kind === 'genie' ? [...x.slice(0, -1), { ...l, text: l.text + d }] : [...x, { kind: 'genie', text: d }] })
        if (event === 'tool') { const line: Msg = { kind: 'tool', text: `${d.status === 'running' ? '⏳' : d.status === 'done' ? '✅' : '⛔'} ${doing[d.name] ?? d.name}${d.result?.error ? `: ${d.result.error}` : ''} \`${d.name}\`` }
          setMsgs(x => { const i = x.map(m => m.kind === 'tool' && m.text.startsWith('⏳') && m.text.endsWith(`\`${d.name}\``)).lastIndexOf(true); return i < 0 ? [...x, line] : x.map((m, j) => j === i ? line : m) }); if (d.status !== 'running') { if (['add_to_cart', 'place_order'].includes(d.name)) setPreview(null); load() } }
        if (event === 'preview') { setPreview(d) }
        if (event === 'error') add({ kind: 'error', text: d })
      }, { message })
    } catch (e) { add({ kind: 'error', text: errorText(e) }) }
    if (voice && said) speechSynthesis.speak(new SpeechSynthesisUtterance(said))
    setBusy(false)
  }
  return <div className="grid md:grid-cols-[1fr_320px] gap-6">
    <section aria-label="Chat" className="card p-4">
      <div className="h-[60vh] overflow-y-auto space-y-3" aria-live="polite">
        {!msgs.length && <div className="py-10 text-center"><h1 className="text-3xl font-extrabold mb-5">What are you craving?</h1><div className="flex flex-wrap justify-center gap-2">{ideas.map(i => <button key={i} onClick={() => send(i)} className="chip">{i}</button>)}</div></div>}
        {msgs.map((m, i) => <div key={i} className={'pop ' + (m.kind === 'user' ? 'ml-auto w-fit max-w-[80%] bg-neutral-800 text-white rounded-2xl px-4 py-2' : m.kind === 'tool' ? 'ticket' : m.kind === 'error' ? 'text-red-700' : 'max-w-[85%] bg-orange-50 rounded-2xl px-4 py-2')}><Markdown>{m.text}</Markdown></div>)}
        {placed && <ul aria-label="Live order tracking"><Order key={placed.order_id} first={{ ...placed, restaurant: 'Your order' }} /></ul>}
        {busy && <p className="animate-pulse text-neutral-500">Genie is typing…</p>}
      </div>
      <form className="flex gap-2 mt-3" onSubmit={e => { e.preventDefault(); send(text) }}>
        <button type="button" className="chip" aria-label={voice ? 'Turn spoken replies off' : 'Turn spoken replies on'} onClick={() => { speechSynthesis.cancel(); setVoice(!voice) }}>{voice ? <Volume2 size={18} /> : <VolumeX size={18} />}</button>
        {Speech && <button type="button" className={`chip ${listening ? 'animate-pulse !bg-orange-200' : ''}`} aria-label="Speak your order" disabled={busy} onClick={listen}><Mic size={18} /></button>}
        <input value={text} onChange={e => setText(e.target.value)} maxLength={1000} placeholder="What would you like to eat?" aria-label="Message" />
        <button className="btn" disabled={busy} aria-label="Send"><Send size={18} /></button>
      </form>
    </section>
    <CartPanel version={version} incoming={preview} />
  </div>
}
