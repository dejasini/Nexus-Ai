import { useEffect, useRef, useState } from "react";
import "./App.css";

const API_BASE = "http://localhost:8000";

const STARTER_PROMPTS = [
  "How does a Preliminary Design Review (PDR) differ from a Critical Design Review (CDR)?",
  "What are the key competencies for systems engineers according to NASA?",
  "What is the difference between verification and validation?",
];

function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

/* ---------- Minimal Inline Icons (zero extra dependencies) ---------- */

function SparkIcon({ size = 24 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 2.5C12.3 7.6 16.4 11.7 21.5 12C16.4 12.3 12.3 16.4 12 21.5C11.7 16.4 7.6 12.3 2.5 12C7.6 11.7 11.7 7.6 12 2.5Z"
        fill="currentColor"
      />
      <circle cx="12" cy="12" r="2.2" fill="currentColor" opacity="0.35" />
    </svg>
  );
}

function SidebarIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <line x1="9" y1="4" x2="9" y2="20" />
    </svg>
  );
}

function PlusIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <line x1="12" y1="5" x2="12" y2="19" />
      <line x1="5" y1="12" x2="19" y2="12" />
    </svg>
  );
}

function PaperclipIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48" />
    </svg>
  );
}

function ArrowUpIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="12" y1="19" x2="12" y2="5" />
      <polyline points="5 12 12 5 19 12" />
    </svg>
  );
}

function DocIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  );
}

function ChevronIcon({ open }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      style={{
        transform: open ? "rotate(180deg)" : "rotate(0deg)",
        transition: "transform 0.18s ease",
      }}
    >
      <polyline points="6 9 12 15 18 9" />
    </svg>
  );
}

/* ---------- Safe Pure-JSX Markdown Renderer ---------- */

