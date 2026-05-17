"use client";

import { useState } from "react";
import { BookOpen, MessageSquare, Menu, X } from "lucide-react";
import { ChatPanel } from "@/components/ChatPanel";
import { KnowledgeManager } from "@/components/KnowledgeManager";
import { cn } from "@/lib/utils";

type Tab = "chat" | "knowledge";

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>("chat");
  const [selectedKBs, setSelectedKBs] = useState<string[]>([]);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const toggleKB = (name: string) => {
    setSelectedKBs((prev) =>
      prev.includes(name) ? prev.filter((k) => k !== name) : [...prev, name],
    );
  };

  return (
    <div className="flex h-screen bg-gray-950 text-gray-100">
      {/* Sidebar */}
      <aside
        className={cn(
          "flex flex-col border-r border-gray-800 bg-gray-900 transition-all duration-300 shrink-0",
          sidebarOpen ? "w-72" : "w-0 overflow-hidden",
        )}
      >
        {/* Sidebar header */}
        <div className="p-4 border-b border-gray-800 flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center text-sm font-bold shrink-0">
            A
          </div>
          <div className="min-w-0">
            <p className="font-semibold text-gray-100 truncate">Agentic RAG</p>
            <p className="text-xs text-gray-500">RAG · LLM · Agents</p>
          </div>
        </div>

        {/* Sidebar nav */}
        <nav className="p-2 border-b border-gray-800 flex gap-1">
          {(
            [
              { id: "chat",      label: "Chat",       icon: MessageSquare },
              { id: "knowledge", label: "Knowledge",  icon: BookOpen },
            ] as const
          ).map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={cn(
                "flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-colors",
                activeTab === id
                  ? "bg-brand-700 text-white"
                  : "text-gray-400 hover:text-gray-200 hover:bg-gray-800",
              )}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          ))}
        </nav>

        {/* Sidebar content */}
        <div className="flex-1 overflow-hidden">
          {activeTab === "knowledge" ? (
            <KnowledgeManager selectedKBs={selectedKBs} onToggleKB={toggleKB} />
          ) : (
            <div className="p-4 space-y-3">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Active KBs</p>
              {selectedKBs.length === 0 ? (
                <p className="text-xs text-gray-600">
                  No knowledge bases selected. Go to the Knowledge tab to add and select one.
                </p>
              ) : (
                <div className="space-y-1.5">
                  {selectedKBs.map((kb) => (
                    <div key={kb} className="flex items-center justify-between bg-gray-800 rounded-lg px-3 py-2">
                      <span className="text-sm text-gray-300">📁 {kb}</span>
                      <button
                        onClick={() => toggleKB(kb)}
                        className="text-xs text-gray-500 hover:text-red-400 transition-colors"
                      >
                        remove
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <div className="mt-6 space-y-2">
                <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Tips</p>
                <ul className="text-xs text-gray-600 space-y-1.5 leading-relaxed">
                  <li>💬 <strong className="text-gray-500">Chat</strong> — general RAG conversation</li>
                  <li>🔍 <strong className="text-gray-500">Root Cause</strong> — pass alarm data in metadata</li>
                  <li>📚 <strong className="text-gray-500">Knowledge Q&A</strong> — grounded answers only</li>
                </ul>
              </div>
            </div>
          )}
        </div>
      </aside>

      {/* Main area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar */}
        <header className="flex items-center gap-3 px-4 py-3 border-b border-gray-800 bg-gray-900/50 shrink-0">
          <button
            onClick={() => setSidebarOpen((v) => !v)}
            className="text-gray-400 hover:text-gray-200 transition-colors"
            title="Toggle sidebar"
          >
            {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <div className="flex items-center gap-2 text-sm text-gray-400">
            <span>API:</span>
            <code className="text-xs text-gray-500">
              {process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}
            </code>
          </div>
          {selectedKBs.length > 0 && (
            <div className="ml-auto flex items-center gap-1.5">
              <span className="text-xs text-gray-500">Using:</span>
              {selectedKBs.map((kb) => (
                <span key={kb} className="text-xs px-2 py-0.5 bg-brand-900/40 text-brand-400 rounded border border-brand-800">
                  {kb}
                </span>
              ))}
            </div>
          )}
        </header>

        {/* Chat */}
        <div className="flex-1 overflow-hidden">
          <ChatPanel selectedKBs={selectedKBs} />
        </div>
      </div>
    </div>
  );
}
