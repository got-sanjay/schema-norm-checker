import { useMemo, useState } from 'react'

export default function TableSidebar({ tables, selected, onSelect }) {
  const [query, setQuery] = useState('')
  const shown = useMemo(
    () => tables.filter(table => table.name.toUpperCase().includes(query.trim().toUpperCase())),
    [tables, query],
  )

  return (
    <aside aria-labelledby="table-list-heading" className="border-b border-slate-700/70 bg-[#131d30] p-4 md:border-r">
      <div className="mb-4 flex items-center justify-between gap-2">
        <h2 id="table-list-heading" className="text-sm font-semibold">User Tables</h2>
        <span className="rounded-md border border-slate-600 bg-slate-800 px-2 py-0.5 font-mono text-xs text-slate-300">{shown.length}</span>
      </div>
      <input
        type="search"
        aria-label="Filter tables"
        placeholder="Filter tables..."
        value={query}
        onChange={event => setQuery(event.target.value)}
        className="mb-4 h-11 w-full min-w-0 rounded-lg border border-slate-600 bg-[#0F172A] px-3 font-mono text-sm text-white placeholder:text-slate-400"
      />
      <ul className="space-y-2">
        {shown.map(table => (
          <li key={table.name}>
            <button
              aria-pressed={table.name === selected}
              onClick={() => onSelect(table.name)}
              className={`w-full rounded-lg border px-3 py-3 text-left ${table.name === selected ? 'border-sky-400/40 bg-sky-400/10' : 'border-transparent hover:bg-slate-800'}`}
            >
              <span className="block break-all font-mono text-sm font-semibold text-sky-300">{table.name}</span>
              <span className="mt-1 block text-sm text-slate-400">
                {table.row_count == null ? 'Row count unavailable' : `${table.row_count.toLocaleString()} estimated rows`}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {!shown.length && <p className="text-sm text-slate-300">No matching tables.</p>}
    </aside>
  )
}
