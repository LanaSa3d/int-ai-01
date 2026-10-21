import { useEffect, useMemo, useRef, useState } from "react";
import { ThumbsDown, ThumbsUp, Trash2 } from "lucide-react";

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

function chatStorageKey(userId, membership) {
  return `int-ai-01:chats:${userId}:${membership.platform_id}:${membership.tenant_id}`;
}

function readChats(userId, membership) {
  try {
    const saved = JSON.parse(localStorage.getItem(chatStorageKey(userId, membership)) ?? "[]");
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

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
  const [userId, setUserId] = useState("");
  const [memberships, setMemberships] = useState([]);
  const [membershipIndex, setMembershipIndex] = useState(0);
  const [language, setLanguage] = useState("en");
  const [question, setQuestion] = useState("");
  const [chats, setChats] = useState([]);
  const [remoteChats, setRemoteChats] = useState([]);
  const [remoteMessages, setRemoteMessages] = useState([]);
  const [feedbackDrafts, setFeedbackDrafts] = useState({});
  const [activeChatId, setActiveChatId] = useState(null);
  const [activeChatSource, setActiveChatSource] = useState("remote");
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
  const conversationEndRef = useRef(null);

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
  const activeChat = activeChatSource === "remote"
    ? { messages: remoteMessages }
    : chats.find((chat) => chat.id === activeChatId);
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

  useEffect(() => {
    if (userId && membership) {
      try {
        localStorage.setItem(chatStorageKey(userId, membership), JSON.stringify(chats));
      } catch {
        // Chat remains usable when browser storage is unavailable.
      }
    }
  }, [chats, userId, membershipIndex]);

  useEffect(() => {
    conversationEndRef.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [activeChatId, activeChat?.messages.length, busy]);

  async function loadConversations(accessToken, selectedMembership) {
    const response = await fetch(`${API_URL}/platforms/${selectedMembership.platform_id}/conversations?tenant_id=${selectedMembership.tenant_id}`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    const body = await response.json();
    if (!response.ok) throw new Error(readableError(response.status, body));
    setRemoteChats(body);
  }

  async function loadConversation(conversationId, accessToken, selectedMembership) {
    const response = await fetch(`${API_URL}/platforms/${selectedMembership.platform_id}/conversations/${conversationId}?tenant_id=${selectedMembership.tenant_id}`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    const body = await response.json();
    if (!response.ok) throw new Error(readableError(response.status, body));
    return body.messages.map((message) => message.role === "user"
      ? { id: message.id, role: "user", text: message.content, language: message.language }
      : { id: message.id, role: "assistant", answer: { answer: message.content, fallback: message.fallback, citations: message.citations }, language: message.language, feedback: message.feedback });
  }

  async function signIn(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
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
      setUserId(contextBody.user_id);
      setMemberships(contextBody.memberships);
      setMembershipIndex(0);
      setChats(readChats(contextBody.user_id, contextBody.memberships[0]));
      await loadConversations(loginBody.access_token, contextBody.memberships[0]);
      setRemoteMessages([]);
      setActiveChatId(null);
      setActiveChatSource("remote");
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
    if (activeChatSource === "remote") {
      setBusy(true);
      setError("");
      setQuestion("");
      const optimisticMessage = { id: crypto.randomUUID(), role: "user", text: currentQuestion, language };
      setRemoteMessages((current) => [...current, optimisticMessage]);
      try {
        let conversationId = activeChatId;
        if (!conversationId) {
          const createResponse = await fetch(`${API_URL}/platforms/${membership.platform_id}/conversations`, {
            method: "POST",
            headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
            body: JSON.stringify({ tenant_id: membership.tenant_id }),
          });
          const created = await createResponse.json();
          if (!createResponse.ok) throw new Error(readableError(createResponse.status, created));
          conversationId = created.id;
          setActiveChatId(conversationId);
        }
        const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/conversations/${conversationId}/query`, {
          method: "POST",
          headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
          body: JSON.stringify({ question: currentQuestion, language, tenant_id: membership.tenant_id }),
        });
        const body = await response.json();
        if (!response.ok) throw new Error(readableError(response.status, body));
        setRemoteMessages(await loadConversation(conversationId, token, membership));
        await loadConversations(token, membership);
      } catch (caughtError) {
        setRemoteMessages((current) => current.filter((message) => message.id !== optimisticMessage.id));
        setError(caughtError.message);
        setQuestion(currentQuestion);
      } finally {
        setBusy(false);
      }
      return;
    }
    const previousQuestions = activeChat?.messages
      .filter((message) => message.role === "user")
      .slice(-3)
      .map((message) => message.text) ?? [];
    const chatId = activeChatId ?? crypto.randomUUID();
    const messageId = crypto.randomUUID();
    const questionMessage = { id: messageId, role: "user", text: currentQuestion, language };
    if (!activeChatId) {
      setActiveChatId(chatId);
      setChats((current) => [{ id: chatId, title: currentQuestion, messages: [questionMessage] }, ...current]);
    } else {
      setChats((current) => {
        const chat = current.find((item) => item.id === chatId);
        return chat
          ? [{ ...chat, messages: [...chat.messages, questionMessage] }, ...current.filter((item) => item.id !== chatId)]
          : current;
      });
    }
    setBusy(true);
    setError("");
    setQuestion("");
    try {
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/chat/query`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ question: currentQuestion, language, tenant_id: membership.tenant_id, previous_questions: previousQuestions }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setChats((current) => current.map((chat) => chat.id === chatId
        ? { ...chat, messages: [...chat.messages, { id: crypto.randomUUID(), role: "assistant", answer: body, language }] }
        : chat));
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
    if (action === "retire" && !window.confirm(`Retire ${item.title}? It will remain in history but will no longer be searchable.`)) return;
    if (action === "delete" && !window.confirm(`Permanently delete ${item.title}, all versions, chunks, and stored files? This cannot be undone.`)) return;
    setBusy(true);
    setError("");
    setDocumentMessage("");
    try {
      const path = action === "retire" ? `documents/${item.document_id}/retire` : action === "delete" ? `documents/${item.document_id}` : `document-versions/${item.version_id}/reindex`;
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/${path}?tenant_id=${membership.tenant_id}`, {
        method: action === "delete" ? "DELETE" : "POST",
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
    setChats(readChats(userId, nextMembership));
    setRemoteChats([]);
    setRemoteMessages([]);
    setActiveChatId(null);
    setActiveChatSource("remote");
    setQuestion(SAMPLE_QUESTIONS[nextMembership.platform_id] ?? "");
    setError("");
    setActiveView("chat");
    setUploadResult(null);
    setDocuments([]);
    setDocumentMessage("");
    loadConversations(token, nextMembership).catch((caughtError) => setError(caughtError.message));
  }

  function signOut() {
    setToken("");
    setUserId("");
    setMemberships([]);
    setChats([]);
    setRemoteChats([]);
    setRemoteMessages([]);
    setActiveChatId(null);
    setActiveChatSource("remote");
    const selectedAccount = demoAccounts.find((account) => account.platform_id === selectedDemoPlatform);
    setEmail(selectedAccount?.email ?? "");
    setPassword(selectedAccount?.password ?? "");
    setQuestion("");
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

  function newChat() {
    if (busy) return;
    setActiveChatId(null);
    setActiveChatSource("remote");
    setRemoteMessages([]);
    setQuestion(SAMPLE_QUESTIONS[membership.platform_id] ?? "");
    setError("");
    setActiveView("chat");
  }

  function openChat(chatId) {
    if (busy) return;
    setActiveChatId(chatId);
    setActiveChatSource("local");
    setQuestion("");
    setError("");
    setActiveView("chat");
  }

  async function openRemoteChat(chatId) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const messages = await loadConversation(chatId, token, membership);
      setRemoteMessages(messages);
      setActiveChatId(chatId);
      setActiveChatSource("remote");
      setQuestion("");
      setActiveView("chat");
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
  }

  async function deleteRemoteChat(chat) {
    if (busy || !window.confirm(`Delete "${chat.title}" and all of its messages?`)) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/conversations/${chat.id}?tenant_id=${membership.tenant_id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(readableError(response.status, body));
      }
      setRemoteChats((current) => current.filter((item) => item.id !== chat.id));
      if (activeChatSource === "remote" && activeChatId === chat.id) {
        setActiveChatId(null);
        setRemoteMessages([]);
        setQuestion(SAMPLE_QUESTIONS[membership.platform_id] ?? "");
      }
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
  }

  async function saveFeedback(messageId, rating) {
    if (busy || activeChatSource !== "remote" || !activeChatId) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/platforms/${membership.platform_id}/conversations/${activeChatId}/messages/${messageId}/feedback`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ tenant_id: membership.tenant_id, rating, comment: feedbackDrafts[messageId]?.trim() || null }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(readableError(response.status, body));
      setRemoteMessages((current) => current.map((message) => message.id === messageId ? { ...message, feedback: body } : message));
    } catch (caughtError) {
      setError(caughtError.message);
    } finally {
      setBusy(false);
    }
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
        <div className="chat-history-nav">
          <div className="chat-history-heading"><span>Chats</span><button type="button" onClick={newChat} disabled={busy} title="New chat" aria-label="New chat">＋</button></div>
          <div className="chat-history-list">
            {remoteChats.map((chat) => <div className={`chat-history-row ${activeChatSource === "remote" && chat.id === activeChatId && activeView === "chat" ? "active" : ""}`} key={chat.id}><button type="button" className="chat-history-item" onClick={() => openRemoteChat(chat.id)} disabled={busy} title={chat.title}>{chat.title}</button><button type="button" className="chat-delete-button" onClick={() => deleteRemoteChat(chat)} disabled={busy} title="Delete chat" aria-label={`Delete ${chat.title}`}><Trash2 size={14} strokeWidth={1.8} /></button></div>)}
            {remoteChats.length === 0 && <span className="chat-history-empty">No saved chats yet</span>}
          </div>
          {chats.length > 0 && <><div className="chat-history-heading"><span>Earlier on this device</span></div><div className="chat-history-list">{chats.map((chat) => <button type="button" key={chat.id} className={`chat-history-item ${activeChatSource === "local" && chat.id === activeChatId && activeView === "chat" ? "active" : ""}`} onClick={() => openChat(chat.id)} disabled={busy} title={chat.title}>{chat.title}</button>)}</div></>}
        </div>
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
              {!activeChat?.messages.length && !busy && (
                <div className="empty-state">
                  <div className="assistant-orb">A</div><h3>How can I help?</h3><p>I’ll answer using the documents available in this workspace.</p>
                </div>
              )}
              {activeChat?.messages.map((message) => message.role === "user" ? <div className="message-row user-message" key={message.id}><div className="message-bubble" dir={message.language === "ar" ? "rtl" : "ltr"}>{message.text}</div><div className="message-avatar user">LS</div></div> : (
                <div className="message-row assistant-message" key={message.id}>
                  <div className="message-avatar assistant">A</div>
                  <div className={`assistant-response ${message.answer.fallback ? "fallback" : ""}`} dir={message.language === "ar" ? "rtl" : "ltr"}>
                    <div className="response-label">{message.answer.fallback ? "No matching evidence" : "Answer"}</div>
                    <p>{message.answer.answer}</p>
                    {message.answer.citations.length > 0 && <div className="source-section"><span className="source-heading">Sources</span>{message.answer.citations.map((citation, index) => <div className="source-item" key={`${citation.document_name}-${citation.page}-${citation.section}`}><span className="source-number">{index + 1}</span><div><strong>{citation.document_name}</strong><span>Version {citation.version} · Page {citation.page} · {citation.section}</span></div></div>)}</div>}
                    {activeChatSource === "remote" && <div className="feedback-controls"><span>Helpful?</span><button type="button" title="Helpful answer" aria-label="Helpful answer" aria-pressed={message.feedback?.rating === 1} disabled={busy} onClick={() => saveFeedback(message.id, 1)}><ThumbsUp size={15} /></button><button type="button" title="Not helpful" aria-label="Not helpful" aria-pressed={message.feedback?.rating === -1} disabled={busy} onClick={() => saveFeedback(message.id, -1)}><ThumbsDown size={15} /></button><input type="text" maxLength="500" aria-label="Optional feedback note" placeholder="Optional note" value={feedbackDrafts[message.id] ?? message.feedback?.comment ?? ""} onChange={(event) => setFeedbackDrafts((current) => ({ ...current, [message.id]: event.target.value }))} /><button type="button" className="feedback-save" disabled={busy || !message.feedback} onClick={() => saveFeedback(message.id, message.feedback.rating)}>Save note</button></div>}
                  </div>
                </div>
              ))}
              {busy && activeView === "chat" && <div className="message-row assistant-message"><div className="message-avatar assistant">A</div><div className="thinking-bubble"><span /><span /><span /></div></div>}
              {error && <div className="alert error conversation-alert" role="alert">{error}</div>}
              <div ref={conversationEndRef} />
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
                  <div className="document-table"><div className="table-header"><span>Document</span><span>Status</span><span>Actions</span></div>{documents.map((item) => <article className="document-entry" key={item.version_id}><div className="document-main"><span className="pdf-icon">{item.file_type.toUpperCase()}</span><div><strong>{item.title}</strong><span>v{item.version} · {item.language.toUpperCase()} · {item.chunk_count} chunks{item.module ? ` · ${item.module}` : ""}</span></div></div><span className={`status-pill ${item.status}`}>{item.status}</span><div className="row-actions"><button type="button" disabled={busy} onClick={() => runDocumentAction("reindex", item)}>Re-index</button><button className="danger-action" type="button" disabled={busy || item.status === "retired"} onClick={() => runDocumentAction("retire", item)}>Retire</button><button className="danger-action" type="button" disabled={busy} onClick={() => runDocumentAction("delete", item)}>Delete</button></div></article>)}</div>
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
