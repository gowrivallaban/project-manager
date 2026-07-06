import { useEffect, useRef, useState } from "react";
import { Alert, Button, Drawer, Empty, Input, Space, Spin, Tag, Typography } from "antd";
import { RobotOutlined, SendOutlined } from "@ant-design/icons";
import { useConfig } from "../config/ConfigContext";
import { useChatStream } from "./useChatStream";
import PendingActionCard from "./PendingActionCard";

/** Floating AI assistant. Hidden entirely when ai.enabled is false in config. */
export default function ChatPanel({ projectId }: { projectId?: number }) {
  const config = useConfig();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const { messages, streamingText, activities, pending, busy, error, send, resolvePending } =
    useChatStream(projectId);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages, streamingText, activities, pending]);

  if (!config.ai?.enabled) return null;

  const submit = () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    send(text);
  };

  const bubbles = messages.filter(
    (m) => (m.role === "user" || m.role === "assistant") && m.content?.trim(),
  );
  const empty = bubbles.length === 0 && !streamingText && !busy;

  return (
    <>
      <Button
        type="primary"
        shape="round"
        size="large"
        icon={<RobotOutlined />}
        onClick={() => setOpen(true)}
        style={{ position: "fixed", right: 24, bottom: 24, zIndex: 1000, boxShadow: "0 4px 12px rgba(0,0,0,.2)" }}
      >
        Ask AI
      </Button>

      <Drawer
        title={
          <Space>
            <RobotOutlined /> {config.app.name} Assistant
          </Space>
        }
        width={440}
        open={open}
        onClose={() => setOpen(false)}
        styles={{ body: { display: "flex", flexDirection: "column", padding: 16 } }}
      >
        <div ref={scrollRef} style={{ flex: 1, overflowY: "auto", marginBottom: 12 }}>
          {empty ? (
            <div style={{ marginTop: 24 }}>
              <Empty description="Ask about your projects, risks and milestones" />
              <Space direction="vertical" style={{ width: "100%", marginTop: 16 }}>
                {config.ai.suggestions?.map((s) => (
                  <Button key={s} block style={{ textAlign: "left" }} onClick={() => send(s)}>
                    {s}
                  </Button>
                ))}
              </Space>
            </div>
          ) : (
            <Space direction="vertical" style={{ width: "100%" }} size={12}>
              {bubbles.map((m, i) => (
                <Bubble key={i} role={m.role as "user" | "assistant"} text={m.content ?? ""} />
              ))}
              {activities.map((a, i) => (
                <Tag key={`act-${i}`} color="blue" style={{ whiteSpace: "normal" }}>
                  {a}
                </Tag>
              ))}
              {streamingText && <Bubble role="assistant" text={streamingText} />}
              {busy && !streamingText && <Spin size="small" />}
              {pending && (
                <PendingActionCard action={pending} disabled={busy} onResolve={resolvePending} />
              )}
            </Space>
          )}
          {error && <Alert type="error" showIcon message={error} style={{ marginTop: 12 }} />}
        </div>

        <Space.Compact style={{ width: "100%" }}>
          <Input.TextArea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question…"
            autoSize={{ minRows: 1, maxRows: 4 }}
            onPressEnter={(e) => {
              if (!e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
            disabled={busy}
          />
          <Button type="primary" icon={<SendOutlined />} onClick={submit} loading={busy} />
        </Space.Compact>
      </Drawer>
    </>
  );
}

function Bubble({ role, text }: { role: "user" | "assistant"; text: string }) {
  const isUser = role === "user";
  return (
    <div style={{ display: "flex", justifyContent: isUser ? "flex-end" : "flex-start" }}>
      <div
        style={{
          maxWidth: "85%",
          padding: "8px 12px",
          borderRadius: 10,
          background: isUser ? "#1668dc" : "#f0f2f5",
          color: isUser ? "#fff" : "inherit",
          whiteSpace: "pre-wrap",
          wordBreak: "break-word",
        }}
      >
        <Typography.Text style={{ color: isUser ? "#fff" : "inherit" }}>{text}</Typography.Text>
      </div>
    </div>
  );
}
