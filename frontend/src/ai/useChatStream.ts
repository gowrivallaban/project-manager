import { useCallback, useRef, useState } from "react";
import { TOKEN_KEY } from "../api/client";

// Neutral message format — held here and re-sent verbatim each turn.
export interface ChatMessage {
  role: "user" | "assistant" | "tool";
  content?: string;
  tool_calls?: { id: string; name: string; arguments: Record<string, unknown> }[];
  tool_call_id?: string;
  name?: string;
}

export interface PendingAction {
  tool_call_id: string;
  name: string;
  description: string;
  arguments: Record<string, unknown>;
}

interface Confirm {
  tool_call_id: string;
  approved: boolean;
}

/** Parses an SSE byte stream from POST /api/ai/chat and drives chat state. */
export function useChatStream(projectId?: number) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [streamingText, setStreamingText] = useState("");
  const [activities, setActivities] = useState<string[]>([]);
  const [pending, setPending] = useState<PendingAction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesRef = useRef<ChatMessage[]>([]);

  const runStream = useCallback(
    async (history: ChatMessage[], confirm?: Confirm) => {
      setBusy(true);
      setError(null);
      setStreamingText("");
      setActivities([]);
      setPending(null);

      let text = "";
      try {
        const res = await fetch("/api/ai/chat", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${localStorage.getItem(TOKEN_KEY) ?? ""}`,
          },
          body: JSON.stringify({ messages: history, project_id: projectId, confirm }),
        });
        if (!res.ok || !res.body) {
          setError(res.status === 503 ? "The AI assistant is not enabled." : "Chat request failed.");
          setBusy(false);
          return;
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const frames = buffer.split("\n\n");
          buffer = frames.pop() ?? "";
          for (const frame of frames) {
            let event = "message";
            let data = "";
            for (const line of frame.split("\n")) {
              if (line.startsWith("event:")) event = line.slice(6).trim();
              else if (line.startsWith("data:")) data += line.slice(5).trim();
            }
            if (!data) continue;
            const payload = JSON.parse(data);

            if (event === "text") {
              text += payload.delta;
              setStreamingText(text);
            } else if (event === "tool") {
              setActivities((a) => [...a, payload.label]);
            } else if (event === "pending_action") {
              setPending(payload as PendingAction);
            } else if (event === "complete") {
              const next = payload.messages as ChatMessage[];
              messagesRef.current = next;
              setMessages(next);
              setStreamingText("");
              setActivities([]);
            } else if (event === "error") {
              setError(payload.message);
            }
          }
        }
      } catch {
        setError("Connection interrupted.");
      } finally {
        setBusy(false);
      }
    },
    [projectId],
  );

  const send = useCallback(
    (content: string) => {
      const next = [...messagesRef.current, { role: "user" as const, content }];
      messagesRef.current = next;
      setMessages(next);
      void runStream(next);
    },
    [runStream],
  );

  const resolvePending = useCallback(
    (approved: boolean) => {
      if (!pending) return;
      void runStream(messagesRef.current, { tool_call_id: pending.tool_call_id, approved });
    },
    [pending, runStream],
  );

  const reset = useCallback(() => {
    messagesRef.current = [];
    setMessages([]);
    setStreamingText("");
    setActivities([]);
    setPending(null);
    setError(null);
  }, []);

  return { messages, streamingText, activities, pending, busy, error, send, resolvePending, reset };
}
