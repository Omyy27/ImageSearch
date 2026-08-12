import { useCallback, useEffect, useState } from "react";
import { fetchHealth, searchImage, type SearchResult } from "./api";
import ResultGrid from "./components/ResultGrid";
import UploadBox from "./components/UploadBox";

export default function App() {
  const [query, setQuery] = useState<File | null>(null);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [queryName, setQueryName] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [indexed, setIndexed] = useState<number | null>(null);

  useEffect(() => {
    fetchHealth()
      .then((h) => setIndexed(h.indexed))
      .catch(() => setIndexed(null));
  }, []);

  const handleSelect = useCallback((file: File) => {
    setQuery(file);
    setQueryName(file.name);
    setError(null);
  }, []);

  useEffect(() => {
    if (!query) return;
    let cancelled = false;
    setLoading(true);
    setResults([]);
    searchImage(query)
      .then((resp) => {
        if (!cancelled) {
          setResults(resp.results);
          setQueryName(resp.query);
        }
      })
      .catch((err: Error) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [query]);

  return (
    <div className="min-h-screen">
      <nav className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <a href="/" className="text-lg font-extrabold tracking-tight">
            Search<span className="text-amber-500">.</span>By
          </a>
          <span className="text-sm text-slate-500">
            {indexed !== null
              ? `${indexed.toLocaleString()} imágenes indexadas`
              : "API no disponible"}
          </span>
        </div>
      </nav>

      <main className="mx-auto max-w-5xl px-4 py-10">
        <header className="mb-8 text-center">
          <h1 className="text-3xl font-extrabold text-slate-800">
            Motor de búsqueda basado en imágenes
          </h1>
          <p className="mt-2 text-slate-500">
            Búsqueda por contenido con CLIP y FAISS — arrastra una foto y
            encuentra similares
          </p>
        </header>

        <UploadBox onSelect={handleSelect} disabled={loading} />

        {error && (
          <p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </p>
        )}

        {!loading && results.length > 0 && (
          <section className="mt-10">
            <ResultGrid results={results} queryName={queryName} />
          </section>
        )}
      </main>

      <footer className="py-6 text-center text-sm text-slate-400">
        Search.By · CLIP embeddings + FAISS + FastAPI + React
      </footer>
    </div>
  );
}
