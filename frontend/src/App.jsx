import { useEffect, useRef, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [threadId] = useState("customer_001");
  const [loading, setLoading] = useState(false);
  const [approval, setApproval] = useState(null);

  const messagesEndRef = useRef(null);

  // --------------------------------------------------
  // Auto scroll
  // --------------------------------------------------

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading, approval]);

  // --------------------------------------------------
  // Extract text from API response
  // --------------------------------------------------

  function getResponseText(data) {
    if (!data) {
      return "No response received from the server.";
    }

    if (typeof data.response === "string") {
      return data.response;
    }

    if (typeof data.message === "string") {
      return data.message;
    }

    if (typeof data.answer === "string") {
      return data.answer;
    }

    if (typeof data.content === "string") {
      return data.content;
    }

    if (
      data.response &&
      typeof data.response === "object"
    ) {
      if (typeof data.response.content === "string") {
        return data.response.content;
      }

      if (typeof data.response.message === "string") {
        return data.response.message;
      }
    }

    if (typeof data.detail === "string") {
      return data.detail;
    }

    console.warn("Unexpected API response:", data);

    return "ShopAgent received an unexpected response from the server.";
  }

  // --------------------------------------------------
  // Extract HITL approval
  // --------------------------------------------------

  function getApprovalData(data) {
    if (!data) {
      return null;
    }

    // Actual backend format
    if (
      data.approval_required === true &&
      data.approval
    ) {
      if (typeof data.approval === "string") {
        return {
          message: data.approval,
        };
      }

      return {
        ...data.approval,
        message:
          data.approval.message ||
          "This action requires human approval.",
      };
    }

    // Backward compatibility
    if (
      data.status === "approval_required" &&
      data.approval
    ) {
      if (typeof data.approval === "string") {
        return {
          message: data.approval,
        };
      }

      return {
        ...data.approval,
        message:
          data.approval.message ||
          "This action requires human approval.",
      };
    }

    // Alternative backend format
    if (
      data.status === "approval_required"
    ) {
      return {
        message:
          data.message ||
          "This action requires human approval.",
      };
    }

    // Interrupt format
    if (data.interrupt) {
      if (typeof data.interrupt === "string") {
        return {
          message: data.interrupt,
        };
      }

      return {
        ...data.interrupt,
        message:
          data.interrupt.message ||
          "This action requires human approval.",
      };
    }

    return null;
  }

  // --------------------------------------------------
  // Typewriter effect
  // --------------------------------------------------

  function typeAssistantMessage(text) {
    const messageId =
      Date.now() + Math.random();

    const safeText =
      typeof text === "string"
        ? text
        : String(text);

    setMessages((prev) => [
      ...prev,
      {
        id: messageId,
        role: "assistant",
        content: "",
      },
    ]);

    let index = 0;

    const interval = setInterval(() => {
      index += 1;

      setMessages((prev) =>
        prev.map((message) =>
          message.id === messageId
            ? {
                ...message,
                content: safeText.slice(
                  0,
                  index
                ),
              }
            : message
        )
      );

      if (index >= safeText.length) {
        clearInterval(interval);
      }
    }, 18);
  }

  // --------------------------------------------------
  // Send message
  // --------------------------------------------------

  async function sendMessage() {
    if (!input.trim() || loading || approval) {
      return;
    }

    const message = input.trim();

    setMessages((prev) => [
      ...prev,
      {
        id: Date.now(),
        role: "user",
        content: message,
      },
    ]);

    setInput("");
    setLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/api/chat`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            message,
            thread_id: threadId,
          }),
        }
      );

      const data = await response.json();

      console.log(
        "Chat API response:",
        data
      );

      if (!response.ok) {
        throw new Error(
          data.detail ||
          `API request failed: ${response.status}`
        );
      }

      // ------------------------------------------------
      // HITL
      // ------------------------------------------------

      const approvalData =
        getApprovalData(data);

      if (approvalData) {
        setApproval(approvalData);
        return;
      }

      // ------------------------------------------------
      // Normal response
      // ------------------------------------------------

      const text =
        getResponseText(data);

      typeAssistantMessage(text);

    } catch (error) {
      console.error(
        "Chat error:",
        error
      );

      typeAssistantMessage(
        error.message ||
        "Unable to connect to ShopAgent."
      );
    } finally {
      setLoading(false);
    }
  }

  // --------------------------------------------------
  // HITL approval
  // --------------------------------------------------

  async function handleApproval(approved) {
    setApproval(null);
    setLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/api/chat/approve`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            thread_id: threadId,
            approved,
          }),
        }
      );

      const data = await response.json();

      console.log(
        "Approval API response:",
        data
      );

      if (!response.ok) {
        throw new Error(
          data.detail ||
          `Approval request failed: ${response.status}`
        );
      }

      // Another approval may be required
      const approvalData =
        getApprovalData(data);

      if (approvalData) {
        setApproval(approvalData);
        return;
      }

      // Final response
      const text =
        getResponseText(data);

      typeAssistantMessage(text);

    } catch (error) {
      console.error(
        "Approval error:",
        error
      );

      typeAssistantMessage(
        error.message ||
        "Unable to process the approval request."
      );
    } finally {
      setLoading(false);
    }
  }

  // --------------------------------------------------
  // Enter key
  // --------------------------------------------------

  function handleKeyDown(event) {
    if (
      event.key === "Enter" &&
      !event.shiftKey
    ) {
      event.preventDefault();
      sendMessage();
    }
  }

  // --------------------------------------------------
  // UI
  // --------------------------------------------------

  return (
    <div className="app">

      {/* Header */}

      <header className="header">

        <div>
          <h1>
            🛍 ShopAgent
          </h1>

          <p>
            AI Customer Support Assistant
          </p>
        </div>

        <div className="status">
          <span></span>
          Online
        </div>

      </header>

      {/* Chat */}

      <main className="chat-container">

        {messages.length === 0 && (
          <div className="welcome">

            <h2>
              How can I help you?
            </h2>

            <p>
              Ask about orders, refunds,
              returns, shipping, or
              ShopAgent policies.
            </p>

          </div>
        )}

        <div className="messages">

          {messages.map((message) => (
            <div
              key={message.id}
              className={`message ${message.role}`}
            >
              <div className="bubble">
                {message.content}
              </div>
            </div>
          ))}

          {/* Loading */}

          {loading && !approval && (
            <div className="message assistant">

              <div className="bubble typing">
                <span></span>
                <span></span>
                <span></span>
              </div>

            </div>
          )}

        </div>

        {/* ==========================================
            HUMAN APPROVAL
        ========================================== */}

        {approval && (
          <div className="approval">

            <div className="approval-icon">
              ⚠️
            </div>

            <div className="approval-content">

              <h3>
                Human Approval Required
              </h3>

              <p>
                {approval.message}
              </p>

              <p className="approval-question">
                Do you want to continue?
              </p>

              <div className="approval-buttons">

                <button
                  className="approve"
                  onClick={() =>
                    handleApproval(true)
                  }
                  disabled={loading}
                >
                  ✓ Yes, Approve
                </button>

                <button
                  className="reject"
                  onClick={() =>
                    handleApproval(false)
                  }
                  disabled={loading}
                >
                  ✕ No, Reject
                </button>

              </div>

            </div>

          </div>
        )}

        <div ref={messagesEndRef} />

      </main>

      {/* Input */}

      <footer className="input-area">

        <div className="input-box">

          <textarea
            value={input}
            onChange={(event) =>
              setInput(event.target.value)
            }
            onKeyDown={handleKeyDown}
            placeholder="Ask ShopAgent..."
            rows="1"
            disabled={
              loading || !!approval
            }
          />

          <button
            onClick={sendMessage}
            disabled={
              !input.trim() ||
              loading ||
              !!approval
            }
          >
            ➤
          </button>

        </div>

        <p>
          ShopAgent AI Assistant
        </p>

      </footer>

    </div>
  );
}

export default App;