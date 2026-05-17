"use client";

import type { Source } from "@/lib/types";
import { cn } from "@/lib/utils";

interface Props {
  sources: Source[];
}

export function SourcesPanel({ sources }: Props) {
  if (!sources.length) return null;

  return (
    <div className="mt-3 space-y-2">
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">
        Sources ({sources.length})
      </p>
      <div className="space-y-1.5">
        {sources.map((src, i) => (
          <div
            key={i}
            className="flex gap-3 rounded-lg bg-gray-800/60 border border-gray-700/50 p-3 text-sm"
          >
            <span className="shrink-0 w-5 h-5 rounded-full bg-brand-700 text-white text-xs flex items-center justify-center font-bold">
              {i + 1}
            </span>
            <div className="min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className="font-medium text-gray-200 truncate">{src.title}</span>
                {src.page && (
                  <span className="text-xs text-gray-500 shrink-0">p.{src.page}</span>
                )}
                <span
                  className={cn(
                    "ml-auto shrink-0 text-xs px-1.5 py-0.5 rounded font-mono",
                    src.score >= 0.85
                      ? "bg-green-900/50 text-green-400"
                      : src.score >= 0.7
                      ? "bg-yellow-900/50 text-yellow-400"
                      : "bg-gray-700 text-gray-400",
                  )}
                >
                  {(src.score * 100).toFixed(0)}%
                </span>
              </div>
              <p className="text-gray-400 text-xs line-clamp-2">{src.content}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
