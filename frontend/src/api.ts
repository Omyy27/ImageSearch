export interface SearchResult {
  id: number;
  filename: string;
  path: string;
  score: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
}

export interface ImageInfo {
  id: number;
  filename: string;
  path: string;
  sha256: string | null;
}

export interface HealthResponse {
  status: string;
  indexed: number;
}

const API_URL: string = (import.meta.env.VITE_API_URL as string | undefined) ?? "";

async function handle<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({}));
    throw new Error(body.detail ?? `Error ${resp.status}`);
  }
  return resp.json() as Promise<T>;
}

export function searchImage(file: File, k = 10): Promise<SearchResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("k", String(k));
  return fetch(`${API_URL}/api/search`, { method: "POST", body: form }).then((r) =>
    handle<SearchResponse>(r),
  );
}

export function uploadImage(file: File): Promise<ImageInfo> {
  const form = new FormData();
  form.append("file", file);
  return fetch(`${API_URL}/api/images`, { method: "POST", body: form }).then((r) =>
    handle<ImageInfo>(r),
  );
}

export function fetchHealth(): Promise<HealthResponse> {
  return fetch(`${API_URL}/api/health`).then((r) => handle<HealthResponse>(r));
}

export function resultSrc(result: SearchResult): string {
  return `${API_URL}/api/images/${result.id}/file`;
}
