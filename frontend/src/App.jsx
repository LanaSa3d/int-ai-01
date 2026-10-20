import { useEffect, useMemo, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";
const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL ?? "http://127.0.0.1:54321";
const SUPABASE_KEY = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ?? "";

const SAMPLE_QUESTIONS = {
  imtithal: "How do I assign a control owner?",
  emdad: "How do I create a supplier?",
};

const PLATFORM_DETAILS = {
  imtithal: {
    name: "IMTITHAL",
    area: "Governance, Risk & Compliance",
    prompt: "Ask about controls, assessments, evidence, or compliance workflows.",
  },
  emdad: {
    name: "EMDAD",
    area: "Enterprise Resource Planning",
    prompt: "Ask about suppliers, procurement, inventory, or operational workflows.",
  },
};

function readableError(status, body) {
  if (status === 401) return "The email or password is incorrect.";
  if (status === 403) return "You do not have access to this workspace.";
  return body?.detail ?? body?.error_description ?? "Something went wrong. Please try again.";
}

function formatRole(role) {
  return role?.split("_").map((word) => word[0]?.toUpperCase() + word.slice(1)).join(" ") ?? "";
}

export default function App() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [memberships, setMemberships] = useState([]);
  const [membershipIndex, setMembershipIndex] = useState(0);
  const [language, setLanguage] = useState("en");
  const [question, setQuestion] = useState("");
  const [submittedQuestion, setSubmittedQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [demoAccounts, setDemoAccounts] = useState([]);
  const [selectedDemoPlatform, setSelectedDemoPlatform] = useState("imtithal");
  const [activeView, setActiveView] = useState("chat");
  const [documentTitle, setDocumentTitle] = useState("");
  const [documentVersion, setDocumentVersion] = useState("1.0");
  const [documentLanguage, setDocumentLanguage] = useState("en");
  const [documentModule, setDocumentModule] = useState("");
  const [documentAccess, setDocumentAccess] = useState("all_users");
  const [documentFile, setDocumentFile] = useState(null);
  const [uploadResult, setUploadResult] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [documentMessage, setDocumentMessage] = useState("");

  useEffect(() => {
    async function loadDemoAccounts() {
      try {
        const response = await fetch("/demo-accounts.json", { cache: "no-store" });
        if (!response.ok) return;
        const accounts = await response.json();
        setDemoAccounts(accounts);
        const firstAccount = accounts.find((account) => account.platform_id === "imtithal") ?? accounts[0];
        if (firstAccount) {
          setSelectedDemoPlatform(firstAccount.platform_id);
          setEmail(firstAccount.email);
          setPassword(firstAccount.password);
        }
      } catch {
        // Sign-in remains available when no prepared accounts are present.
      }
    }
    loadDemoAccounts();
  }, []);

  const membership = memberships[membershipIndex];
  const platform = PLATFORM_DETAILS[membership?.platform_id] ?? {
    name: membership?.platform_id?.toUpperCase() ?? "Workspace",
    area: "Enterprise Platform",
    prompt: "Ask a question about your available documentation.",
  };
  const direction = language === "ar" ? "rtl" : "ltr";
  const canSend = Boolean(token && membership && question.trim() && !busy);
  const isAdmin = membership?.role_id === "platform_admin";

  const membershipOptions = useMemo(
    () => memberships.map((item, index) => ({
      index,
      label: `${item.platform_id.toUpperCase()} · ${formatRole(item.role_id)}`,
    })),
    [memberships],
  );

  const documentStats = useMemo(() => ({
    total: documents.length,
    approved: documents.filter((item) => item.status === "approved").length,
    chunks: documents.reduce((sum, item) => sum + item.chunk_count, 0),
  }), [documents]);

  useEffect(() => {
    if (activeView === "admin" && token && membership && isAdmin) loadDocuments();
  }, [activeView, membershipIndex, token]);

  async function signIn(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setAnswer(null);
    try {
      if (!SUPABASE_KEY) throw new Error("The Supabase configuration is missing.");
      const loginResponse = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
        method: "POST",
        headers: { "Content-Type": "application/json", apikey: SUPABASE_KEY },
        body: JSON.stringify({ email, password }),
      });
      const loginBody = await loginResponse.json();
      if (!loginResponse.ok) throw new Error(readableError(loginResponse.status, loginBody));

      const contextResponse = await fetch(`${API_URL}/me/context`, {
        headers: { Authorization: `Bearer ${loginBody.access_token}` },
      });
      const contextBody = await contextResponse.json();
      if (!contextResponse.ok) throw new Error(readableError(contextResponse.status, contextBody));
      if (!contextBody.memberships.length) throw new Error("This account has no active workspace membership.");

      setToken(loginBody.access_token);
      setMemberships(contextBody.memberships);
      setMembershipIndex(0);
      setQuestion(SAMPLE_QUESTIONS[contextBody.memberships[0].platform_id] ?? "");
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
  }

  async function askQuestion(event) {
    event.preventDefault();
    if (!canSend) return;
    const currentQuestion = question.trim();
    setBusy(true);
    setError("");
    setAnswer(null);
    setSubmittedQuestion(currentQuestion);
    try {
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/chat/query`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ question: currentQuestion, language, tenant_id: membership.tenant_id }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setAnswer(body);
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
  }

  async function uploadDocument(event) {
    event.preventDefault();
    if (!documentFile || !membership || !isAdmin) return;
    const formElement = event.currentTarget;
    setBusy(true);
    setError("");
    setUploadResult(null);
    setDocumentMessage("");
    try {
      const form = new FormData();
      form.append("tenant_id", membership.tenant_id);
      form.append("title", documentTitle.trim());
      form.append("version", documentVersion.trim());
      form.append("language", documentLanguage);
      form.append("module", documentModule.trim());
      form.append("access_level", documentAccess);
      form.append("file", documentFile);
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/documents`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: form,
      });
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setUploadResult(body);
      setDocumentMessage("Document uploaded and indexed successfully.");
      setDocumentTitle("");
      setDocumentModule("");
      setDocumentFile(null);
      formElement.reset();
      await loadDocuments();
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
  }

  async function loadDocuments() {
    if (!membership || !token || !isAdmin) return;
    setError("");
    try {
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/documents?tenant_id=${membership.tenant_id}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setDocuments(body);
    } catch (caughtError) {
      setError(caughtError.message);
    }
  }

  async function runDocumentAction(action, item) {
    if (action === "retire" && !window.confirm(`Retire ${item.title}?`)) return;
    setBusy(true);
    setError("");
    setDocumentMessage("");
    try {
      const path = action === "retire" ? `documents/${item.document_id}/retire` : `document-versions/${item.version_id}/reindex`;
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/${path}?tenant_id=${membership.tenant_id}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setDocumentMessage(body.message);
      await loadDocuments();
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
  }

  function selectMembership(index) {
    const nextMembership = memberships[index];
    setMembershipIndex(index);
    setQuestion(SAMPLE_QUESTIONS[nextMembership.platform_id] ?? "");
    setSubmittedQuestion("");
    setAnswer(null);
    setError("");
    setActiveView("chat");
    setUploadResult(null);
    setDocuments([]);
    setDocumentMessage("");
  }

  function signOut() {
    setToken("");
    setMemberships([]);
    const selectedAccount = demoAccounts.find((account) => account.platform_id === selectedDemoPlatform);
    setEmail(selectedAccount?.email ?? "");
    setPassword(selectedAccount?.password ?? "");
    setQuestion("");
    setSubmittedQuestion("");
    setAnswer(null);
    setError("");
    setActiveView("chat");
    setUploadResult(null);
  }

  function selectDemoAccount(platformId) {
    const account = demoAccounts.find((item) => item.platform_id === platformId);
    if (!account) return;
    setSelectedDemoPlatform(platformId);
    setEmail(account.email);
    setPassword(account.password);
    setError("");
  }

  if (!token) {
    return (
      <main className="auth-page">
        <section className="auth-brand-panel">
          <div className="brand-lockup"><div className="brand-symbol" aria-hidden="true"><span>A</span></div><span>APTWATCH</span></div>
          <div className="auth-brand-content">
            <span className="product-code">INT-AI-01</span>
            <h1>Answers grounded in the right platform knowledge.</h1>
            <p>One secure assistant for enterprise teams, with access-aware search and clear source citations.</p>
            <div className="feature-list"><span>Authorized retrieval</span><span>Arabic & English</span><span>Source citations</span></div>
          </div>
          <p className="auth-footer">Platform-Aware RAG Assistant</p>
        </section>
        <section className="auth-form-panel">
          <form className="auth-card" onSubmit={signIn}>
            <div className="auth-heading"><span className="mobile-brand">APTWATCH</span><h2>Welcome back</h2><p>Sign in to continue to your workspace.</p></div>
            {demoAccounts.length > 0 && (
              <div className="platform-picker" aria-label="Select platform account">
                {demoAccounts.map((account) => (
                  <button className={selectedDemoPlatform === account.platform_id ? "platform-choice active" : "platform-choice"} key={account.platform_id} type="button" onClick={() => selectDemoAccount(account.platform_id)}>
                    <strong>{account.platform_id.toUpperCase()}</strong><span>{PLATFORM_DETAILS[account.platform_id]?.area}</span>
                  </button>
                ))}
              </div>
            )}
            <label className="field"><span>Email address</span><input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="username" required /></label>
            <label className="field"><span>Password</span><input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required /></label>
            {error && <div className="alert error" role="alert">{error}</div>}
            <button className="primary-button auth-submit" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          </form>
        </section>
      </main>
    );
  }

  return (
    <main className="product-shell">
      <aside className="sidebar">
        <div className="brand-lockup sidebar-brand"><div className="brand-symbol small" aria-hidden="true"><span>A</span></div><span>APTWATCH</span></div>
        <div className="workspace-identity"><span className="workspace-label">Current workspace</span><strong>{platform.name}</strong><span>{platform.area}</span></div>
        <nav className="main-nav" aria-label="Workspace navigation">
          <button className={activeView === "chat" ? "nav-item active" : "nav-item"} type="button" onClick={() => { setActiveView("chat"); setError(""); }}><span className="nav-icon">◈</span>Assistant</button>
          {isAdmin && <button className={activeView === "admin" ? "nav-item active" : "nav-item"} type="button" onClick={() => { setActiveView("admin"); setError(""); }}><span className="nav-icon">▤</span>Knowledge base</button>}
        </nav>
        <div className="sidebar-account"><div className="avatar">LS</div><div><strong>Lana Saad</strong><span>{formatRole(membership.role_id)}</span></div><button className="signout-button" type="button" onClick={signOut} aria-label="Sign out">↗</button></div>
      </aside>

      <section className="main-workspace">
        <header className="workspace-header">
          <div><span className="header-kicker">{platform.name}</span><h1>{activeView === "chat" ? "AI Assistant" : "Knowledge Base"}</h1></div>
          <div className="header-controls">
            {memberships.length > 1 && <select className="workspace-select" value={membershipIndex} onChange={(event) => selectMembership(Number(event.target.value))} aria-label="Platform membership">{membershipOptions.map((option) => <option value={option.index} key={option.index}>{option.label}</option>)}</select>}
            <span className="status-indicator"><i /> Connected</span>
          </div>
        </header>

        {activeView === "chat" ? (
          <section className="chat-workspace">
            <div className="chat-toolbar">
              <div><h2>Ask {platform.name}</h2><p>{platform.prompt}</p></div>
              <label className="language-select"><span>Language</span><select value={language} onChange={(event) => setLanguage(event.target.value)}><option value="en">English</option><option value="ar">العربية</option></select></label>
            </div>
            <div className="conversation" aria-live="polite">
              {!submittedQuestion && !busy && !answer && (
                <div className="empty-state">
                  <div className="assistant-orb">A</div><h3>How can I help?</h3><p>I’ll answer using the documents available in this workspace.</p>
                  <button type="button" className="suggestion-card" onClick={() => setQuestion(SAMPLE_QUESTIONS[membership.platform_id] ?? "")}><span>Suggested question</span><strong>{SAMPLE_QUESTIONS[membership.platform_id]}</strong></button>
                </div>
              )}
              {submittedQuestion && <div className="message-row user-message"><div className="message-bubble" dir={direction}>{submittedQuestion}</div><div className="message-avatar user">LS</div></div>}
              {busy && submittedQuestion && <div className="message-row assistant-message"><div className="message-avatar assistant">A</div><div className="thinking-bubble"><span /><span /><span /></div></div>}
              {answer && (
                <div className="message-row assistant-message">
                  <div className="message-avatar assistant">A</div>
                  <div className={`assistant-response ${answer.fallback ? "fallback" : ""}`} dir={direction}>
                    <div className="response-label">{answer.fallback ? "No matching evidence" : "Answer"}</div>
                    <p>{answer.answer}</p>
                    {answer.citations.length > 0 && <div className="source-section"><span className="source-heading">Sources</span>{answer.citations.map((citation, index) => <div className="source-item" key={`${citation.document_name}-${citation.page}-${citation.section}`}><span className="source-number">{index + 1}</span><div><strong>{citation.document_name}</strong><span>Version {citation.version} · Page {citation.page} · {citation.section}</span></div></div>)}</div>}
                  </div>
                </div>
              )}
              {error && <div className="alert error conversation-alert" role="alert">{error}</div>}
            </div>
            <form className="composer" onSubmit={askQuestion}>
              <textarea dir={direction} value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); if (canSend) event.currentTarget.form.requestSubmit(); } }} placeholder={`Ask ${platform.name} a question…`} rows="2" />
              <button className="send-button" type="submit" disabled={!canSend} aria-label="Send question">↑</button>
              <span className="composer-hint">Enter to send · Shift + Enter for a new line</span>
            </form>
          </section>
        ) : (
          <section className="admin-workspace">
            <div className="admin-intro"><div><h2>Manage documents</h2><p>Upload and maintain the knowledge available to {platform.name}.</p></div><button className="secondary-action" type="button" onClick={loadDocuments}>Refresh</button></div>
            <div className="stats-grid"><div className="stat-card"><span>Total versions</span><strong>{documentStats.total}</strong></div><div className="stat-card"><span>Approved</span><strong>{documentStats.approved}</strong></div><div className="stat-card"><span>Searchable chunks</span><strong>{documentStats.chunks}</strong></div></div>
            {error && <div className="alert error" role="alert">{error}</div>}
            {documentMessage && <div className="alert success">{documentMessage}</div>}
            <div className="admin-grid">
              <section className="panel upload-panel">
                <div className="panel-heading"><span className="panel-icon">＋</span><div><h3>Add document</h3><p>Upload a PDF, DOCX, TXT, or Markdown file.</p></div></div>
                <form className="document-form" onSubmit={uploadDocument}>
                  <label className="field full-field"><span>Document title</span><input value={documentTitle} onChange={(event) => setDocumentTitle(event.target.value)} placeholder="Enter a clear document title" required /></label>
                  <div className="compact-fields"><label className="field"><span>Version</span><input value={documentVersion} onChange={(event) => setDocumentVersion(event.target.value)} required /></label><label className="field"><span>Language</span><select value={documentLanguage} onChange={(event) => setDocumentLanguage(event.target.value)}><option value="en">English</option><option value="ar">Arabic</option></select></label></div>
                  <label className="field"><span>Module</span><input value={documentModule} onChange={(event) => setDocumentModule(event.target.value)} placeholder="Optional" /></label>
                  <label className="field"><span>Access</span><select value={documentAccess} onChange={(event) => setDocumentAccess(event.target.value)}><option value="all_users">All platform users</option><option value="admins_only">Administrators only</option></select></label>
                  <label className="file-drop"><input type="file" accept=".pdf,.docx,.txt,.md,.markdown" onChange={(event) => setDocumentFile(event.target.files?.[0] ?? null)} required /><span className="file-icon">FILE</span><strong>{documentFile?.name ?? "Choose a document"}</strong><span>{documentFile ? "Ready to upload" : "Maximum file size: 10 MB"}</span></label>
                  <button className="primary-button upload-button" type="submit" disabled={busy || !documentFile || !documentTitle.trim()}>{busy ? "Processing…" : "Upload document"}</button>
                </form>
              </section>
              <section className="panel library-panel">
                <div className="panel-heading library-heading"><div><h3>Document library</h3><p>{documents.length} version{documents.length === 1 ? "" : "s"} in this workspace</p></div></div>
                {documents.length === 0 ? <div className="library-empty"><span>▤</span><strong>No documents yet</strong><p>Upload the first document to build this knowledge base.</p></div> : (
                  <div className="document-table"><div className="table-header"><span>Document</span><span>Status</span><span>Actions</span></div>{documents.map((item) => <article className="document-entry" key={item.version_id}><div className="document-main"><span className="pdf-icon">{item.file_type.toUpperCase()}</span><div><strong>{item.title}</strong><span>v{item.version} · {item.language.toUpperCase()} · {item.chunk_count} chunks{item.module ? ` · ${item.module}` : ""}</span></div></div><span className={`status-pill ${item.status}`}>{item.status}</span><div className="row-actions"><button type="button" disabled={busy} onClick={() => runDocumentAction("reindex", item)}>Re-index</button><button className="danger-action" type="button" disabled={busy || item.status === "retired"} onClick={() => runDocumentAction("retire", item)}>Retire</button></div></article>)}</div>
                )}
              </section>
            </div>
            {uploadResult && <section className="index-summary"><div><span>Indexed document</span><strong>{uploadResult.title}</strong></div><div><strong>{uploadResult.page_count}</strong><span>Pages</span></div><div><strong>{uploadResult.chunk_count}</strong><span>Chunks</span></div><div><strong>{uploadResult.embedded_chunk_count}</strong><span>Embeddings</span></div></section>}
          </section>
        )}
      </section>
    </main>
  );
}
