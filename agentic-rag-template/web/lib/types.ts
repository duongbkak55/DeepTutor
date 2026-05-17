export type StreamEventType =
  | "stage_start" | "stage_end"
  | "thinking" | "observation"
  | "content" | "tool_call" | "tool_result"
  | "progress" | "sources" | "result"
  | "error" | "session" | "done";

export interface StreamEvent {
  type: StreamEventType;
  source: string;
  stage: string;
  content: string;
  metadata: Record<string, unknown>;
  session_id: string;
  turn_id: string;
  seq: number;
  timestamp: number;
}

export interface Source {
  title: string;
  content: string;
  score: number;
  page?: string;
}

export type MessageRole = "user" | "assistant";

export interface Message {
  id: string;
  role: MessageRole;
  content: string;
  sources?: Source[];
  thinking?: string[];
  stages?: string[];
  isStreaming?: boolean;
  capability?: string;
  timestamp: Date;
}

export type Capability = "chat" | "rca" | "knowledge_qa" | string;

export interface KnowledgeBase {
  name: string;
  exists: boolean;
  files: string[];
}

export interface TurnRequest {
  message: string;
  capability: Capability;
  session_id?: string;
  knowledge_bases: string[];
  enabled_tools?: string[];
  language: string;
  config?: Record<string, unknown>;
  metadata?: Record<string, unknown>;
}
