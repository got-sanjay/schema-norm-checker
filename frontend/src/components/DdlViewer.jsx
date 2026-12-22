import { useState } from 'react'

export default function DdlViewer({ ddl, title = 'Oracle DDL' }) {
  const [feedback, setFeedback] = useState('')

  async function copy() {
    try {
      await navigator.clipboard.writeText(ddl)
      setFeedback('SQL copied.')
    } catch {
      setFeedback('Clipboard unavailable. Use Download .sql instead.')
    }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([`${ddl}\n`], { type: 'text/sql' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'oracle_schema.sql'
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    setFeedback('SQL download started.')
  }

  return (
    <section aria-labelledby="ddl-heading" className="overflow-hidden rounded-xl border border-slate-700 bg-[#0B1324]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-700 bg-[#1E293B] px-3 py-2">
        <h3 id="ddl-heading" className="text-sm font-semibold">{title}</h3>
        <div className="flex gap-3">
          <button onClick={copy} className="min-h-10 text-sm text-sky-300 hover:text-white">Copy SQL</button>
          <button onClick={download} className="min-h-10 text-sm text-sky-300 hover:text-white">Download .sql</button>
        </div>
      </div>
      <pre tabIndex={0} aria-label="Generated Oracle SQL" className="max-h-80 overflow-auto px-3 py-3 font-mono text-xs leading-6 text-slate-200">{ddl}</pre>
      <p className="border-t border-slate-700 px-3 py-2 text-xs text-slate-300">Review the generated DDL before running it.</p>
      {feedback && <p role="status" className="px-3 pb-2 text-sm text-sky-300">{feedback}</p>}
    </section>
  )
}
