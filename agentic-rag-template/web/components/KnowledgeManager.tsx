"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Upload, Trash2, RefreshCw, Search, CheckCircle2, AlertCircle, FolderOpen } from "lucide-react";
import { deleteKnowledgeBase, listKnowledgeBases, searchKnowledgeBase, uploadDocuments } from "@/lib/api";
import type { KnowledgeBase } from "@/lib/types";
import { cn } from "@/lib/utils";

interface Props {
  selectedKBs: string[];
  onToggleKB: (name: string) => void;
}

export function KnowledgeManager({ selectedKBs, onToggleKB }: Props) {
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploadKb, setUploadKb] = useState("");
  const [newKbName, setNewKbName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [searchKb, setSearchKb] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResult, setSearchResult] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const data = await listKnowledgeBases();
      setKbs(data);
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const handleUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const kb = uploadKb || newKbName.trim();
    if (!kb) { setUploadMsg({ ok: false, text: "Enter a knowledge base name first." }); return; }

    setUploading(true);
    setUploadMsg(null);
    try {
      const res = await uploadDocuments(kb, Array.from(files));
      setUploadMsg({ ok: true, text: `Indexed ${res.indexed} document(s). ${res.errors.length ? `Errors: ${res.errors.join(", ")}` : ""}` });
      await refresh();
    } catch (err) {
      setUploadMsg({ ok: false, text: String(err) });
    } finally {
      setUploading(false);
      setNewKbName("");
    }
  };

  const handleDelete = async (name: string) => {
    if (!confirm(`Delete knowledge base "${name}"?`)) return;
    await deleteKnowledgeBase(name);
    await refresh();
  };

  const handleSearch = async () => {
    if (!searchKb || !searchQuery.trim()) return;
    setSearchResult(null);
    const res = await searchKnowledgeBase(searchKb, searchQuery);
    setSearchResult(res.content || "No results found.");
  };

  return (
    <div className="flex flex-col h-full overflow-y-auto">
      <div className="p-4 border-b border-gray-800 flex items-center justify-between">
        <h2 className="font-semibold text-gray-200">Knowledge Bases</h2>
        <button onClick={refresh} disabled={loading} title="Refresh" className="text-gray-400 hover:text-gray-200">
          <RefreshCw className={cn("w-4 h-4", loading && "animate-spin")} />
        </button>
      </div>

      <div className="p-4 space-y-5">

        {/* KB List */}
        <div className="space-y-2">
          {kbs.length === 0 && !loading && (
            <p className="text-sm text-gray-500 text-center py-4">No knowledge bases yet.</p>
          )}
          {kbs.map((kb) => (
            <div
              key={kb.name}
              className={cn(
                "rounded-xl border p-3 transition-all",
                selectedKBs.includes(kb.name)
                  ? "border-brand-500 bg-brand-900/20"
                  : "border-gray-700 bg-gray-800/50",
              )}
            >
              <div className="flex items-start justify-between gap-2">
                <button
                  onClick={() => onToggleKB(kb.name)}
                  className="flex items-center gap-2 text-left flex-1 min-w-0"
                >
                  <FolderOpen className={cn("w-4 h-4 shrink-0", selectedKBs.includes(kb.name) ? "text-brand-400" : "text-gray-500")} />
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-gray-200 truncate">{kb.name}</p>
                    <p className="text-xs text-gray-500">{kb.files.length} file(s)</p>
                  </div>
                </button>
                <div className="flex gap-1 shrink-0">
                  <button
                    onClick={() => { setUploadKb(kb.name); fileInputRef.current?.click(); }}
                    className="p-1.5 rounded-lg text-gray-400 hover:text-brand-400 hover:bg-brand-900/30 transition-colors"
                    title="Upload to this KB"
                  >
                    <Upload className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleDelete(kb.name)}
                    className="p-1.5 rounded-lg text-gray-400 hover:text-red-400 hover:bg-red-900/30 transition-colors"
                    title="Delete KB"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
              {kb.files.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {kb.files.map((f) => (
                    <span key={f} className="text-xs px-1.5 py-0.5 bg-gray-700 text-gray-400 rounded">
                      {f}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Create new KB + Upload */}
        <div className="border border-dashed border-gray-700 rounded-xl p-4 space-y-3">
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Upload Documents</p>
          <input
            type="text"
            value={newKbName}
            onChange={(e) => { setNewKbName(e.target.value); setUploadKb(""); }}
            placeholder="New KB name (or click Upload on existing KB)"
            className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:outline-none focus:border-brand-500"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="w-full flex items-center justify-center gap-2 py-2 bg-brand-700 hover:bg-brand-600 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-50"
          >
            <Upload className="w-4 h-4" />
            {uploading ? "Indexing…" : "Choose files & Index"}
          </button>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.txt,.md,.json,.html,.csv"
            className="hidden"
            onChange={(e) => handleUpload(e.target.files)}
          />
          {uploadMsg && (
            <div className={cn("flex items-start gap-2 text-xs rounded-lg p-2", uploadMsg.ok ? "bg-green-900/30 text-green-400" : "bg-red-900/30 text-red-400")}>
              {uploadMsg.ok ? <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 shrink-0" /> : <AlertCircle className="w-3.5 h-3.5 mt-0.5 shrink-0" />}
              {uploadMsg.text}
            </div>
          )}
        </div>

        {/* Test Retrieval */}
        {kbs.length > 0 && (
          <div className="border border-gray-700 rounded-xl p-4 space-y-3">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Test Retrieval</p>
            <select
              value={searchKb}
              onChange={(e) => setSearchKb(e.target.value)}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-brand-500"
            >
              <option value="">Select KB…</option>
              {kbs.map((kb) => <option key={kb.name} value={kb.name}>{kb.name}</option>)}
            </select>
            <div className="flex gap-2">
              <input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                placeholder="Search query…"
                className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:outline-none focus:border-brand-500"
              />
              <button
                onClick={handleSearch}
                disabled={!searchKb || !searchQuery.trim()}
                className="px-3 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg text-gray-200 transition-colors disabled:opacity-40"
              >
                <Search className="w-4 h-4" />
              </button>
            </div>
            {searchResult && (
              <div className="bg-gray-800 rounded-lg p-3 text-xs text-gray-300 max-h-40 overflow-y-auto whitespace-pre-wrap border border-gray-700">
                {searchResult}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
