import type { LayoutData, LayoutStats } from './types'

const BASE = '/api'

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const detail = await res.text()
    throw new Error(`API ${res.status}: ${detail}`)
  }
  return res.json() as Promise<T>
}

export async function fetchLayout(): Promise<LayoutData> {
  const res = await fetch(`${BASE}/layout`)
  return handleResponse<LayoutData>(res)
}

export async function fetchStats(): Promise<LayoutStats> {
  const res = await fetch(`${BASE}/layout/stats`)
  return handleResponse<LayoutStats>(res)
}

export async function uploadCSV(file: File): Promise<LayoutData> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/layout/upload`, { method: 'POST', body: form })
  return handleResponse<LayoutData>(res)
}

export async function replaceLayout(nodes: LayoutData['nodes'], links: LayoutData['links']): Promise<LayoutData> {
  const res = await fetch(`${BASE}/layout`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nodes, links }),
  })
  return handleResponse<LayoutData>(res)
}

export async function addNode(x: number, y: number, z?: number, strand?: number, tags?: string[]): Promise<LayoutData> {
  const body: Record<string, unknown> = { x, y }
  if (z !== undefined) body.z = z
  if (strand !== undefined) body.strand = strand
  if (tags !== undefined && tags.length > 0) body.tags = tags
  const res = await fetch(`${BASE}/node`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  return handleResponse<LayoutData>(res)
}

export async function deleteNode(id: number): Promise<LayoutData> {
  const res = await fetch(`${BASE}/node/${id}`, { method: 'DELETE' })
  return handleResponse<LayoutData>(res)
}

export async function patchNode(
  id: number,
  fields: { x?: number; y?: number; z?: number; tags?: string[] },
): Promise<LayoutData> {
  const res = await fetch(`${BASE}/node/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(fields),
  })
  return handleResponse<LayoutData>(res)
}

export function exportCSVUrl(): string {
  return `${BASE}/export/csv`
}

export function exportJSONUrl(): string {
  return `${BASE}/export/json`
}
