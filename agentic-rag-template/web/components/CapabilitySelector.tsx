"use client";

import { cn } from "@/lib/utils";
import type { Capability } from "@/lib/types";

const CAPABILITIES: { id: Capability; label: string; description: string; icon: string }[] = [
  { id: "chat",         label: "Chat",          description: "General RAG-augmented conversation", icon: "💬" },
  { id: "rca",          label: "Root Cause",    description: "Analyze alarms & find root cause",   icon: "🔍" },
  { id: "knowledge_qa", label: "Knowledge Q&A", description: "Grounded answers with citations",    icon: "📚" },
];

interface Props {
  value: Capability;
  onChange: (cap: Capability) => void;
}

export function CapabilitySelector({ value, onChange }: Props) {
  return (
    <div className="flex gap-2 flex-wrap">
      {CAPABILITIES.map((cap) => (
        <button
          key={cap.id}
          onClick={() => onChange(cap.id)}
          title={cap.description}
          className={cn(
            "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-all border",
            value === cap.id
              ? "bg-brand-600 border-brand-500 text-white shadow-md shadow-brand-900/40"
              : "bg-gray-800 border-gray-700 text-gray-300 hover:bg-gray-700 hover:text-white",
          )}
        >
          <span>{cap.icon}</span>
          <span>{cap.label}</span>
        </button>
      ))}
    </div>
  );
}
