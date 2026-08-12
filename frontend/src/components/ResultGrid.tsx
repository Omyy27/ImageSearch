import type { SearchResult } from "../api";
import { resultSrc } from "../api";

interface Props {
  results: SearchResult[];
  queryName: string;
}

function ScoreBadge({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const tone =
    pct >= 90
      ? "bg-emerald-100 text-emerald-800"
      : pct >= 70
        ? "bg-lime-100 text-lime-800"
        : "bg-slate-100 text-slate-700";
  return (
    <span
      className={`absolute right-2 top-2 rounded-full px-2 py-0.5 text-xs font-semibold ${tone}`}
    >
      {pct}%
    </span>
  );
}

export default function ResultGrid({ results, queryName }: Props) {
  if (results.length === 0) {
    return (
      <p className="py-8 text-center text-slate-500">
        Sin resultados para &ldquo;{queryName}&rdquo;
      </p>
    );
  }
  return (
    <div>
      <p className="mb-4 text-sm text-slate-600">
        {results.length} resultados para{" "}
        <span className="font-semibold">{queryName}</span>
      </p>
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
        {results.map((result) => (
          <figure
            key={result.id}
            className="group relative overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
          >
            <ScoreBadge score={result.score} />
            <img
              src={resultSrc(result)}
              alt={result.filename}
              loading="lazy"
              className="aspect-square w-full object-cover transition-transform group-hover:scale-105"
            />
            <figcaption className="truncate border-t border-slate-100 px-3 py-2 text-xs text-slate-600">
              {result.filename}
            </figcaption>
          </figure>
        ))}
      </div>
    </div>
  );
}
