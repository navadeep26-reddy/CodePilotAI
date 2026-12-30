export type Repo = {
  owner: string; name: string; full_name: string; description: string | null;
  language: string | null; stars: number; forks: number; updated_at: string | null;
  default_branch: string; visibility: 'public' | 'private'; url: string;
};
export type Auth = { configured: boolean; connected: boolean; user: {login: string; name: string | null} | null };
export type Entry = { name: string; path: string; type: string; size: number };
export type FileData = { path: string; name: string; size: number; text: string | null; reason: string | null };
export type Commit = { sha: string; message: string; author: string; date: string };
export type Page<T> = { items: T[]; has_more: boolean };

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const result = await fetch('/api' + path, {
    credentials: 'same-origin', ...options,
    headers: {'Content-Type': 'application/json', ...options?.headers},
  });
  const data = await result.json().catch(() => null);
  if (!result.ok) throw new Error(typeof data?.detail === 'string' ? data.detail : 'Request failed (' + result.status + ')');
  return data as T;
}
export const repoPath = (repo: Repo) => '/repositories/' + encodeURIComponent(repo.owner) + '/' + encodeURIComponent(repo.name);
export const query = (params: Record<string, string | number>) => '?' + new URLSearchParams(Object.entries(params).map(([k,v]) => [k,String(v)])).toString();
export function formatDate(value: string | null) {
  if (!value) return 'Unknown';
  const date = new Date(value);
  return isNaN(date.getTime()) ? 'Unknown' : date.toLocaleDateString(undefined, {month: 'short', day: 'numeric', year: 'numeric'});
}
export function filterRepos(repos: Repo[], search: string, language: string, sort: string) {
  const needle = search.trim().toLowerCase();
  return repos.filter(r => (!needle || (r.full_name + ' ' + (r.description || '')).toLowerCase().includes(needle)) && (!language || r.language === language)).sort((a,b) => sort === 'stars' ? b.stars - a.stars : sort === 'name' ? a.full_name.localeCompare(b.full_name) : (b.updated_at || '').localeCompare(a.updated_at || ''));
}
