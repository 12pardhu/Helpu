import { useEffect, useMemo, useRef, useState } from "react";
import { AudioLines, Bot, Check, Copy, EyeOff, LogIn, LogOut, Mic, Monitor, MonitorUp, Pin, Send, ShieldCheck, Sparkles, Square } from "lucide-react";

type Mode = "interview" | "meeting" | "coding" | "general";
const DEFAULT_API = "https://helpu-ksa1.onrender.com";
const isFloating = new URLSearchParams(window.location.search).get("floating") === "1";

export default function App() {
  const [baseUrl, setBaseUrl] = useState(DEFAULT_API);
  const [token, setToken] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [register, setRegister] = useState(false);
  const [fullName, setFullName] = useState("");
  const [mode, setMode] = useState<Mode>("interview");
  const [prompt, setPrompt] = useState("");
  const [answer, setAnswer] = useState("");
  const [answerSources, setAnswerSources] = useState<any[]>([]);
  const [style, setStyle] = useState("interview-ready");
  const [followUpQuestions, setFollowUpQuestions] = useState<string[]>([]);
  const [followUpBusy, setFollowUpBusy] = useState(false);
  const [status, setStatus] = useState("Audio and screen capture are off.");
  const [sessionHistory, setSessionHistory] = useState<any[]>([]);
  const [inbox, setInbox] = useState<any[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [panel, setPanel] = useState<"history"|"notifications"|null>(null);
  const [busy, setBusy] = useState(false);
  const [loggedInEmail, setLoggedInEmail] = useState("");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [recording, setRecording] = useState(false);
  const [continuousScreen, setContinuousScreen] = useState(false);
  const screenStream = useRef<MediaStream | null>(null);
  const screenTimer = useRef<number | null>(null);
  const screenBusy = useRef(false);
  const [liveMode, setLiveMode] = useState(false);
  const [autoSuggest, setAutoSuggest] = useState(true);
  const [copied, setCopied] = useState(false);
  const [audioDevices, setAudioDevices] = useState<MediaDeviceInfo[]>([]);
  const [audioDeviceId, setAudioDeviceId] = useState("");
  const [overlayPinned, setOverlayPinned] = useState(true);
  const [overlayOpacity, setOverlayOpacity] = useState(1);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const chunks = useRef<Blob[]>([]);
  const liveSocket = useRef<WebSocket | null>(null);
  const autoSuggestRef = useRef(true);
  const autoBusy = useRef(false);
  const liveTranscript = useRef<string[]>([]);
  const lastQuestion = useRef("");
  const base = useMemo(() => baseUrl.replace(/\/+$/, ""), [baseUrl]);

  async function api(path: string, init: RequestInit = {}) {
    const headers = new Headers(init.headers || {});
    if (token) headers.set("Authorization", "Bearer " + token);
    let response = await fetch(base + "/api/v1" + path, { ...init, headers });
    if (response.status === 401 && refreshToken && path !== "/auth/refresh") {
      const renewed = await fetch(base + "/api/v1/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refreshToken }) });
      if (renewed.ok) {
        const pair = await renewed.json();
        setToken(pair.access_token); setRefreshToken(pair.refresh_token);
        await window.helpuDesktop.saveToken(JSON.stringify({ access_token: pair.access_token, refresh_token: pair.refresh_token }));
        headers.set("Authorization", "Bearer " + pair.access_token);
        response = await fetch(base + "/api/v1" + path, { ...init, headers });
      }
    }
    const data = response.status === 204 ? null : await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data?.detail || "Request failed (" + response.status + ")");
    return data;
  }
  useEffect(() => {
    let active = true;
    window.helpuDesktop.getToken().then((saved) => { if (active && saved) { try { const pair = JSON.parse(saved); setToken(pair.access_token); setRefreshToken(pair.refresh_token || null); } catch { setToken(saved); } } });
    return () => { active = false; };
  }, []);
  useEffect(() => {
    let active = true;
    const applySession = (value: { sessionId: number | null; mode: string }) => {
      if (!active) return;
      setSessionId(value.sessionId);
      if (["interview", "meeting", "coding", "general"].includes(value.mode)) setMode(value.mode as Mode);
    };
    const unsubscribe = window.helpuDesktop.onActiveSession(applySession);
    window.helpuDesktop.getActiveSession().then(applySession).catch(() => {});
    return () => { active = false; unsubscribe(); };
  }, []);
  useEffect(() => {
    let active = true;
    const applyOverlay = (value: { pinned: boolean; opacity: number }) => {
      if (!active) return;
      setOverlayPinned(value.pinned); setOverlayOpacity(value.opacity);
    };
    const unsubscribe = window.helpuDesktop.onOverlayOptions(applyOverlay);
    window.helpuDesktop.getOverlayOptions().then(applyOverlay).catch(() => {});
    return () => { active = false; unsubscribe(); };
  }, []);
  useEffect(() => {
    const unsubscribe = window.helpuDesktop.onAuthCleared(() => {
      if (liveMode) void stopLiveCapture(); else void stopCapture(false);
      setToken(null); setRefreshToken(null); setLoggedInEmail(""); setSessionId(null); setAnswer(""); setAnswerSources([]); setFollowUpQuestions([]);
      setStatus("Signed out from the shared desktop session.");
    });
    return unsubscribe;
  }, [liveMode]);
  useEffect(() => {
    if (!token) return;
    api("/auth/me").then((u) => setLoggedInEmail(u.email)).catch(async () => {
      await window.helpuDesktop.clearSharedToken(); setToken(null);
    });
    void refreshWorkspacePanels();
  }, [token, base]);

  async function refreshWorkspacePanels() {
    try {
      const [sessions, notifications] = await Promise.all([api("/sessions"), api("/notifications")]);
      setSessionHistory(Array.isArray(sessions) ? sessions : []);
      setInbox(notifications.items || []);
      setUnreadCount(notifications.unread_count || 0);
    } catch (error) { setStatus("Workspace refresh: " + (error as Error).message); }
  }

  async function openHistorySession(id:number) {
    try {
      const item=await api("/sessions/"+id);
      setSessionId(item.id); setMode(item.session_type || "general");
      void window.helpuDesktop.setActiveSession({sessionId:item.id,mode:item.session_type || "general"});
      setPrompt(item.transcript || item.content || (Array.isArray(item.messages)?item.messages.map((message:any)=>message.content).join("\n\n"):"")); setPanel(null);
      setStatus("Session #"+id+" loaded. Continue with its saved context.");
    } catch(error) { setStatus((error as Error).message); }
  }

  async function markInboxRead(id:string) {
    try { await api("/notifications/"+encodeURIComponent(id)+"/read",{method:"POST"}); await refreshWorkspacePanels(); }
    catch(error) { setStatus((error as Error).message); }
  }

  async function markInboxReadAll() {
    try { await api("/notifications/read-all",{method:"POST"}); await refreshWorkspacePanels(); }
    catch(error) { setStatus((error as Error).message); }
  }

  async function authenticate() {
    setBusy(true); setStatus("Signing in…");
    try {
      const data = await api("/auth/" + (register ? "register" : "login"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(register ? { email, full_name: fullName, password } : { email, password }),
      });
      if (data.verification_required) { setStatus(data.message); return; }
      await window.helpuDesktop.saveToken(JSON.stringify({ access_token: data.access_token, refresh_token: data.refresh_token }));
      setToken(data.access_token); setRefreshToken(data.refresh_token); setLoggedInEmail(data.user.email); setPassword(""); setStatus("Signed in securely.");
    } catch (error) { setStatus((error as Error).message); }
    finally { setBusy(false); }
  }
  async function logout() {
    if (refreshToken) { try { await api("/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refreshToken }) }); } catch {} }
    if (liveMode) await stopLiveCapture(); else await stopCapture(false); await window.helpuDesktop.clearSharedToken(); void window.helpuDesktop.setActiveSession({ sessionId: null, mode: "interview" }); setToken(null); setRefreshToken(null); setLoggedInEmail(""); setSessionId(null); setAnswer("");
  }
  async function createSession(kind: Mode = mode): Promise<number> {
    const s = await api("/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: "New " + kind + " session", session_type: kind }) });
    setMode(kind);
    setSessionId(s.id); void window.helpuDesktop.setActiveSession({ sessionId: s.id, mode: kind }); setStatus("Session #" + s.id + " is ready and synced across desktop windows."); return s.id as number;
  }
  async function streamAsk(payload: Record<string, unknown>): Promise<string> {
    const headers = new Headers({ "Content-Type": "application/json", Authorization: "Bearer " + token });
    let response = await fetch(base + "/api/v1/ai/stream", { method: "POST", headers, body: JSON.stringify(payload) });
    if (response.status === 401 && refreshToken) {
      const renewed = await fetch(base + "/api/v1/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refreshToken }) });
      if (renewed.ok) {
        const pair = await renewed.json(); setToken(pair.access_token); setRefreshToken(pair.refresh_token);
        await window.helpuDesktop.saveToken(JSON.stringify({ access_token: pair.access_token, refresh_token: pair.refresh_token }));
        headers.set("Authorization", "Bearer " + pair.access_token);
        response = await fetch(base + "/api/v1/ai/stream", { method: "POST", headers, body: JSON.stringify(payload) });
      }
    }
    if (response.status === 422) {
      const result = await api("/ai/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      setAnswerSources(result.sources || []);
      return result.answer;
    }
    if (!response.ok || !response.body) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data?.detail || "Streaming request failed (" + response.status + ")");
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let full = "";
    while (true) {
      const part = await reader.read();
      if (part.done) break;
      buffer += decoder.decode(part.value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";
      for (const event of events) {
        const line = event.split("\n").find(x => x.startsWith("data:"));
        if (!line) continue;
        const value = line.slice(5).trim();
        if (value === "[DONE]") continue;
        const item = JSON.parse(value);
        if (item.error) throw new Error(item.error);
        if (item.sources) setAnswerSources(item.sources);
        if (item.delta) { full += item.delta; setAnswer(full); }
      }
    }
    return full;
  }
  async function ask() {
    if (!prompt.trim()) return;
    setBusy(true); setAnswer("");
    try {
      const activeId = sessionId || await createSession();
      setFollowUpQuestions([]); setAnswerSources([]);
      const text = await streamAsk({ prompt, mode, style, session_id: activeId });
      setAnswer(text || "No response was returned."); setPrompt(""); setStatus("Response generated.");
    } catch (error) { setAnswer((error as Error).message); }
    finally { setBusy(false); }
  }
  async function generateFollowUps() {
    if (sessionId === null) return;
    setFollowUpBusy(true);
    try {
      const result = await api("/ai/follow-ups", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
        prompt: "Generate the next interviewer questions from my latest answer.", mode: "interview", style, session_id: sessionId
      }) });
      setFollowUpQuestions(result.questions || []);
      setStatus("Three follow-up questions are ready.");
    } catch (error) { setStatus((error as Error).message); }
    finally { setFollowUpBusy(false); }
  }
  async function refreshAudioDevices() {
    try {
      const permission = await navigator.mediaDevices.getUserMedia({ audio: audioDeviceId ? { deviceId: { exact: audioDeviceId } } : true });
      permission.getTracks().forEach(track => track.stop());
      const all = await navigator.mediaDevices.enumerateDevices();
      const inputs = all.filter(device => device.kind === "audioinput");
      setAudioDevices(inputs);
      if (!audioDeviceId && inputs.length) setAudioDeviceId(inputs[0].deviceId);
      setStatus(inputs.length + " microphone input(s) available.");
    } catch (error) { setStatus("Microphone permission/device error: " + (error as Error).message); }
  }

  async function startCapture(kind: "microphone" | "system") {
    if (!token) return;
    try {
      const source = kind === "microphone"
        ? await navigator.mediaDevices.getUserMedia({ audio: true })
        : await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });
      const audioTracks = source.getAudioTracks();
      if (!audioTracks.length) { source.getTracks().forEach(t => t.stop()); setStatus("No audio track was shared. Select a screen/window and enable system audio in the sharing prompt."); return; }
      const audioOnly = new MediaStream(audioTracks);
      setLiveMode(false);
      stream.current = source; chunks.current = [];
      recorder.current = new MediaRecorder(audioOnly);
      recorder.current.ondataavailable = (event) => { if (event.data.size) chunks.current.push(event.data); };
      recorder.current.onstart = () => { setRecording(true); setStatus(kind === "microphone" ? "Microphone is recording. Stop when ready to transcribe." : "Shared system audio is recording. Stop when ready to transcribe."); };
      recorder.current.start();
    } catch (error) { setStatus("Capture was cancelled or unavailable: " + (error as Error).message); }
  }
  async function stopCapture(transcribe = true) {
    const active = recorder.current;
    if (!active || active.state !== "recording") { stream.current?.getTracks().forEach(t => t.stop()); stream.current = null; return; }
    await new Promise<void>((resolve) => {
      active.onstop = async () => {
        try {
          if (transcribe && chunks.current.length) {
            setBusy(true); setStatus("Transcribing audio…");
            const blob = new Blob(chunks.current, { type: active.mimeType || "audio/webm" });
            const form = new FormData(); form.append("file", blob, "helpu-audio.webm");
            const result = await api("/transcription/transcribe", { method: "POST", body: form });
            setPrompt((current) => [current, result.text].filter(Boolean).join("\n"));
            setStatus("Transcription ready. Audio was not stored by NOVA.");
          } else setStatus("Capture stopped.");
        } catch (error) { setStatus((error as Error).message); }
        finally {
          stream.current?.getTracks().forEach(t => t.stop()); stream.current = null;
          recorder.current = null; chunks.current = []; setRecording(false); setBusy(false); resolve();
        }
      };
      active.stop();
    });
  }

  async function startLiveCapture(kind: "microphone" | "system") {
    if (!token) return;
    try {
      const source = kind === "microphone"
        ? await navigator.mediaDevices.getUserMedia({ audio: true })
        : await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });
      if (!source.getAudioTracks().length) { source.getTracks().forEach(t => t.stop()); setStatus("No shared audio track was available."); return; }
      const scheme = base.startsWith("https:") ? "wss:" : "ws:";
      const socket = new WebSocket(scheme + base.replace(/^https?:/, "") + "/api/v1/ws/transcription");
      liveSocket.current = socket; stream.current = source; chunks.current = []; liveTranscript.current = []; lastQuestion.current = "";
      socket.onopen = () => socket.send(JSON.stringify({ token }));
      socket.onmessage = (event) => {
        try {
          const item = JSON.parse(event.data);
          if (item.type === "ready") setStatus("Live transcription connected. Capture is active; stop when finished.");
          if (item.type === "transcript" && item.text) {
            liveTranscript.current.push(item.text);
            setPrompt(current => [current, item.text].filter(Boolean).join("\n"));
            setStatus("Live transcript received · " + item.question_detection.kind + (item.question_detection.is_question ? " question detected" : ""));
            const normalized = item.text.trim().toLowerCase();
            if (item.question_detection.is_question && autoSuggestRef.current && !autoBusy.current && normalized !== lastQuestion.current) {
              lastQuestion.current = normalized;
              autoBusy.current = true;
              void (async () => {
                try {
                  const activeId = sessionId || await createSession();
                  const context = liveTranscript.current.slice(-6).join("\n");
                  await streamAsk({ prompt: "Answer this detected question using the recent conversation context. Do not invent personal experience.\nQuestion: " + item.text + "\nRecent context:\n" + context, mode, style: "interview-ready", session_id: activeId });
                } catch (error) { setStatus("Auto-suggestion: " + (error as Error).message); }
                finally { autoBusy.current = false; }
              })();
            }
          }
          if (item.type === "error") setStatus(item.message);
        } catch { setStatus("Received an unreadable transcription event."); }
      };
      socket.onerror = () => setStatus("Live transcription connection failed. Check the speech provider configuration.");
      const audioOnly = new MediaStream(source.getAudioTracks());
      const media = new MediaRecorder(audioOnly); recorder.current = media;
      media.ondataavailable = async (event) => {
        if (event.data.size && socket.readyState === WebSocket.OPEN) socket.send(await event.data.arrayBuffer());
      };
      media.onstart = () => { setRecording(true); setLiveMode(true); setStatus("Live audio capture is active. Stop to finish."); };
      media.start(3500);
    } catch (error) { setStatus("Live capture was cancelled or unavailable: " + (error as Error).message); }
  }
  async function stopLiveCapture() {
    const active = recorder.current;
    if (active && active.state === "recording") await new Promise<void>(resolve => {
      active.onstop = () => {
        try { if (liveSocket.current?.readyState === WebSocket.OPEN) liveSocket.current.send(JSON.stringify({ type: "stop" })); } catch {}
        liveSocket.current?.close(); liveSocket.current = null;
        stream.current?.getTracks().forEach(t => t.stop()); stream.current = null;
        recorder.current = null; setRecording(false); setLiveMode(false); setStatus("Live transcription stopped."); resolve();
      };
      active.stop();
    });
  }

  async function captureScreen() {
    let display: MediaStream | null = null;
    try {
      display = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
      const video = document.createElement("video"); video.srcObject = display; await video.play();
      const canvas = document.createElement("canvas"); canvas.width = video.videoWidth; canvas.height = video.videoHeight;
      canvas.getContext("2d")?.drawImage(video, 0, 0);
      const blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob((value) => value ? resolve(value) : reject(new Error("Screenshot could not be captured")), "image/png"));
      display.getTracks().forEach(t => t.stop());
      const form = new FormData(); form.append("file", blob, "helpu-screen.png"); if (sessionId) form.append("session_id", String(sessionId));
      setBusy(true); setStatus("Analyzing the screen you explicitly selected…");
      const result = await api("/screen/analyze?question=" + encodeURIComponent("Explain the visible screen, code, or error. Separate visible facts from assumptions."), { method: "POST", body: form });
      setAnswer(result.analysis); setStatus("Screen analysis complete. Screenshot was not stored.");
    } catch (error) { display?.getTracks().forEach(t => t.stop()); setStatus((error as Error).message); }
    finally { setBusy(false); }
  }
  async function stopContinuousScreen() {
    if (screenTimer.current !== null) { window.clearInterval(screenTimer.current); screenTimer.current = null; }
    const active = screenStream.current; screenStream.current = null;
    active?.getTracks().forEach(track => track.stop());
    setContinuousScreen(false);
    setStatus("Continuous screen understanding stopped. No more frames will be sent.");
  }
  async function startContinuousScreen() {
    if (continuousScreen || screenStream.current) return;
    let active: MediaStream | null = null;
    try {
      active = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: { ideal: 2, max: 5 } }, audio: false });
      const track = active.getVideoTracks()[0];
      if (!track) throw new Error("The selected screen/window did not provide a video track.");
      const video = document.createElement("video"); video.muted = true; video.playsInline = true; video.srcObject = active; await video.play();
      screenStream.current = active;
      track.addEventListener("ended", () => { if (screenStream.current === active) void stopContinuousScreen(); }, { once: true });
      setContinuousScreen(true);
      setStatus("Continuous screen is ON. A reduced frame is sent every 8 seconds while sharing remains visible.");
      const captureFrame = async () => {
        if (screenBusy.current || screenStream.current !== active || video.readyState < 2) return;
        screenBusy.current = true;
        try {
          const scale = Math.min(1, 1280 / Math.max(video.videoWidth, video.videoHeight));
          const canvas = document.createElement("canvas"); canvas.width = Math.max(1, Math.round(video.videoWidth * scale)); canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
          canvas.getContext("2d")?.drawImage(video, 0, 0, canvas.width, canvas.height);
          const blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob(value => value ? resolve(value) : reject(new Error("Could not capture a screen frame.")), "image/jpeg", 0.62));
          const form = new FormData(); form.append("file", blob, "helpu-screen-frame.jpg"); form.append("question", "Review this newly selected screen frame. Identify visible changes, active questions, errors, or code relevant to the current Copilot session. Report only what is visible."); form.append("continuous", "true"); if (sessionId) form.append("session_id", String(sessionId));
          const result = await api("/screen/analyze", { method: "POST", body: form });
          if (screenStream.current === active) { setAnswer(result.analysis); setStatus("Continuous screen updated · next frame in 8 seconds. Select Stop screen to end sharing."); }
        } catch (error) {
          if (screenStream.current === active) { setStatus("Continuous screen failed: " + (error as Error).message); void stopContinuousScreen(); }
        } finally { screenBusy.current = false; }
      };
      await captureFrame();
      if (screenStream.current === active) screenTimer.current = window.setInterval(() => { void captureFrame(); }, 8000);
    } catch (error) {
      active?.getTracks().forEach(track => track.stop()); screenStream.current = null; setContinuousScreen(false);
      setStatus("Continuous screen was cancelled or unavailable: " + (error as Error).message);
    }
  }
  async function summarizeMeeting() {
    const transcript = prompt.trim();
    if (transcript.length < 20) { setStatus("Add at least 20 characters of meeting transcript first."); return; }
    setBusy(true); setAnswer("Summarizing meeting…");
    try {
      const activeId = await createSession("meeting");
      const result = await api("/meetings/summarize", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ transcript, session_id: activeId }) });
      setAnswer(result.summary); setPrompt(""); setStatus("Meeting summary and action items generated.");
    } catch (error) { setAnswer((error as Error).message); }
    finally { setBusy(false); }
  }

  async function copyAnswer() {
    try { await navigator.clipboard.writeText(answer); setCopied(true); window.setTimeout(() => setCopied(false), 1200); }
    catch { setStatus("Clipboard permission was unavailable."); }
  }

  if (!token) return <main className="login-shell">
    <div className="brand"><Sparkles size={20}/> NOVA <span>DESKTOP</span></div>
    <section className="login-card">
      <div className="eyebrow">YOUR AI WORK COMPANION</div><h1>{register ? "Create your NOVA account" : "Welcome back."}</h1>
      <p>Sign in to connect your secure desktop workspace to NOVA.</p>
      <label>API server URL<input value={baseUrl} onChange={e => setBaseUrl(e.target.value)} /></label>
      {register && <label>Full name<input value={fullName} onChange={e => setFullName(e.target.value)} /></label>}
      <label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} /></label>
      <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} /></label>
      <button className="primary wide" disabled={busy || !email || !password || (register && !fullName)} onClick={authenticate}><LogIn size={16}/>{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button>
      <button className="text-button" onClick={() => setRegister(!register)}>{register ? "Already registered? Sign in" : "New to NOVA? Create an account"}</button>
      <small>{status}</small>
    </section>
    <div className="privacy"><ShieldCheck size={15}/> Tokens are encrypted using Windows-backed Electron safeStorage where available.</div>
  </main>;

  return <main className={isFloating ? "app floating" : "app"}>
    <header className="topbar"><div className="brand"><Sparkles size={18}/> NOVA <span>{isFloating ? "QUICK COPILOT" : "DESKTOP"}</span></div><div className="top-actions"><span className="online"><i/> Connected</span>{isFloating ? <><button className="icon-button" title="Focus main NOVA window" onClick={() => window.helpuDesktop.focusMainWindow()}><Monitor size={16}/></button><button className="icon-button" title="Hide floating assistant" onClick={() => window.helpuDesktop.hideFloatingWindow()}><EyeOff size={16}/></button></> : <button className="icon-button" title="Open floating assistant (Ctrl+Shift+H)" onClick={() => window.helpuDesktop.toggleFloating()}><Pin size={16}/></button>}<button className="icon-button" title="Session history" onClick={()=>{setPanel(panel==="history"?null:"history");void refreshWorkspacePanels();}}><span className="desktop-count">{sessionHistory.length}</span> History</button><button className="icon-button" title="Notifications" onClick={()=>{setPanel(panel==="notifications"?null:"notifications");void refreshWorkspacePanels();}}>Inbox{unreadCount>0&&<span className="desktop-unread">{unreadCount>99?"99+":unreadCount}</span>}</button><button className="icon-button" title="Sign out on all desktop windows" onClick={logout}><LogOut size={16}/></button></div></header>
    {isFloating && <section className="overlay-toolbar">
      <label><input type="checkbox" checked={overlayPinned} onChange={e => { setOverlayPinned(e.target.checked); void window.helpuDesktop.setOverlayOptions({ pinned: e.target.checked, opacity: overlayOpacity }); }}/> Always on top</label>
      <label className="opacity-control">Opacity <input aria-label="Overlay opacity" type="range" min="55" max="100" value={Math.round(overlayOpacity * 100)} onChange={e => { const value = Number(e.target.value) / 100; setOverlayOpacity(value); void window.helpuDesktop.setOverlayOptions({ pinned: overlayPinned, opacity: value }); }}/><span>{Math.round(overlayOpacity * 100)}%</span></label>
    </section>}
    {panel && <section className="desktop-panel"><div className="desktop-panel-heading"><h2>{panel==="history"?"Recent sessions":"Notifications"}</h2><div className="row-actions"><button className="secondary" onClick={refreshWorkspacePanels}>Refresh</button>{panel==="notifications"&&unreadCount>0&&<button className="secondary" onClick={markInboxReadAll}>Mark all read</button>}<button className="icon-button" onClick={()=>setPanel(null)}>Close</button></div></div>{panel==="history"?(sessionHistory.length?sessionHistory.map(item=><button className="desktop-list-item" key={item.id} onClick={()=>void openHistorySession(item.id)}><span><strong>{item.title||("Session #"+item.id)}</strong><small>{item.session_type||item.kind||"general"} · {item.created_at?new Date(item.created_at).toLocaleString():""}</small></span><span>Open →</span></button>):<p className="desktop-empty">No saved sessions yet.</p>):(inbox.length?inbox.map(item=><div className={"desktop-list-item "+(item.read?"":"unread")} key={item.id}><span><strong>{item.title||"NOVA notification"}</strong><small>{item.message||""}</small><small>{item.created_at?new Date(item.created_at).toLocaleString():""}</small></span>{!item.read&&<button className="secondary" onClick={()=>void markInboxRead(item.id)}>Mark read</button>}</div>):<p className="desktop-empty">You're all caught up.</p>)}</section>}
    {sessionId !== null && <div className="shared-session"><span className="status-dot"/> Shared session #{sessionId} · {mode}</div>}
    <section className="welcome"><div className="eyebrow">PRIVATE AI WORKSPACE</div><h1>{isFloating ? "Stay in your flow." : "Think clearly. Communicate confidently."}</h1><p>{loggedInEmail}</p></section>
    <section className="control-card">
      <div className="mode-row"><label>Copilot mode<select value={mode} onChange={e => { const nextMode = e.target.value as Mode; setMode(nextMode); if (sessionId !== null) void window.helpuDesktop.setActiveSession({ sessionId, mode: nextMode }); }}><option value="interview">Interview</option><option value="meeting">Meeting</option><option value="coding">Coding</option><option value="general">General</option></select></label><label>Answer style<select value={style} onChange={e => setStyle(e.target.value)}><option value="interview-ready">Interview-ready</option><option value="concise">Concise</option><option value="star">STAR method</option><option value="detailed">Detailed</option><option value="technical">Technical</option></select></label><label className="auto-toggle"><input type="checkbox" checked={autoSuggest} onChange={e => { setAutoSuggest(e.target.checked); autoSuggestRef.current = e.target.checked; }}/> Auto-suggest detected questions</label><button className="secondary" onClick={() => { void createSession(); }}>New session</button></div>
      <div className="audio-device-row"><label>Microphone input<select value={audioDeviceId} onChange={e => setAudioDeviceId(e.target.value)}><option value="">System default</option>{audioDevices.map((device,index)=><option key={device.deviceId || index} value={device.deviceId}>{device.label || "Microphone " + (index+1)}</option>)}</select></label><button className="secondary" onClick={refreshAudioDevices}>Find devices</button></div><div className="capture-row">
        <button className={recording ? "danger" : "secondary"} disabled={busy} onClick={() => recording ? (liveMode ? stopLiveCapture() : stopCapture(true)) : startCapture("microphone")}>{recording ? <Square size={15}/> : <Mic size={15}/>} {recording ? (liveMode ? "Stop live capture" : "Stop & transcribe") : "Microphone"}</button>
        <button className="secondary" disabled={busy || recording} onClick={() => startLiveCapture("microphone")}><AudioLines size={15}/> Live microphone</button><button className="secondary" disabled={busy || recording} onClick={() => startLiveCapture("system")}><AudioLines size={15}/> Live system audio</button>
        <button className="secondary" disabled={busy || recording} onClick={captureScreen}><MonitorUp size={15}/> Analyze screen</button>{continuousScreen ? <button className="danger" onClick={stopContinuousScreen}><MonitorUp size={15}/> Stop screen</button> : <button className="secondary" disabled={busy || recording} onClick={startContinuousScreen}><MonitorUp size={15}/> Continuous screen</button>}
      </div>
      <div className="status"><span className={recording ? "recording-dot" : "status-dot"}/>{status}</div>
      <textarea value={prompt} onChange={e => setPrompt(e.target.value)} placeholder="Ask NOVA, paste an interview question, or describe a technical problem…"/>
      <div className="submit-row"><span className="hint">Your audio and screenshots are processed only after you initiate capture.</span><div className="row-actions"><button className="secondary" disabled={busy || !prompt.trim()} onClick={summarizeMeeting}>Summarize meeting</button><button className="primary" disabled={busy || !prompt.trim()} onClick={ask}><Send size={15}/>{busy ? "Working…" : "Generate answer"}</button></div></div>
    </section>
    {answer && <section className="answer-card"><div className="answer-heading"><h2><Bot size={17}/> NOVA response</h2><button className="icon-button" onClick={copyAnswer} title="Copy response">{copied ? <Check size={16}/> : <Copy size={16}/>}</button></div><div className="answer-text">{answer}</div>{answerSources.length>0&&<div className="status">Sources: {answerSources.map((source:any,index:number)=><span key={source.filename+index}>{source.filename}{source.chunk?" · chunk "+source.chunk:""}{index<answerSources.length-1?" · ":""}</span>)}</div>}{mode==="interview"&&<div className="row-actions"><button className="secondary" disabled={followUpBusy||!sessionId} onClick={generateFollowUps}>{followUpBusy?"Generating…":"Suggest follow-ups"}</button>{followUpQuestions.map((question,index)=><button className="secondary" key={index} onClick={()=>{setPrompt(question);setFollowUpQuestions([]);setStatus("Follow-up loaded. Review and send when ready.");}}>{question}</button>)}</div>}</section>}
    <footer><ShieldCheck size={14}/> Capture indicators remain visible. Stop capture at any time. <span>Windows · {window.helpuDesktop.platform}</span></footer>
  </main>;
}