function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*\n]+\*|`[^`]+`|\[\d+\])/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx}>{part.slice(1, -1)}</em>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code key={idx} className="inline-code">
          {part.slice(1, -1)}
        </code>
      );
    }
    if (/^\[\d+\]$/.test(part)) {
      return (
        <span key={idx} className="cite-badge">
          {part}
        </span>
      );
    }
    return part;
  });
}

function isTableSeparator(line) {
  return /^\|?[\s:-]+(\|[\s:-]+)+\|?$/.test(line.trim()) && line.includes("-");
}

function splitTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isBlockStart(line) {
  const t = line.trim();
  return (
    t.startsWith("#") ||
    /^[-*]\s+/.test(t) ||
    /^\d+\.\s+/.test(t) ||
    t.startsWith("|")
  );
}

function FormattedText({ content }) {
  const lines = content.split("\n");
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Markdown table
    if (trimmed.startsWith("|")) {
      let j = i;
      const tableLines = [];
      while (j < lines.length && lines[j].trim().startsWith("|")) {
        tableLines.push(lines[j]);
        j += 1;
      }
      if (tableLines.length >= 2 && isTableSeparator(tableLines[1])) {
        const headers = splitTableRow(tableLines[0]);
        const rows = tableLines.slice(2).map(splitTableRow);
        blocks.push(
          <div key={i} className="table-wrap">
            <table>
              <thead>
                <tr>
                  {headers.map((h, hIdx) => (
                    <th key={hIdx}>{renderInline(h)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, rIdx) => (
                  <tr key={rIdx}>
                    {row.map((cell, cIdx) => (
                      <td key={cIdx}>{renderInline(cell)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
        i = j;
        continue;
      }
    }

    // Heading
    const headingMatch = trimmed.match(/^#{1,3}\s+(.*)$/);
    if (headingMatch) {
      blocks.push(<h3 key={i}>{renderInline(headingMatch[1])}</h3>);
      i += 1;
      continue;
    }

    // Unordered list
    if (/^[-*]\s+/.test(trimmed)) {
      const items = [];
      let j = i;
      while (j < lines.length && /^[-*]\s+/.test(lines[j].trim())) {
        items.push(lines[j].trim().replace(/^[-*]\s+/, ""));
        j += 1;
      }
      blocks.push(
        <ul key={i}>
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ul>
      );
      i = j;
      continue;
    }

    // Ordered list
    if (/^\d+\.\s+/.test(trimmed)) {
      const items = [];
      let j = i;
      while (j < lines.length && /^\d+\.\s+/.test(lines[j].trim())) {
        items.push(lines[j].trim().replace(/^\d+\.\s+/, ""));
        j += 1;
      }
      blocks.push(
        <ol key={i}>
          {items.map((item, idx) => (
            <li key={idx}>{renderInline(item)}</li>
          ))}
        </ol>
      );
      i = j;
      continue;
    }

    // Paragraph (do...while guarantees forward progress)
    const para = [];
    do {
      para.push(lines[i].trim());
      i += 1;
    } while (i < lines.length && lines[i].trim() !== "" && !isBlockStart(lines[i]));

    blocks.push(<p key={i}>{renderInline(para.join(" "))}</p>);
  }

  return <div className="assistant-body">{blocks}</div>;
}

/* ---------- Collapsible Citation Sources ---------- */

function CitationSources({ sources }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="sources-block">
      <button
        type="button"
        className="sources-toggle"
        onClick={() => setOpen((prev) => !prev)}
      >
        <DocIcon />
        <span>
          {sources.length} {sources.length === 1 ? "source" : "sources"} retrieved
        </span>
        <ChevronIcon open={open} />
      </button>

      {open && (
        <div className="sources-list">
          {sources.map((src, i) => (
            <div key={i} className="source-card">
              <div className="source-header">
                <span className="cite-badge">[{i + 1}]</span>
                <span className="source-file">{src.file}</span>
                <span className="source-meta">
                  Chunk {src.chunk} · Score {src.score}
                </span>
              </div>
              <div className="source-section">{src.section}</div>
              <p className="source-preview">{src.preview}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/* ---------- Main Application ---------- */

export default function App() {
  const [messages, setMessages] = useState([]);
  const [threadId, setThreadId] = useState(() => crypto.randomUUID());
  const [question, setQuestion] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [selectedFile, setSelectedFile] = useState(null);
  const [indexedFiles, setIndexedFiles] = useState([]);
  const [uploadStatus, setUploadStatus] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [error, setError] = useState("");

  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const bottomRef = useRef(null);

  const isEmpty = messages.length === 0;

  // Auto-resize composer textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [question, isEmpty]);

  // Smooth scroll to latest turn
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isAsking]);

  function handleFileChange(event) {
    const file = event.target.files?.[0] || null;
    if (file) {
      setSelectedFile(file);
      setUploadStatus("");
      setError("");
    }
    event.target.value = "";
  }

  async function handleUpload() {
    if (!selectedFile || isUploading) return;

    setIsUploading(true);
    setUploadStatus("");
    setError("");

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const response = await fetch(`${API_BASE}/upload`, {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed.");
      }

      setIndexedFiles((prev) => {
        const filtered = prev.filter((item) => item.name !== data.filename);
        return [{ name: data.filename, chunks: data.chunks_indexed }, ...filtered];
      });
      setUploadStatus(`Indexed ${data.chunks_indexed} chunks from ${data.filename}`);
      setSelectedFile(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsUploading(false);
    }
  }

  async function sendQuestion(rawText) {
    const trimmed = rawText.trim();
    if (!trimmed || isAsking) return;

    setError("");
    setQuestion("");
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: "user", content: trimmed },
    ]);
    setIsAsking(true);

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: trimmed, thread_id: threadId }),
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to get answer.");
      }

      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: data.answer,
          sources: data.sources || [],
        },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsAsking(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    sendQuestion(question);
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendQuestion(question);
    }
  }

  function handleNewChat() {
    setMessages([]);
    setError("");
    setQuestion("");
    setThreadId(crypto.randomUUID());
    textareaRef.current?.focus();
  }

  function renderComposer() {
    return (
      <form className="composer" onSubmit={handleSubmit}>
        {selectedFile && (
          <div className="attached-bar">
            <div className="attached-chip">
              <DocIcon />
              <span className="attached-name">{selectedFile.name}</span>
              <button
                type="button"
                className="chip-index-btn"
                onClick={handleUpload}
                disabled={isUploading}
              >
                {isUploading ? "Indexing..." : "Index PDF"}
              </button>
              {!isUploading && (
                <button
                  type="button"
                  className="chip-remove-btn"
                  onClick={() => setSelectedFile(null)}
                  aria-label="Remove file"
                >
                  ×
                </button>
              )}
            </div>
          </div>
        )}

        <textarea
          ref={textareaRef}
          rows={1}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about your document..."
          disabled={isAsking}
        />

        <div className="composer-toolbar">
          <div className="toolbar-left">
            <button
              type="button"
              className="icon-btn"
              onClick={() => fileInputRef.current?.click()}
              title="Attach PDF to index"
              aria-label="Attach PDF"
            >
              <PaperclipIcon />
            </button>
            <span className="composer-hint">Hybrid RAG · Session Memory</span>
          </div>

          <button
            type="submit"
            className="send-btn"
            disabled={isAsking || !question.trim()}
            aria-label="Send message"
          >
            <ArrowUpIcon />
          </button>
        </div>
      </form>
    );
  }

  return (
    <div className="app-shell">
      {/* Hidden shared file input */}
      <input
        ref={fileInputRef}
        type="file"
        accept="application/pdf"
        onChange={handleFileChange}
        style={{ display: "none" }}
      />

      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? "" : "closed"}`}>
        <div className="sidebar-top">
          <div className="brand">
            <span className="brand-spark">
              <SparkIcon size={20} />
            </span>
            <span className="brand-name">Nexus AI</span>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={() => setSidebarOpen(false)}
            title="Collapse sidebar"
            aria-label="Collapse sidebar"
          >
            <SidebarIcon />
          </button>
        </div>

        <button type="button" className="new-chat-btn" onClick={handleNewChat}>
          <PlusIcon size={15} />
          <span>New chat</span>
        </button>

        <div className="sidebar-section">
          <div className="section-label">Documents</div>
          <button
            type="button"
            className="sidebar-upload-btn"
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
          >
            <PaperclipIcon />
            <span>{isUploading ? "Indexing PDF..." : "Upload PDF"}</span>
          </button>

          {uploadStatus && <p className="sidebar-status ok">{uploadStatus}</p>}

          {indexedFiles.length > 0 ? (
            <ul className="doc-list">
              {indexedFiles.map((file) => (
                <li key={file.name} className="doc-item">
                  <DocIcon />
                  <div className="doc-info">
                    <span className="doc-name" title={file.name}>
                      {file.name}
                    </span>
                    <span className="doc-meta">{file.chunks} chunks</span>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="sidebar-note">
              Using your existing ChromaDB index. Upload a PDF above to add more.
            </p>
          )}
        </div>

        <div className="sidebar-footer">
          <div className="avatar">N</div>
          <div className="footer-meta">
            <span className="footer-title">Local Workspace</span>
            <span className="footer-sub">FastAPI · LangGraph</span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-panel">
        <header className="top-bar">
          {!sidebarOpen && (
            <div className="top-bar-left">
              <button
                type="button"
                className="icon-btn"
                onClick={() => setSidebarOpen(true)}
                title="Open sidebar"
                aria-label="Open sidebar"
              >
                <SidebarIcon />
              </button>
              <span className="top-bar-title">Nexus AI</span>
            </div>
          )}
        </header>

        {isEmpty ? (
          <div className="empty-state">
            <div className="empty-inner">
              <div className="hero-heading">
                <span className="hero-spark">
                  <SparkIcon size={32} />
                </span>
                <h1>{getGreeting()}</h1>
              </div>

              {renderComposer()}

              {error && <p className="error-banner">{error}</p>}

              <div className="starter-row">
                {STARTER_PROMPTS.map((text) => (
                  <button
                    key={text}
                    type="button"
                    className="starter-chip"
                    onClick={() => sendQuestion(text)}
                  >
                    {text}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <>
            <div className="chat-scroll">
              <div className="chat-column">
                {messages.map((msg) => (
                  <div key={msg.id} className={`msg-row ${msg.role}`}>
                    {msg.role === "user" ? (
                      <div className="user-bubble">{msg.content}</div>
                    ) : (
                      <div className="assistant-turn">
                        <div className="assistant-mark">
                          <SparkIcon size={18} />
                        </div>
                        <div className="assistant-content">
                          <FormattedText content={msg.content} />
                          {msg.sources && msg.sources.length > 0 && (
                            <CitationSources sources={msg.sources} />
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                ))}

                {isAsking && (
                  <div className="msg-row assistant">
                    <div className="assistant-turn">
                      <div className="assistant-mark pulse">
                        <SparkIcon size={18} />
                      </div>
                      <div className="thinking-text">
                        Searching document and verifying relevance…
                      </div>
                    </div>
                  </div>
                )}

                <div ref={bottomRef} />
              </div>
            </div>

            <div className="composer-dock">
              <div className="composer-dock-inner">
                {error && <p className="error-banner">{error}</p>}
                {renderComposer()}
                <p className="disclaimer">
                  Answers are grounded in your indexed document. Verify critical figures against the retrieved sources.
                </p>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
}