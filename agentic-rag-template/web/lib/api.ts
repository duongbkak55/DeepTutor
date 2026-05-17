import type { KnowledgeBase, Source, TurnRequest } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ---- Knowledge Base ----

export async function listKnowledgeBases(): Promise<KnowledgeBase[]> {
  const res = await fetch(`${BASE}/api/v1/knowledge/`);
  if (!res.ok) throw new Error("Failed to fetch knowledge bases");
  return res.json();
}

export async function uploadDocuments(
  kbName: string,
  files: File[],
): Promise<{ indexed: number; skipped: number; errors: string[] }> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${BASE}/api/v1/knowledge/${kbName}/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error("Upload failed");
  return res.json();
}

export async function deleteKnowledgeBase(kbName: string): Promise<void> {
  const res = await fetch(`${BASE}/api/v1/knowledge/${kbName}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Delete failed");
}

export async function searchKnowledgeBase(
  kbName: string,
  query: string,
  topK = 5,
): Promise<{ query: string; content: string; sources: Source[] }> {
  const res = await fetch(
    `${BASE}/api/v1/knowledge/${kbName}/search?query=${encodeURIComponent(query)}&top_k=${topK}`,
    { method: "POST" },
  );
  if (!res.ok) throw new Error("Search failed");
  return res.json();
}

// ---- Capabilities / Tools ----

export async function listCapabilities(): Promise<
  { name: string; description: string; cli_aliases: string[] }[]
> {
  const res = await fetch(`${BASE}/api/v1/capabilities`);
  if (!res.ok) return [];
  return res.json();
}

// ---- WebSocket streaming ----

export function createChatSocket(
  onEvent: (raw: string) => void,
  onClose: () => void,
): WebSocket {
  const wsBase = BASE.replace(/^http/, "ws");
  const ws = new WebSocket(`${wsBase}/api/v1/chat/ws`);
  ws.onmessage = (e) => onEvent(e.data);
  ws.onclose = onClose;
  ws.onerror = (e) => console.error("WS error", e);
  return ws;
}

export function sendTurn(ws: WebSocket, req: TurnRequest): void {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(req));
  }
}
