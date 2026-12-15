import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'

const API_BASE = 'http://127.0.0.1:8000'

function shortName(url) {
  return url.replace(/^https?:\/\/github\.com\//, '').replace(/\/$/, '')
}

function githubUrl(repoUrl, filePath, startLine, endLine) {
  const base = repoUrl.replace(/\/$/, '')
  return `${base}/blob/HEAD/${filePath}#L${startLine}-L${endLine}`
}

export default function App() {
  const [repos, setRepos] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [repoInput, setRepoInput] = useState('')
  const [ingesting, setIngesting] = useState(false)
  const [ingestError, setIngestError] = useState('')

  const [mode, setMode] = useState('ask')
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [queryError, setQueryError] = useState('')
  const [historyByRepo, setHistoryByRepo] = useState({})

  const activeRepo = repos.find((r) => r.id === selectedId) || null
  const entries = selectedId ? historyByRepo[selectedId] || [] : []

  async function fetchRepos(selectAfter) {
    try {
      const res = await fetch(`${API_BASE}/repos`)
      if (!res.ok) throw new Error('Failed to load repositories')
      const data = await res.json()
      const list = data.repositories || []
      setRepos(list)
      if (selectAfter) {
        setSelectedId(selectAfter)
      } else if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id)
      }
    } catch {
      setIngestError('Backend not reachable on 127.0.0.1:8000')
    }
  }

  useEffect(() => {
    fetchRepos()
  }, [])

  async function handleIngest(e) {
    e.preventDefault()
    const url = repoInput.trim()
    if (!url) return

    setIngesting(true)
    setIngestError('')
    try {
      const res = await fetch(`${API_BASE}/ingest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_url: url }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Ingest failed')
      setRepoInput('')
      await fetchRepos(data.repo_id)
    } catch (err) {
      setIngestError(err.message)
    } finally {
      setIngesting(false)
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const text = query.trim()
    if (!text || !activeRepo || loading) return

    setLoading(true)
    setQueryError('')
    try {
      const endpoint = mode === 'ask' ? '/ask' : '/search'
      const payload =
        mode === 'ask'
          ? { repo_id: activeRepo.id, question: text, top_k: 5 }
          : { repo_id: activeRepo.id, query: text, top_k: 5 }

      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Request failed')

      const item =
        mode === 'ask'
          ? { type: 'ask', prompt: text, answer: data.answer, citations: data.citations || [] }
          : { type: 'search', prompt: text, results: data.results || [] }

      setHistoryByRepo((prev) => ({
        ...prev,
        [activeRepo.id]: [...(prev[activeRepo.id] || []), item],
      }))
      setQuery('')
    } catch (err) {
      setQueryError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">codeatlas</div>

        <form className="ingest-form" onSubmit={handleIngest}>
          <span className="label">Index Repository</span>
          <input
            type="text"
            placeholder="https://github.com/owner/repo"
            value={repoInput}
            onChange={(e) => setRepoInput(e.target.value)}
            disabled={ingesting}
          />
          <button type="submit" disabled={ingesting || !repoInput.trim()}>
            {ingesting ? 'Indexing...' : 'Index Repo'}
          </button>
          {ingestError && <div className="error-text">{ingestError}</div>}
        </form>

        <span className="label">Repositories ({repos.length})</span>
        <div className="repo-list">
          {repos.map((repo) => (
            <button
              key={repo.id}
              type="button"
              className={`repo-item ${repo.id === selectedId ? 'active' : ''}`}
              onClick={() => setSelectedId(repo.id)}
            >
              <div className="repo-name">{shortName(repo.repo_url)}</div>
              <div className="repo-meta">
                {repo.total_files} files · {repo.total_chunks} chunks
              </div>
            </button>
          ))}
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          {activeRepo ? (
            <a
              className="topbar-repo"
              href={activeRepo.repo_url}
              target="_blank"
              rel="noreferrer"
            >
              {shortName(activeRepo.repo_url)}
            </a>
          ) : (
            <span className="topbar-repo">No repository selected</span>
          )}

          <div className="mode-switch">
            <button
              type="button"
              className={`mode-btn ${mode === 'ask' ? 'active' : ''}`}
              onClick={() => setMode('ask')}
            >
              Ask
            </button>
            <button
              type="button"
              className={`mode-btn ${mode === 'search' ? 'active' : ''}`}
              onClick={() => setMode('search')}
            >
              Hybrid Search
            </button>
          </div>
        </header>

        <section className="feed">
          {!activeRepo ? (
            <div className="empty-state">
              Index a public GitHub repository from the left panel to start querying.
            </div>
          ) : entries.length === 0 ? (
            <div className="empty-state">
              Ask a question about <code>{shortName(activeRepo.repo_url)}</code> or switch to{' '}
              <code>Hybrid Search</code> to inspect raw ranked chunks.
            </div>
          ) : (
            entries.map((entry, idx) => (
              <div className="entry" key={idx}>
                <div className="prompt-box">{entry.prompt}</div>

                {entry.type === 'ask' ? (
                  <div className="response-box">
                    <ReactMarkdown>{entry.answer}</ReactMarkdown>
                    {entry.citations.length > 0 && (
                      <div className="citations">
                        {entry.citations.map((c, i) => (
                          <a
                            key={i}
                            className="citation-link"
                            href={githubUrl(activeRepo.repo_url, c.file_path, c.start_line, c.end_line)}
                            target="_blank"
                            rel="noreferrer"
                          >
                            <span>
                              {c.file_path}:{c.start_line}-{c.end_line}
                            </span>
                            <span className="tag">{c.match_type}</span>
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                ) : (
                  <div>
                    {entry.results.length === 0 ? (
                      <div className="response-box">No matching chunks found.</div>
                    ) : (
                      entry.results.map((r) => (
                        <div className="chunk-card" key={r.chunk_id}>
                          <div className="chunk-header">
                            <a
                              href={githubUrl(activeRepo.repo_url, r.file_path, r.start_line, r.end_line)}
                              target="_blank"
                              rel="noreferrer"
                            >
                              {r.file_path}:{r.start_line}-{r.end_line}
                            </a>
                            <span className="tag">
                              {r.match_type} · score {r.score}
                            </span>
                          </div>
                          <pre className="chunk-code">{r.content}</pre>
                        </div>
                      ))
                    )}
                  </div>
                )}
              </div>
            ))
          )}
        </section>

        <form className="composer" onSubmit={handleSubmit}>
          <div className="composer-inner">
            <input
              type="text"
              placeholder={
                mode === 'ask'
                  ? 'Ask how a function, class, or module works...'
                  : 'Search code chunks by meaning or exact symbol...'
              }
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              disabled={!activeRepo || loading}
            />
            <button type="submit" disabled={!activeRepo || loading || !query.trim()}>
              {loading ? 'Running...' : mode === 'ask' ? 'Ask' : 'Search'}
            </button>
          </div>
          {queryError && (
            <div className="composer-inner" style={{ marginTop: 6 }}>
              <span className="error-text">{queryError}</span>
            </div>
          )}
        </form>
      </main>
    </div>
  )
}
