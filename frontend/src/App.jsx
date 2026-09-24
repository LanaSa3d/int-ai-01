import { useEffect, useMemo, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";
const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL ?? "http://127.0.0.1:54321";
const SUPABASE_KEY = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ?? "";

const SAMPLE_QUESTIONS = {
  imtithal: "How do I assign a control owner?",
  emdad: "How do I create a supplier?",
};

function readableError(status, body) {
  if (status === 401) return "The email, password, or access token is not valid.";
  if (status === 403) return "This user does not have access to the selected platform and tenant.";
  return body?.detail ?? body?.error_description ?? "The service could not complete the request.";
}

export default function App() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [memberships, setMemberships] = useState([]);
  const [membershipIndex, setMembershipIndex] = useState(0);
  const [language, setLanguage] = useState("en");
  const [question, setQuestion] = useState("");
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
        // The form remains usable if the temporary account file has not been generated yet.
      }
    }
    loadDemoAccounts();
  }, []);

  const membership = memberships[membershipIndex];
  const platformName = membership?.platform_id?.toUpperCase() ?? "";
  const direction = language === "ar" ? "rtl" : "ltr";
  const canSend = Boolean(token && membership && question.trim() && !busy);
  const isAdmin = membership?.role_id === "platform_admin";

  const membershipOptions = useMemo(
    () => memberships.map((item, index) => ({
      index,
      label: `${item.platform_id.toUpperCase()} · ${item.role_id}`,
    })),
    [memberships],
  );

  useEffect(() => {
    if (activeView === "admin" && token && membership && isAdmin) {
      loadDocuments();
    }
  }, [activeView, membershipIndex, token]);

  async function signIn(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setAnswer(null);
    try {
      if (!SUPABASE_KEY) throw new Error("The local Supabase publishable key is missing.");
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
      if (!contextBody.memberships.length) throw new Error("This user has no active platform membership.");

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
    setBusy(true);
    setError("");
    setAnswer(null);
    try {
      const response = await fetch(
        `${API_URL}/platforms/${membership.platform_id}/chat/query`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: question.trim(),
            language,
            tenant_id: membership.tenant_id,
          }),
        },
      );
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
    setBusy(true);
    setError("");
    setUploadResult(null);
    try {
      const form = new FormData();
      form.append("tenant_id", membership.tenant_id);
      form.append("title", documentTitle.trim());
      form.append("version", documentVersion.trim());
      form.append("language", documentLanguage);
      form.append("module", documentModule.trim());
      form.append("access_level", documentAccess);
      form.append("file", documentFile);

      const response = await fetch(
        `${API_URL}/platforms/${membership.platform_id}/documents`,
        {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
          body: form,
        },
      );
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setUploadResult(body);
      setDocumentMessage("Document uploaded and indexed successfully.");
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
      const response = await fetch(
        `${API_URL}/platforms/${membership.platform_id}/documents?tenant_id=${membership.tenant_id}`,
        { headers: { Authorization: `Bearer ${token}` } },
      );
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
      const path = action === "retire"
        ? `documents/${item.document_id}/retire`
        : `document-versions/${item.version_id}/reindex`;
      const response = await fetch(
        `${API_URL}/platforms/${membership.platform_id}/${path}?tenant_id=${membership.tenant_id}`,
        {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
        },
      );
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

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand-mark">APTWATCH</div>
        <div>
          <p className="eyebrow">INT-AI-01</p>
          <h1>Platform-Aware RAG Assistant</h1>
        </div>
        <span className="demo-badge">Synthetic demo</span>
      </header>

      {!token ? (
        <section className="login-layout">
          <div className="intro">
            <p className="eyebrow">Temporary demonstration access</p>
            <h2>RAG APT-WATCH Chatbot</h2>
            <p>
              Supabase verifies the user first. FastAPI then checks the platform,
              tenant, and role before searching any evidence.
            </p>
          </div>
          <form className="login-card" onSubmit={signIn}>
            <p className="eyebrow">Choose a platform</p>
            <h2>Temporary demo account</h2>
            {demoAccounts.length > 0 && (
              <div className="account-switcher" aria-label="Temporary demonstration account">
                {demoAccounts.map((account) => (
                  <button
                    className={selectedDemoPlatform === account.platform_id ? "account-option active" : "account-option"}
                    key={account.platform_id}
                    type="button"
                    onClick={() => selectDemoAccount(account.platform_id)}
                  >
                    {account.platform_id.toUpperCase()}
                  </button>
                ))}
              </div>
            )}
            <label>
              Email
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
            </label>
            <label>
              Password
              <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required />
            </label>
            {error && <p className="error-message" role="alert">{error}</p>}
            <button type="submit" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</button>
            <small>The account is temporary and uses synthetic demonstration data only.</small>
          </form>
        </section>
      ) : (
        <section className="workspace">
          <aside className="context-panel">
            <div>
              <p className="eyebrow">Verified access</p>
              <h2>{platformName} Assistant</h2>
            </div>
            <label>
              Platform membership
              <select value={membershipIndex} onChange={(event) => selectMembership(Number(event.target.value))}>
                {membershipOptions.map((option) => (
                  <option value={option.index} key={option.index}>{option.label}</option>
                ))}
              </select>
            </label>
            <dl>
              <div><dt>Tenant</dt><dd>{membership.tenant_id}</dd></div>
              <div><dt>Role</dt><dd>{membership.role_id}</dd></div>
            </dl>
            <nav className="workspace-nav" aria-label="Workspace sections">
              <button
                className={activeView === "chat" ? "nav-button active" : "nav-button"}
                type="button"
                onClick={() => { setActiveView("chat"); setError(""); }}
              >
                Chat
              </button>
              {isAdmin && (
                <button
                  className={activeView === "admin" ? "nav-button active" : "nav-button"}
                  type="button"
                  onClick={() => { setActiveView("admin"); setError(""); }}
                >
                  Documents
                </button>
              )}
            </nav>
            <button className="secondary-button" type="button" onClick={signOut}>Sign out</button>
          </aside>

          {activeView === "chat" ? <div className="chat-panel">
            <div className="chat-heading">
              <div>
                <p className="eyebrow">Approved evidence only</p>
                <h2>Ask {platformName}</h2>
              </div>
              <label className="language-control">
                Answer language
                <select value={language} onChange={(event) => setLanguage(event.target.value)}>
                  <option value="en">English</option>
                  <option value="ar">العربية</option>
                </select>
              </label>
            </div>

            <form className="question-form" onSubmit={askQuestion}>
              <label htmlFor="question">Question</label>
              <textarea
                id="question"
                dir={direction}
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask a question about the selected platform..."
                rows="4"
              />
              <div className="form-actions">
                <button type="button" className="text-button" onClick={() => setQuestion(SAMPLE_QUESTIONS[membership.platform_id] ?? "")}>
                  Use sample question
                </button>
                <button type="submit" disabled={!canSend}>{busy ? "Checking documents..." : "Ask question"}</button>
              </div>
            </form>

            {error && <p className="error-message" role="alert">{error}</p>}
            {answer && (
              <article className={`answer-card ${answer.fallback ? "fallback" : ""}`} dir={direction}>
                <div className="answer-status">
                  <span>{answer.fallback ? "Controlled fallback" : "Grounded response"}</span>
                  <span>{answer.citations.length} citation{answer.citations.length === 1 ? "" : "s"}</span>
                </div>
                <p className="answer-text">{answer.answer}</p>
                {answer.citations.length > 0 && (
                  <div className="citations">
                    <h3>Sources</h3>
                    {answer.citations.map((citation) => (
                      <div className="citation" key={`${citation.document_name}-${citation.page}-${citation.section}`}>
                        <strong>{citation.document_name}</strong>
                        <span>Version {citation.version} · Page {citation.page} · {citation.section}</span>
                      </div>
                    ))}
                  </div>
                )}
              </article>
            )}
          </div> : (
            <div className="chat-panel admin-panel">
              <div className="chat-heading">
                <div>
                  <p className="eyebrow">Administrator dashboard</p>
                  <h2>{platformName} documents</h2>
                </div>
                <span className="stage-badge">Approved document ingestion</span>
              </div>

              <form className="document-form" onSubmit={uploadDocument}>
                <div className="form-grid">
                  <label>
                    Document title
                    <input
                      value={documentTitle}
                      onChange={(event) => setDocumentTitle(event.target.value)}
                      placeholder="Example: IMTITHAL Controls Guide"
                      required
                    />
                  </label>
                  <label>
                    Version
                    <input
                      value={documentVersion}
                      onChange={(event) => setDocumentVersion(event.target.value)}
                      required
                    />
                  </label>
                  <label>
                    Document language
                    <select value={documentLanguage} onChange={(event) => setDocumentLanguage(event.target.value)}>
                      <option value="en">English</option>
                      <option value="ar">Arabic</option>
                    </select>
                  </label>
                  <label>
                    Module (optional)
                    <input
                      value={documentModule}
                      onChange={(event) => setDocumentModule(event.target.value)}
                      placeholder="Example: Controls"
                    />
                  </label>
                  <label>
                    Who can use this document?
                    <select value={documentAccess} onChange={(event) => setDocumentAccess(event.target.value)}>
                      <option value="all_users">Administrators and platform users</option>
                      <option value="admins_only">Administrators only</option>
                    </select>
                  </label>
                  <label>
                    Approved PDF
                    <input
                      type="file"
                      accept="application/pdf,.pdf"
                      onChange={(event) => setDocumentFile(event.target.files?.[0] ?? null)}
                      required
                    />
                  </label>
                </div>
                <p className="form-note">
                  The platform and tenant come from the signed-in administrator account.
                  Only PDF files up to 10 MB are accepted.
                </p>
                <div className="form-actions">
                  <button type="submit" disabled={busy || !documentFile || !documentTitle.trim()}>
                    {busy ? "Saving document..." : "Upload approved document"}
                  </button>
                </div>
              </form>

              {error && <p className="error-message" role="alert">{error}</p>}
              {documentMessage && <p className="success-message">{documentMessage}</p>}
              {uploadResult && (
                <article className="upload-result">
                  <div>
                    <p className="eyebrow">Document saved successfully</p>
                    <h3>{uploadResult.title}</h3>
                    <p>{uploadResult.filename} · Version {uploadResult.version}</p>
                  </div>
                  <div className="result-counts">
                    <strong>{uploadResult.page_count}<span>pages</span></strong>
                    <strong>{uploadResult.chunk_count}<span>chunks</span></strong>
                    <strong>{uploadResult.embedded_chunk_count}<span>embeddings</span></strong>
                  </div>
                  <div className="chunk-list">
                    {uploadResult.chunks.map((chunk) => (
                      <div key={`${chunk.page_number}-${chunk.chunk_index}`}>
                        <strong>Page {chunk.page_number} · {chunk.section}</strong>
                        <span>Chunk {chunk.chunk_index + 1} · {chunk.word_count} words</span>
                      </div>
                    ))}
                  </div>
                  <p className="next-stage-note">
                    The private PDF, document version, citation-aware chunks, and local embeddings
                    are now stored in Supabase. Filtered vector retrieval is the next small step.
                  </p>
                </article>
              )}

              <section className="document-list">
                <div className="document-list-heading">
                  <div>
                    <p className="eyebrow">Stored knowledge</p>
                    <h3>Document versions</h3>
                  </div>
                  <button className="secondary-button" type="button" onClick={loadDocuments}>Refresh</button>
                </div>
                {documents.length === 0 ? (
                  <p className="form-note">No stored document versions are available for this platform and tenant.</p>
                ) : documents.map((item) => (
                  <article className="document-row" key={item.version_id}>
                    <div>
                      <strong>{item.title}</strong>
                      <span>Version {item.version} · {item.language.toUpperCase()} · {item.chunk_count} chunks</span>
                    </div>
                    <span className={`document-status ${item.status}`}>{item.status}</span>
                    <div className="document-actions">
                      <button type="button" disabled={busy} onClick={() => runDocumentAction("reindex", item)}>Re-index</button>
                      <button className="retire-button" type="button" disabled={busy || item.status === "retired"} onClick={() => runDocumentAction("retire", item)}>Retire</button>
                    </div>
                  </article>
                ))}
              </section>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
