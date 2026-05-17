"use client";

import { useEffect, useRef } from "react";
import type { Message } from "@/lib/types";
import { SourcesPanel } from "./SourcesPanel";
import { cn, formatTimestamp } from "@/lib/utils";

interface Props {
  messages: Message[];
}

export function MessageList({ messages }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (!messages.length) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-600">
        <div className="text-center space-y-3">
          <p className="text-4xl">🤖</p>
          <p className="text-lg font-medium text-gray-400">Start a conversation</p>
          <p className="text-sm text-gray-600">
            Select a capability above, then type your message.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
      {messages.map((msg) => (
        <div key={msg.id} className={cn("flex gap-3", msg.role === "user" ? "justify-end" : "")}>
          {msg.role === "assistant" && (
            <div className="shrink-0 w-8 h-8 rounded-full bg-brand-700 flex items-center justify-center text-sm">
              🤖
            </div>
          )}

          <div className={cn("max-w-[75%]", msg.role === "user" ? "items-end" : "")}>
            {/* Thinking / stages */}
            {msg.thinking && msg.thinking.length > 0 && (
              <div className="mb-2 space-y-1">
                {msg.thinking.map((t, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-gray-500 italic">
                    <span className="w-3 h-3 border border-gray-600 rounded-full animate-spin border-t-gray-400" />
                    {t}
                  </div>
                ))}
              </div>
            )}

            {/* Capability badge */}
            {msg.capability && msg.role === "assistant" && (
              <div className="mb-1">
                <span className="text-xs px-2 py-0.5 rounded-full bg-gray-800 text-gray-400 border border-gray-700">
                  {msg.capability}
                </span>
              </div>
            )}

            {/* Bubble */}
            <div
              className={cn(
                "rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap",
                msg.role === "user"
                  ? "bg-brand-600 text-white rounded-tr-sm"
                  : "bg-gray-800 text-gray-100 rounded-tl-sm border border-gray-700",
              )}
            >
              {msg.content}
              {msg.isStreaming && (
                <span className="inline-block w-1.5 h-4 ml-0.5 bg-gray-300 animate-blink" />
              )}
            </div>

            {/* Sources */}
            {msg.sources && msg.sources.length > 0 && (
              <SourcesPanel sources={msg.sources} />
            )}

            {/* Timestamp */}
            <p className="mt-1 text-xs text-gray-600 px-1">
              {formatTimestamp(msg.timestamp)}
            </p>
          </div>

          {msg.role === "user" && (
            <div className="shrink-0 w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center text-sm">
              👤
            </div>
          )}
        </div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
