"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Send, Square } from "lucide-react";
import type { Capability, Message, Source, StreamEvent } from "@/lib/types";
import { createChatSocket, sendTurn } from "@/lib/api";
import { generateId } from "@/lib/utils";
import { MessageList } from "./MessageList";
import { CapabilitySelector } from "./CapabilitySelector";

interface Props {
  selectedKBs: string[];
}

export function ChatPanel({ selectedKBs }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [capability, setCapability] = useState<Capability>("chat");
  const [sessionId] = useState(generateId());
  const [isStreaming, setIsStreaming] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const activeIdRef = useRef<string | null>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Connect WebSocket on mount
  useEffect(() => {
    const ws = createChatSocket(handleWsEvent, () => {
      setIsStreaming(false);
    });
    wsRef.current = ws;
    return () => ws.close();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleWsEvent = useCallback((raw: string) => {
    let event: StreamEvent;
    try { event = JSON.parse(raw); }
    catch { return; }

    const id = activeIdRef.current;
    if (!id) return;

    setMessages((prev) => {
      const idx = prev.findIndex((m) => m.id === id);
      if (idx === -1) return prev;
      const msg = { ...prev[idx] };

      switch (event.type) {
        case "content":
          msg.content += event.content;
          msg.isStreaming = true;
          break;

        case "thinking":
          msg.thinking = [...(msg.thinking || []), event.content];
          break;

        case "sources": {
          const srcs = (event.metadata?.sources as Source[]) || [];
          msg.sources = srcs;
          break;
        }

        case "stage_start":
          msg.stages = [...(msg.stages || []), event.stage];
          break;

        case "done":
          msg.isStreaming = false;
          setIsStreaming(false);
          activeIdRef.current = null;
          break;

        case "error":
          msg.content += `\n\n⚠️ ${event.content}`;
          msg.isStreaming = false;
          setIsStreaming(false);
          activeIdRef.current = null;
          break;

        default:
          break;
      }

      const updated = [...prev];
      updated[idx] = msg;
      return updated;
    });
  }, []);

  const sendMessage = useCallback(() => {
    const text = input.trim();
    if (!text || isStreaming || !wsRef.current) return;

    const userMsg: Message = {
      id: generateId(),
      role: "user",
      content: text,
      timestamp: new Date(),
    };

    const assistantId = generateId();
    const assistantMsg: Message = {
      id: assistantId,
      role: "assistant",
      content: "",
      capability,
      timestamp: new Date(),
      isStreaming: true,
      thinking: [],
      sources: [],
    };

    activeIdRef.current = assistantId;
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput("");
    setIsStreaming(true);

    sendTurn(wsRef.current, {
      message: text,
      capability,
      session_id: sessionId,
      knowledge_bases: selectedKBs,
      language: "en",
    });
  }, [input, isStreaming, capability, sessionId, selectedKBs]);

  const stopStreaming = useCallback(() => {
    wsRef.current?.close();
    setIsStreaming(false);
    activeIdRef.current = null;
    // Reconnect for next turn
    const ws = createChatSocket(handleWsEvent, () => setIsStreaming(false));
    wsRef.current = ws;
  }, [handleWsEvent]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Capability selector */}
      <div className="px-4 py-3 border-b border-gray-800 bg-gray-900/50">
        <CapabilitySelector value={capability} onChange={setCapability} />
        {selectedKBs.length > 0 && (
          <div className="mt-2 flex gap-1.5 flex-wrap">
            {selectedKBs.map((kb) => (
              <span key={kb} className="text-xs px-2 py-0.5 bg-gray-800 text-gray-400 rounded border border-gray-700">
                📁 {kb}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Messages */}
      <MessageList messages={messages} />

      {/* Input */}
      <div className="px-4 py-3 border-t border-gray-800 bg-gray-900/50">
        <div className="flex gap-2 items-end">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={`Message (${capability})… Shift+Enter for newline`}
            rows={1}
            disabled={isStreaming}
            className="flex-1 resize-none bg-gray-800 border border-gray-700 rounded-xl px-4 py-2.5 text-sm text-gray-100 placeholder-gray-500 focus:outline-none focus:border-brand-500 disabled:opacity-50 max-h-40"
            style={{ minHeight: "42px" }}
            onInput={(e) => {
              const el = e.currentTarget;
              el.style.height = "auto";
              el.style.height = Math.min(el.scrollHeight, 160) + "px";
            }}
          />

          {isStreaming ? (
            <button
              onClick={stopStreaming}
              className="shrink-0 w-10 h-10 rounded-xl bg-red-600 hover:bg-red-500 flex items-center justify-center transition-colors"
              title="Stop"
            >
              <Square className="w-4 h-4 text-white" />
            </button>
          ) : (
            <button
              onClick={sendMessage}
              disabled={!input.trim()}
              className="shrink-0 w-10 h-10 rounded-xl bg-brand-600 hover:bg-brand-500 flex items-center justify-center transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
              title="Send (Enter)"
            >
              <Send className="w-4 h-4 text-white" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
