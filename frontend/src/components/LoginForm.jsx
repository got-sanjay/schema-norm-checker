import { useState } from 'react'

const inputClass =
  'h-11 w-full rounded-lg border border-slate-600 bg-[#0F172A] px-3 font-mono text-sm text-white placeholder:text-slate-400'

export default function LoginForm({ loading, error, onSubmit }) {
  const [values, setValues] = useState({
    username: '',
    password: '',
    host: 'localhost',
    port: '1521',
    service_name: 'XE',
  })

  function update(event) {
    setValues(current => ({ ...current, [event.target.name]: event.target.value }))
  }

  function submit(event) {
    event.preventDefault()
    onSubmit({ ...values, port: Number(values.port) })
  }

  return (
    <main className="workspace flex flex-1 flex-col items-center px-4 pb-12 pt-9 sm:pt-12">
      <div className="mb-6 flex flex-wrap items-center justify-center gap-4 font-mono text-xs tracking-wide">
        <span className="text-sky-300">01 / CONNECT</span>
        <span className="text-slate-500">—</span>
        <span className="text-slate-400">02 / ANALYZE</span>
        <span className="text-slate-500">—</span>
        <span className="text-slate-400">03 / REVIEW</span>
      </div>
      <section className="w-full max-w-[480px] overflow-hidden rounded-2xl border border-slate-700 bg-[#1E293B] shadow-2xl shadow-black/30">
        <div className="border-b border-slate-700 bg-[#192437] px-5 py-3 font-mono text-sm text-slate-300 sm:px-7">
          oracle_connection
        </div>
        <div className="px-5 pb-7 pt-6 sm:px-7">
          <div className="mb-5 grid size-12 place-items-center rounded-xl border border-sky-400/30 bg-sky-400/10 text-2xl text-sky-400">
            ◉
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-[28px]">Connect to Oracle</h1>
          <p className="mt-2 text-sm leading-6 text-slate-300">
            Credentials stay in this browser session and are not saved by the application. Use HTTPS for remote deployments.
          </p>
          <form className="mt-6 space-y-4" onSubmit={submit}>
            <label className="block text-sm font-medium text-slate-100">
              Oracle Username
              <input className={`${inputClass} mt-1.5`} name="username" value={values.username} onChange={update} autoComplete="username" required />
            </label>
            <label className="block text-sm font-medium text-slate-100">
              Password
              <input className={`${inputClass} mt-1.5`} name="password" type="password" value={values.password} onChange={update} autoComplete="current-password" required />
            </label>
            <div className="grid grid-cols-[minmax(0,1fr)_100px] gap-3">
              <label className="block text-sm font-medium text-slate-100">
                Host
                <input className={`${inputClass} mt-1.5`} name="host" value={values.host} onChange={update} autoComplete="off" required />
              </label>
              <label className="block text-sm font-medium text-slate-100">
                Port
                <input className={`${inputClass} mt-1.5`} name="port" type="number" min="1" max="65535" value={values.port} onChange={update} required />
              </label>
            </div>
            <label className="block text-sm font-medium text-slate-100">
              Service Name
              <input className={`${inputClass} mt-1.5`} name="service_name" value={values.service_name} onChange={update} autoComplete="off" required />
            </label>
            {error && <p role="alert" className="rounded-lg border border-rose-400/30 bg-rose-400/10 p-3 text-sm text-rose-200">{error}</p>}
            <button disabled={loading} type="submit" className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#38BDF8] px-3 text-sm font-bold text-[#0F172A] hover:bg-sky-300 disabled:cursor-wait disabled:opacity-60">
              {loading ? 'Connecting…' : 'Connect & Scan Schema'}
            </button>
          </form>
        </div>
      </section>
      <footer className="mt-5 max-w-[480px] rounded-lg border border-slate-700 bg-[#131e31] px-3 py-2 text-center text-sm text-slate-300">
        Read-only metadata inspection. Grant only the Oracle privileges required to inspect your schema.
      </footer>
    </main>
  )
}
