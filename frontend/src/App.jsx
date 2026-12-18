import { useCallback, useEffect, useRef, useState } from "react";
import "./App.css";

import { request } from "./api.js";

function App() {
  const [thread] = useState(() => {
    const id = sessionStorage.getItem("shopagent-thread") || crypto.randomUUID();
    sessionStorage.setItem("shopagent-thread", id);
    return id;
  });
  const [tokenInput, setTokenInput] = useState("");
  const [token, setToken] = useState("");
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [retry, setRetry] = useState(null);
  const [approvals, setApprovals] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const end = useRef(null);
  const lock = useRef(false);
  const approval = approvals[0];

  const recover = useCallback(async (accessToken, signal) => {
    const data = await request(`/api/chat/${thread}/pending`, accessToken, undefined, signal);
    setApprovals(data.flatMap((entry) => entry.approval ? [entry.approval] : []));
  }, [thread]);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [messages, approvals, busy]);

  function append(role, content) {
    setMessages((previous) => [...previous, { id: crypto.randomUUID(), role, content }]);
  }

  async function run(task, onError) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (failure) {
      setError(failure.name === "TimeoutError" ? "The request timed out. Check pending approvals or retry the same message." : failure.message);
      await onError?.(failure);
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  function connect(event) {
    event.preventDefault();
    const candidate = tokenInput.trim();
    if (!candidate) return;
    run(async () => {
      await recover(candidate);
      setToken(candidate);
      setTokenInput("");
      setMessages([]);
      setInput("");
      setRetry(null);
    });
  }

  function send(event, existing) {
    event?.preventDefault();
    if (lock.current || !token || approval || (!existing && !input.trim())) return;
    const body = existing || { message: input.trim(), request_id: crypto.randomUUID(), thread_id: thread };
    if (!existing) {
      append("user", body.message);
      setInput("");
    }
    setRetry(null);
    run(async () => {
      const data = await request("/api/chat", token, body);
      if (data.approval) setApprovals([data.approval]);
      if (data.message) append("assistant", data.message);
    }, (failure) => {
      if (!failure.status || failure.status >= 500 || failure.status === 429) setRetry(body);
    });
  }

  function decide(approved) {
    run(async () => {
      const data = await request("/api/chat/approve", token, {
        thread_id: thread, approval_id: approval.approval_id, approved,
      });
      setApprovals((previous) => previous.filter((item) => item.approval_id !== approval.approval_id));
      if (data.message) append("assistant", data.message);
    }, async (failure) => {
      if (failure.status === 409) {
        await recover(token).catch(() => {});
        setError("This approval is no longer pending. Check the current order status before trying again.");
      }
    });
  }

  return (
    <div className="app">
      <header className="header">
        <div><h1>ShopAgent</h1><p>Customer support</p></div>
        {token && <button disabled={busy} onClick={() => {
          setToken(""); setInput(""); setMessages([]); setApprovals([]); setRetry(null); setError("");
        }}>Disconnect</button>}
      </header>
      <main className="chat-container">
        {!token && <form className="welcome" onSubmit={connect}>
          <h2>Connect your support session</h2>
          <label htmlFor="access-token">Access token from your identity provider</label>
          <input id="access-token" type="password" autoComplete="off" value={tokenInput}
            disabled={busy} onChange={(event) => setTokenInput(event.target.value)} />
          <button disabled={busy || !tokenInput.trim()}>Connect</button>
        </form>}
        {token && messages.length === 0 && <div className="welcome">
          <h2>How can we help?</h2>
          <p>Ask about an order, delivery, returns, or refunds. Type /support for human help.</p>
        </div>}
        <div className="messages" role="log" aria-label="Conversation">
          {messages.map(({ id, role, content }) => <div key={id} className={`message ${role}`}>
            <div className="bubble">{content}</div>
          </div>)}
        </div>
        {busy && <p role="status">Working on your request…</p>}
        {error && <p role="alert">{error}</p>}
        {token && <button disabled={busy} onClick={() => run(() => recover(token))}>Check pending approvals</button>}
        {retry && !approval && <button disabled={busy} onClick={() => send(null, retry)}>Retry last message</button>}
        {approval && <section className="approval" aria-labelledby="approval-title">
          <div className="approval-content">
            <h3 id="approval-title">Cancellation approval required</h3>
            <p>{approval.message}</p>
            <p>Expires at {new Date(approval.expires_at * 1000).toLocaleTimeString()}. Approval access is required.</p>
            <div className="approval-buttons">
              <button className="approve" disabled={busy} onClick={() => decide(true)}>Approve cancellation</button>
              <button className="reject" disabled={busy} onClick={() => decide(false)}>Reject</button>
            </div>
          </div>
        </section>}
        <div ref={end} />
      </main>
      {token && <form className="input-area" onSubmit={send}>
        <div className="input-box">
          <textarea aria-label="Message to ShopAgent" maxLength={4000} rows={1} value={input}
            placeholder="Ask ShopAgent…" disabled={busy || !!approval}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) send(event);
            }} />
          <button disabled={!input.trim() || busy || !!approval}>Send</button>
        </div>
      </form>}
    </div>
  );
}

export default App;
