import { useMemo, useState } from 'react'
import DdlViewer from './DdlViewer'

const statusClass = {
  passed: 'border-emerald-400/25 bg-emerald-400/10 text-emerald-300',
  violated: 'border-rose-400/25 bg-rose-400/10 text-rose-300',
  not_assessed: 'border-amber-400/25 bg-amber-400/10 text-amber-300',
}

function parseDependencies(value) {
  if (!value.trim()) return []
  return value.split('\n').filter(line => line.trim()).map((line, index) => {
    const [left, right, ...extra] = line.split('->')
    if (!right || extra.length) throw new Error(`Line ${index + 1}: use the format A, B -> C.`)
    const determinant = left.split(',').map(column => column.trim()).filter(Boolean)
    const dependent = right.split(',').map(column => column.trim()).filter(Boolean)
    if (!determinant.length || !dependent.length) {
      throw new Error(`Line ${index + 1}: both sides need at least one column.`)
    }
    return { determinant, dependent }
  })
}

export default function AuditWorkspace({ analysis, loading, onAnalyzeDependencies }) {
  const [dependencyText, setDependencyText] = useState('')
  const [dependencyError, setDependencyError] = useState('')
  const [rowsExpanded, setRowsExpanded] = useState(false)
  const keyByColumn = useMemo(() => {
    const keysByColumn = new Map()
    analysis.keys.forEach(key => {
      key.columns.forEach(column => {
        if (!keysByColumn.has(column)) keysByColumn.set(column, key)
      })
    })
    return keysByColumn
  }, [analysis.keys])

  async function submitDependencies(event) {
    event.preventDefault()
    try {
      setDependencyError('')
      await onAnalyzeDependencies(parseDependencies(dependencyText))
    } catch (error) {
      setDependencyError(error.message)
    }
  }

  return (
    <main className="workspace min-w-0 space-y-6 p-5 sm:p-8">
      <header>
        <p className="mb-2 font-mono text-sm text-sky-300">01 / NORMALIZATION AUDIT</p>
        <h1 className="break-all font-mono text-xl font-bold tracking-tight text-white sm:text-2xl">{analysis.table}</h1>
        <p className="mt-2 text-sm text-slate-300">Schema metadata, key constraints, and sampled rows</p>
        <div className="mt-5 flex flex-wrap gap-2">
          {analysis.normal_forms.map(form => (
            <span key={form.form} className={`rounded-md border px-2 py-1 font-mono text-xs ${statusClass[form.status]}`}>
              {form.form} {form.status.replace('_', ' ')}
            </span>
          ))}
        </div>
      </header>

      <section className="overflow-hidden rounded-xl border border-slate-700 bg-[#1E293B]" aria-labelledby="schema-heading">
        <div className="flex items-center justify-between gap-2 px-4 py-4">
          <h2 id="schema-heading" className="font-semibold">Current Table Schema</h2>
          <span className="text-sm text-slate-400">{analysis.columns.length} columns</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[420px] text-left text-sm">
            <thead className="border-y border-slate-700 bg-[#172235] text-slate-300">
              <tr><th scope="col" className="px-4 py-2.5">Column</th><th scope="col" className="px-3 py-2.5">Data type</th><th scope="col" className="px-3 py-2.5">Nullable</th><th scope="col" className="px-3 py-2.5">Key</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-700/70 font-mono">
              {analysis.columns.map(column => {
                const key = keyByColumn.get(column.name)
                return <tr key={column.name}>
                  <td className="break-all px-4 py-3">{column.name}</td>
                  <td className="break-all px-3 py-3 text-sky-300">{column.data_type}</td>
                  <td className="px-3 py-3 text-slate-300">{column.nullable ? 'YES' : 'NO'}</td>
                  <td className="px-3 py-3 text-amber-300">{key?.kind === 'primary' ? 'PK' : key?.kind === 'unique' ? 'UK' : '—'}</td>
                </tr>
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-xl border border-slate-700 bg-[#1E293B] p-4 sm:p-5" aria-labelledby="dependency-heading">
        <h2 id="dependency-heading" className="font-semibold">Functional Dependencies</h2>
        <p className="mt-1 text-sm leading-6 text-slate-300">
          Optional: enter known dependencies, one per line (for example, <code className="text-sky-300">STUDENT_ID -&gt; STUDENT_NAME</code>). These are used for the 2NF, 3NF, and BCNF checks.
        </p>
        <form className="mt-3 space-y-3" onSubmit={submitDependencies}>
          <textarea
            aria-label="Functional dependencies"
            value={dependencyText}
            onChange={event => setDependencyText(event.target.value)}
            rows={3}
            placeholder={'STUDENT_ID -> STUDENT_NAME\nCOURSE_ID -> COURSE_TITLE'}
            className="w-full rounded-lg border border-slate-600 bg-[#0F172A] p-3 font-mono text-sm text-white placeholder:text-slate-500"
          />
          {dependencyError && <p role="alert" className="text-sm text-rose-300">{dependencyError}</p>}
          <button disabled={loading} type="submit" className="min-h-10 rounded-lg bg-sky-400 px-4 text-sm font-semibold text-slate-950 hover:bg-sky-300 disabled:opacity-60">
            {loading ? 'Analyzing…' : 'Analyze Dependencies'}
          </button>
        </form>
      </section>

      <section className="rounded-xl border border-slate-700 bg-[#1E293B] p-4 sm:p-5" aria-labelledby="findings-heading">
        <h2 id="findings-heading" className="font-semibold">Audit Findings</h2>
        {analysis.findings.length
          ? <ul className="mt-3 list-disc space-y-2 pl-5 text-sm leading-6 text-slate-300">{analysis.findings.map((finding, index) => <li key={index}>{finding}</li>)}</ul>
          : <p className="mt-2 text-sm text-emerald-300">No violations found in the supplied dependencies.</p>}
      </section>

      {analysis.recommended_tables.length > 0 && <section className="rounded-xl border border-sky-400/25 bg-sky-400/5 p-4 sm:p-5" aria-labelledby="recommendations-heading">
        <h2 id="recommendations-heading" className="font-semibold">Suggested 3NF Decomposition</h2>
        <p className="mt-1 text-sm text-slate-300">Dependency-preserving relations generated from the supplied functional dependencies.</p>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {analysis.recommended_tables.map(table => <article key={table.name} className="rounded-lg border border-slate-700 bg-[#131d30] p-3">
            <h3 className="font-mono text-sm font-semibold text-sky-300">{table.name}</h3>
            <p className="mt-1 break-words font-mono text-xs leading-5 text-slate-300">{table.columns.join(', ')}</p>
            <p className="mt-2 text-xs text-amber-300">PK: {table.primary_key.join(', ')}</p>
          </article>)}
        </div>
      </section>}

      <section className="overflow-hidden rounded-xl border border-slate-700 bg-[#1E293B]">
        <button aria-expanded={rowsExpanded} onClick={() => setRowsExpanded(value => !value)} className="flex min-h-12 w-full items-center justify-between px-4 text-left font-semibold">
          <span>Sample rows ({analysis.sample_rows.length})</span><span className="text-slate-400">{rowsExpanded ? '−' : '+'}</span>
        </button>
        {rowsExpanded && <pre className="max-h-72 overflow-auto border-t border-slate-700 p-4 text-xs leading-5 text-slate-300">{JSON.stringify(analysis.sample_rows, null, 2)}</pre>}
      </section>

      <DdlViewer
        ddl={analysis.recommended_ddl || analysis.ddl}
        title={analysis.recommended_ddl ? 'Suggested 3NF Oracle DDL' : 'Current Table Oracle DDL'}
      />
    </main>
  )
}
