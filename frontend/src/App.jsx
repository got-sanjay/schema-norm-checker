import { useState } from 'react'
import { analyzeTable, connectToDatabase } from './services/api'
import AuditWorkspace from './components/AuditWorkspace'
import LoginForm from './components/LoginForm'
import TableSidebar from './components/TableSidebar'

export default function App() {
  const [credentials, setCredentials] = useState(null)
  const [tables, setTables] = useState([])
  const [selectedTable, setSelectedTable] = useState('')
  const [analysis, setAnalysis] = useState(null)
  const [connectionError, setConnectionError] = useState('')
  const [analysisError, setAnalysisError] = useState('')
  const [connecting, setConnecting] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)

  async function connect(connection) {
    setConnecting(true)
    setConnectionError('')
    try {
      const result = await connectToDatabase(connection)
      setCredentials(connection)
      setTables(result.tables)
      setAnalysis(null)
      const firstTable = result.tables[0]?.name || ''
      setSelectedTable(firstTable)
      if (firstTable) await loadAnalysis(firstTable, connection, [])
    } catch (error) {
      setConnectionError(error.message)
    } finally {
      setConnecting(false)
    }
  }

  async function loadAnalysis(table, connection = credentials, dependencies = []) {
    if (!connection || !table) return
    setAnalyzing(true)
    setAnalysisError('')
    try {
      const result = await analyzeTable(table, connection, dependencies)
      setAnalysis(result)
    } catch (error) {
      setAnalysis(null)
      setAnalysisError(error.message)
    } finally {
      setAnalyzing(false)
    }
  }

  function disconnect() {
    setCredentials(null)
    setTables([])
    setSelectedTable('')
    setAnalysis(null)
    setAnalysisError('')
    setConnectionError('')
  }

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="border-b border-slate-700/70 bg-[#10192c]">
        <nav aria-label="Application" className="mx-auto flex min-h-[72px] max-w-[1600px] items-center justify-between gap-3 px-4 sm:px-10">
          <div className="flex items-center gap-3">
            <span className="grid size-9 place-items-center rounded-lg border border-sky-400/30 bg-sky-400/10 text-sky-400">◉</span>
            <span className="font-mono text-base font-bold text-white">Norma<span className="text-sky-400">SQL</span></span>
            <span className="hidden font-mono text-sm text-slate-400 sm:inline">Oracle Schema Analyzer</span>
          </div>
          {credentials && <div className="flex items-center gap-3">
            <span className="hidden rounded-full border border-emerald-400/25 bg-emerald-400/10 px-3 py-1.5 font-mono text-xs text-emerald-300 sm:inline">{credentials.username} @ {credentials.service_name}</span>
            <button onClick={disconnect} className="min-h-11 text-sm text-slate-300 hover:text-white">Disconnect</button>
          </div>}
        </nav>
      </header>
      {!credentials
        ? <LoginForm loading={connecting} error={connectionError} onSubmit={connect} />
        : <div className="mx-auto flex w-full max-w-[1600px] flex-1 flex-col text-slate-100">
          <div className="flex flex-wrap items-center gap-3 border-b border-slate-700/70 bg-[#131e31] px-5 py-3 text-sm">
            <span className="text-sky-400">Schema workspace</span><span className="text-slate-500">/</span><span className="font-mono text-slate-300">{credentials.username}</span>
            <span className="ml-auto flex items-center gap-2 text-slate-300"><span className="size-1.5 rounded-full bg-emerald-400" />Connected · Read-only queries</span>
          </div>
          <div className="grid flex-1 md:grid-cols-[260px_minmax(0,1fr)]">
            <TableSidebar
              tables={tables}
              selected={selectedTable}
              onSelect={table => {
                setSelectedTable(table)
                setAnalysis(null)
                loadAnalysis(table, credentials, [])
              }}
            />
            <div className="min-w-0">
              {analysisError && <p role="alert" className="m-5 rounded-lg border border-rose-400/30 bg-rose-400/10 p-3 text-sm text-rose-200">{analysisError}</p>}
              {analyzing && !analysis && <p role="status" className="m-5 text-sm text-slate-300">Loading table metadata…</p>}
              {analysis && <AuditWorkspace
                key={analysis.table}
                analysis={analysis}
                loading={analyzing}
                onAnalyzeDependencies={dependencies => loadAnalysis(analysis.table, credentials, dependencies)}
              />}
              {!tables.length && <p className="p-8 text-sm text-slate-300">No tables were found in this schema.</p>}
            </div>
          </div>
        </div>}
    </div>
  )
}
