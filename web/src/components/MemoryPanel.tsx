import { Search } from "lucide-react";
import { FormEvent, useState } from "react";
import { getMemory, searchMemory } from "../api";
import type { MemoryResult } from "../types";

export default function MemoryPanel() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<MemoryResult[]>([]);
  const [content, setContent] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    try {
      const response = await searchMemory(query.trim());
      setResults(response.results);
      setContent("");
    } finally {
      setBusy(false);
    }
  }

  async function load(result: MemoryResult) {
    const response = await getMemory(result.source_path, Math.max(result.start_line - 3, 1), 40);
    setContent(response.content);
  }

  return (
    <div className="memory-panel">
      <form className="memory-search" onSubmit={submit}>
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search prior research memory"
        />
        <button type="submit" disabled={busy || !query.trim()} title="Search memory">
          <Search size={16} />
        </button>
      </form>
      <div className="memory-results">
        {results.map((result) => (
          <button key={result.memory_id} className="memory-result" type="button" onClick={() => load(result)}>
            <strong>{result.title}</strong>
            <span>{result.source_path}:{result.start_line}-{result.end_line}</span>
            <p>{result.snippet}</p>
            <small>score {result.score} · text {result.text_score} · vector {result.vector_score}</small>
          </button>
        ))}
      </div>
      {content && <pre className="memory-content">{content}</pre>}
    </div>
  );
}
