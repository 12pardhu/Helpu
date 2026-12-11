import { useEffect, useRef, useState } from "react";
import LandingPage from "./LandingPage";
import {
  Activity, AudioLines, BookOpen, BrainCircuit, Check, ChevronDown, CircleHelp, Users, Share2, MessageSquare,
  ClipboardList, FileText, Headphones, Pin, LayoutDashboard, LogOut, Menu, Mic,
  Monitor, Plus, RefreshCw, Search, Send, Settings, Shield, Sparkles, Trash2,
  Upload, UserRound, WandSparkles, X
} from "lucide-react";

type User = { id:number; email:string; full_name:string; role:string; plan:string };
type Session = { id:number; title:string; session_type:string; created_at:string; message_count?:number };
type DocumentItem = { id:number; filename:string; characters:number; collection_id:number|null };
type CollectionItem = { id:number; name:string; description:string; document_count:number };
type Resume = { id:number; filename:string; extracted:Record<string,unknown> };
type Message = { role:string; content:string };
type MeetingAction = { id:number; task:string; owner:string; due_date:string; status:"pending"|"in_progress"|"completed"; source_quote:string };
type MeetingIntelligence = { session_id:number; transcript:string; executive_summary:string; key_points:string[]; decisions:string[]; risks:string[]; open_questions:string[]; follow_ups:string[]; action_items:MeetingAction[] };
type TeamItem = {id:number;name:string;role:string;member_count:number};
type TeamResource = {id:number;filename?:string;title?:string;session_type?:string;role?:string;owner_user_id?:number};
type Tab = "copilot"|"knowledge"|"resumes"|"history"|"teams"|"analytics"|"settings"|"plans"|"admin";
const API = (import.meta as any).env?.VITE_API_BASE || "/api/v1";
const NAV_TRANSLATIONS:Record<string,Record<string,string>>={
  te:{"Copilot":"కోపైలట్","Knowledge base":"జ్ఞాన భాండారం","Resumes":"రెజ్యూమ్‌లు","Session history":"సెషన్ చరిత్ర","Analytics":"విశ్లేషణలు","Settings":"సెట్టింగ్‌లు","Plans":"ప్లాన్‌లు","Admin":"అడ్మిన్"},
  es:{"Copilot":"Copiloto","Knowledge base":"Base de conocimiento","Resumes":"Currículums","Session history":"Historial de sesiones","Analytics":"Analítica","Settings":"Configuración","Plans":"Planes","Admin":"Administración"}
};
function navLabel(label:string,language:string){return NAV_TRANSLATIONS[language]?.[label]||label;}

// API validation errors can be objects (for example FastAPI's structured
// validation payload). Convert them into readable text before they reach React.
function readableError(value: unknown, fallback = "Something went wrong. Please try again."): string {
  if (typeof value === "string" && value.trim()) return value;
  if (Array.isArray(value)) {
    const parts = value.map(item => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") {
        const entry = item as Record<string, unknown>;
        const message = entry.msg || entry.message || entry.detail;
        const location = Array.isArray(entry.loc) ? entry.loc.filter(Boolean).join(" → ") : "";
        if (typeof message === "string") return location ? location + ": " + message : message;
      }
      return "";
    }).filter(Boolean);
    if (parts.length) return parts.join(" · ");
  }
  if (value && typeof value === "object") {
    const entry = value as Record<string, unknown>;
    for (const key of ["message", "detail", "error", "description"]) {
      const candidate = entry[key];
      if (candidate !== value && candidate != null) {
        const message = readableError(candidate, "");
        if (message) return message;
      }
    }
    try { return JSON.stringify(value); } catch { return fallback; }
  }
  return fallback;
}
let accessToken = localStorage.getItem("helpu_token") || "";
let refreshToken = localStorage.getItem("helpu_refresh") || "";

async function api<T=any>(path:string, init:RequestInit = {}):Promise<T> {
  const headers = new Headers(init.headers || {});
  if (!(init.body instanceof FormData) && init.body && !headers.has("Content-Type")) headers.set("Content-Type","application/json");
  if (accessToken) headers.set("Authorization","Bearer "+accessToken);
  let response = await fetch(API+path,{...init,headers});
  if (response.status===401 && refreshToken && path!=="/auth/refresh") {
    const renewed = await fetch(API+"/auth/refresh",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:refreshToken})});
    if (renewed.ok) {
      const pair = await renewed.json();
      accessToken=pair.access_token; refreshToken=pair.refresh_token;
      localStorage.setItem("helpu_token",accessToken); localStorage.setItem("helpu_refresh",refreshToken);
      headers.set("Authorization","Bearer "+accessToken);
      response=await fetch(API+path,{...init,headers});
    }
  }
  const data = response.status===204 ? null : await response.json().catch(()=>({}));
  if (!response.ok) throw new Error(readableError(data?.detail ?? data?.message, "Request failed ("+response.status+")"));
  return data as T;
}

export default function App() {
  const [user,setUser]=useState<User|null>(null);
  const [tab,setTab]=useState<Tab>("copilot");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [status,setStatus]=useState("");
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const [fullName,setFullName]=useState("");
  const [register,setRegister]=useState(false);
  const [showAuth,setShowAuth]=useState(false);
  const [sessions,setSessions]=useState<Session[]>([]);
  const [sessionId,setSessionId]=useState<number|null>(null);
  const [sessionType,setSessionType]=useState("interview");
  const [sessionSearch,setSessionSearch]=useState("");
  const [sessionFilter,setSessionFilter]=useState("");
  const [messages,setMessages]=useState<Message[]>([]);
  const [meetingInsight,setMeetingInsight]=useState<MeetingIntelligence|null>(null);
  const [meetingTranscript,setMeetingTranscript]=useState("");
  const [prompt,setPrompt]=useState("");
  const [answer,setAnswer]=useState("");
  const [answerSources,setAnswerSources]=useState<any[]>([]);
  const [followUpQuestions,setFollowUpQuestions]=useState<string[]>([]);
  const [followUpBusy,setFollowUpBusy]=useState(false);
  const [mode,setMode]=useState("interview");
  const [style,setStyle]=useState("interview-ready");
  const [documents,setDocuments]=useState<DocumentItem[]>([]);
  const [receivedSharedDocuments,setReceivedSharedDocuments]=useState<any[]>([]);
  const [receivedSharedResumes,setReceivedSharedResumes]=useState<any[]>([]);
  const [receivedSharedSessions,setReceivedSharedSessions]=useState<any[]>([]);
  const [activeSharedDocument,setActiveSharedDocument]=useState<any|null>(null);
  const [sharedResourceViewer,setSharedResourceViewer]=useState<{kind:"resume"|"session";title:string;content:string}|null>(null);
  const [collections,setCollections]=useState<CollectionItem[]>([]);
  const [activeCollectionId,setActiveCollectionId]=useState("");
  const [selectedDocs,setSelectedDocs]=useState<number[]>([]);
  const [resumes,setResumes]=useState<Resume[]>([]);
  const [resumeId,setResumeId]=useState<number|null>(null);
  const [analytics,setAnalytics]=useState<any>(null);
  const [prefs,setPrefs]=useState<any>({theme:"light",language:"en",retention_days:90,save_transcripts:true});
  const [notifications,setNotifications]=useState<any[]>([]);
  const [notificationUnread,setNotificationUnread]=useState(0);
  const [activeAssistant,setActiveAssistant]=useState("");
  const [assistantName,setAssistantName]=useState("");
  const [assistantDescription,setAssistantDescription]=useState("");
  const [assistantInstructions,setAssistantInstructions]=useState("");
  const [providers,setProviders]=useState<any>(null);
  const [workspaces,setWorkspaces]=useState<any[]>([]);
  const [activeWorkspaceId,setActiveWorkspaceId]=useState<number|null>(null);
  const [workspaceManagerOpen,setWorkspaceManagerOpen]=useState(false);
  const [workspaceMembers,setWorkspaceMembers]=useState<any[]>([]);
  const [organizationMembers,setOrganizationMembers]=useState<any[]>([]);
  const [workspaceInvites,setWorkspaceInvites]=useState<any[]>([]);
  const [workspaceAudit,setWorkspaceAudit]=useState<any[]>([]);
  const [workspaceManagerBusy,setWorkspaceManagerBusy]=useState(false);
  const [teams,setTeams]=useState<TeamItem[]>([]);
  const [activeTeamId,setActiveTeamId]=useState<number|null>(null);
  const [useTeamCredits,setUseTeamCredits]=useState(false);
  const [useTeamContext,setUseTeamContext]=useState(false);
  const [teamDocuments,setTeamDocuments]=useState<TeamResource[]>([]);
  const [teamSessions,setTeamSessions]=useState<TeamResource[]>([]);
  const [teamAuditEvents,setTeamAuditEvents]=useState<any[]>([]);
  const [collabSession,setCollabSession]=useState<any>(null);
  const [collabEvents,setCollabEvents]=useState<any[]>([]);
  const [collabDraft,setCollabDraft]=useState("");
  const collabSocket=useRef<WebSocket|null>(null);
  const collabPollTimer=useRef<number|null>(null);
  const [plans,setPlans]=useState<any[]>([]);
  const [subscription,setSubscription]=useState<any>(null);
  const [billingOverview,setBillingOverview]=useState<any>(null);
  const [credits,setCredits]=useState<any>(null);
  const [usageSummary,setUsageSummary]=useState<any>(null);
  const [adminUsers,setAdminUsers]=useState<any[]>([]);
  const [recording,setRecording]=useState(false);
  const [autoAnswer,setAutoAnswer]=useState(true);
  const [screenBusy,setScreenBusy]=useState(false);
  const [continuousScreen,setContinuousScreen]=useState(false);
  const screenStreamRef=useRef<MediaStream|null>(null);
  const screenTimerRef=useRef<number|null>(null);
  const screenFrameBusy=useRef(false);
  const [pinnedAnswer,setPinnedAnswer]=useState(()=>localStorage.getItem("helpu_pinned_answer")||"");
  const [showSetup,setShowSetup]=useState(()=>localStorage.getItem("helpu_setup_dismissed")!=="1");
  const recorder=useRef<MediaRecorder|null>(null);
  const mediaStream=useRef<MediaStream|null>(null);
  const audioParts=useRef<Blob[]>([]);
  const liveSocket=useRef<WebSocket|null>(null);
  const liveTranscript=useRef<string[]>([]);
  const lastLiveQuestion=useRef("");
  const liveAnswerBusy=useRef(false);
  const autoAnswerRef=useRef(true);
  const answerEnd=useRef<HTMLDivElement|null>(null);

  function workspacePath(path:string) { return activeWorkspaceId ? path+(path.includes("?")?"&":"?")+"workspace_id="+activeWorkspaceId : path; }

  async function loadCore() {
    const me=await api<User>("/auth/me"); setUser(me);
    const workspaceRows=await api<any[]>("/workspaces");setWorkspaces(workspaceRows);
    const selected=activeWorkspaceId&&workspaceRows.some(row=>row.id===activeWorkspaceId)?activeWorkspaceId:(workspaceRows[0]?.id??null);
    setActiveWorkspaceId(selected);
    const suffix=selected?"?workspace_id="+selected:"";
    const [sess,docs,res,groups,teamRows]=await Promise.all([
      api<Session[]>("/sessions"+suffix),api<DocumentItem[]>("/documents"+suffix),api<Resume[]>("/resumes"+suffix),api<CollectionItem[]>("/collections"+suffix),api<TeamItem[]>("/teams")
    ]);
    setSessions(sess); setDocuments(docs); setResumes(res); setCollections(groups); setTeams(teamRows);
  }
  async function switchWorkspace(id:number) {
    setActiveWorkspaceId(id);
    const suffix="?workspace_id="+id;
    try {
      const [sess,docs,res,groups]=await Promise.all([api<Session[]>("/sessions"+suffix),api<DocumentItem[]>("/documents"+suffix),api<Resume[]>("/resumes"+suffix),api<CollectionItem[]>("/collections"+suffix)]);
      setSessions(sess);setDocuments(docs);setResumes(res);setCollections(groups);setSessionId(null);setMessages([]);setActiveCollectionId("");setSelectedDocs([]);
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function createWorkspace() {
    const current=workspaces.find(row=>row.id===activeWorkspaceId);if(!current)return;
    const name=window.prompt("Workspace name:");if(!name?.trim())return;
    try {
      const created=await api<any>("/organizations/"+current.organization_id+"/workspaces",{method:"POST",body:JSON.stringify({name:name.trim()})});
      const rows=await api<any[]>("/workspaces");setWorkspaces(rows);await switchWorkspace(created.id);setStatus("Workspace created.");
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function inviteWorkspaceMember() {
    if(!activeWorkspaceId)return;
    const email=window.prompt("Email address to invite:");if(!email?.trim())return;
    const role=window.prompt("Role: admin, member or viewer","member")||"member";
    if(!["admin","member","viewer"].includes(role)){setError("Choose admin, member or viewer.");return;}
    try {
      const invite=await api<any>("/workspaces/"+activeWorkspaceId+"/invites",{method:"POST",body:JSON.stringify({email:email.trim(),role})});
      if(invite.token){await navigator.clipboard?.writeText(invite.token).catch(()=>{});setStatus("Invitation created. Email delivery is not configured; the invitation token was copied when clipboard access was available: "+invite.token);}
      else setStatus("Workspace invitation emailed to "+email.trim()+".");
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function loadWorkspaceManager() {
    if(!activeWorkspaceId)return;
    setWorkspaceManagerBusy(true);
    try {
      const currentWorkspace=workspaces.find((row:any)=>row.id===activeWorkspaceId);
      const [members,invites,audit,orgMembers]=await Promise.all([
        api<any[]>("/workspaces/"+activeWorkspaceId+"/members"),
        api<any[]>("/workspaces/"+activeWorkspaceId+"/invites"),
        api<any[]>("/workspaces/"+activeWorkspaceId+"/audit"),
        currentWorkspace?.organization_id?api<any[]>("/organizations/"+currentWorkspace.organization_id+"/members"):Promise.resolve([])
      ]);
      setWorkspaceMembers(members);setWorkspaceInvites(invites);setWorkspaceAudit(audit);setOrganizationMembers(orgMembers);
    } catch(e:any) { setError(readableError(e?.message??e)); }
    finally { setWorkspaceManagerBusy(false); }
  }
  async function openWorkspaceManager() {
    setWorkspaceManagerOpen(true);
    await loadWorkspaceManager();
  }
  async function updateWorkspaceMember(userId:number,change:{role?:string;status?:string}) {
    if(!activeWorkspaceId)return;
    try {
      await api("/workspaces/"+activeWorkspaceId+"/members/"+userId,{method:"PATCH",body:JSON.stringify(change)});
      setStatus("Workspace member updated.");await loadWorkspaceManager();
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function updateOrganizationMember(userId:number,change:{role?:string;status?:string}) {
    const currentWorkspace=workspaces.find((row:any)=>row.id===activeWorkspaceId);
    if(!currentWorkspace?.organization_id)return;
    try {
      await api("/organizations/"+currentWorkspace.organization_id+"/members/"+userId,{method:"PATCH",body:JSON.stringify(change)});
      setStatus("Organization member updated.");await loadWorkspaceManager();
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function revokeWorkspaceInvite(inviteId:number) {
    if(!activeWorkspaceId)return;
    try {
      await api("/workspaces/"+activeWorkspaceId+"/invites/"+inviteId,{method:"DELETE"});
      setStatus("Invitation revoked.");await loadWorkspaceManager();
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function createOrganization() {
    const name=window.prompt("Organization name:");if(!name?.trim())return;
    try {
      const created=await api<any>("/organizations",{method:"POST",body:JSON.stringify({name:name.trim()})});
      const rows=await api<any[]>("/workspaces");setWorkspaces(rows);
      if(created.default_workspace?.id)await switchWorkspace(created.default_workspace.id);
      setStatus("Organization and default workspace created.");
    } catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function markNotificationRead(notificationId:string) {
    try { await api("/notifications/"+encodeURIComponent(notificationId)+"/read",{method:"POST"}); setNotifications(items=>items.map(item=>item.id===notificationId?{...item,read:true}:item)); setNotificationUnread(count=>Math.max(0,count-1)); }
    catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function markAllNotificationsRead() {
    try { await api("/notifications/read-all",{method:"POST"}); setNotifications(items=>items.map(item=>({...item,read:true}))); setNotificationUnread(0); }
    catch(e:any) { setError(readableError(e?.message??e)); }
  }
  async function loadTab(target:Tab) {
    try {
      if(target==="teams") {
        const rows=await api<TeamItem[]>("/teams");setTeams(rows);
        if(!activeTeamId&&rows.length)setActiveTeamId(rows[0].id);
      }
      if(target==="analytics") setAnalytics(await api("/analytics/overview"));
      if(target==="settings") {
        const [s,p,m,n]=await Promise.all([api("/settings"),api("/ai/providers"),api("/auth/me"),api("/notifications")]);
        setPrefs(s.preferences||{}); setProviders(p); setFullName(m.full_name||""); setNotifications(n.items||[]); setNotificationUnread(n.unread_count||0);
      }
      if(target==="plans") {
        const [p,s,b,c,u]=await Promise.all([api("/subscription/plans"),api("/subscription/status"),api("/billing/overview"),api("/billing/credits"),api("/usage/summary")]);
        setPlans(p.plans||[]); setSubscription(s);setBillingOverview(b);setCredits(c);setUsageSummary(u);
      }
      if(target==="admin") {
        const [a,u]=await Promise.all([api("/admin/overview"),api("/admin/users")]);
        setAnalytics(a); setAdminUsers(u.users||[]);
      }
    } catch(e:any) { setError(readableError(e?.message ?? e)); }
  }
  useEffect(()=>{ if(accessToken) loadCore().catch(()=>{accessToken="";refreshToken="";localStorage.removeItem("helpu_token");localStorage.removeItem("helpu_refresh")}); },[]);
  useEffect(()=>{
    if(!user)return;
    const url=new URL(window.location.href);
    const inviteToken=url.searchParams.get("workspace_invite");
    if(!inviteToken)return;
    api("/workspace-invites/accept",{method:"POST",body:JSON.stringify({token:inviteToken})})
      .then(async()=>{url.searchParams.delete("workspace_invite");window.history.replaceState({}, "", url.pathname+url.search+url.hash);await loadCore();setStatus("Workspace invitation accepted.");})
      .catch((e:any)=>{url.searchParams.delete("workspace_invite");window.history.replaceState({}, "", url.pathname+url.search+url.hash);setError(readableError(e?.message??e));});
  },[user]);
  useEffect(()=>{ if(user) loadTab(tab); },[tab,user]);
  useEffect(()=>{if(user&&tab==="teams"&&activeTeamId)loadTeamWorkspace(activeTeamId);},[activeTeamId,tab,user]);
  useEffect(()=>()=>{collabSocket.current?.close();if(collabPollTimer.current!==null)window.clearInterval(collabPollTimer.current);},[]);
  useEffect(()=>{
    const theme=prefs.theme||"dark";
    const resolved=theme==="system"?(window.matchMedia("(prefers-color-scheme: light)").matches?"light":"dark"):theme;
    document.documentElement.dataset.theme=resolved;
    document.documentElement.lang=prefs.language==="te"?"te":prefs.language==="es"?"es":"en";
  },[prefs.theme,prefs.language]);
  useEffect(()=>{ answerEnd.current?.scrollIntoView({behavior:"smooth",block:"end"}); },[answer,messages]);

  async function authenticate() {
    setBusy(true);setError("");
    try {
      const data=await api("/auth/"+(register?"register":"login"),{method:"POST",body:JSON.stringify(register?{email,full_name:fullName,password}:{email,password})});
      if(data.verification_required){setStatus(data.message);return}
      accessToken=data.access_token;refreshToken=data.refresh_token||"";
      localStorage.setItem("helpu_token",accessToken);localStorage.setItem("helpu_refresh",refreshToken);
      await loadCore();setStatus("Welcome to NOVA.");
    } catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  async function forgotPassword() {
    try {const x=await api("/auth/request-password-reset",{method:"POST",body:JSON.stringify({email})});setStatus(x.message)}catch(e:any){setError(e.message)}
  }
  async function resendVerification() {
    try {const x=await api("/auth/request-verification",{method:"POST",body:JSON.stringify({email})});setStatus(x.message)}catch(e:any){setError(e.message)}
  }
  async function logout() {
    try {if(refreshToken) await fetch(API+"/auth/logout",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:refreshToken})})}catch{}
    accessToken="";refreshToken="";localStorage.removeItem("helpu_token");localStorage.removeItem("helpu_refresh");
    if(liveSocket.current) await stopLiveAudio();
    collabSocket.current?.close();collabSocket.current=null;if(collabPollTimer.current!==null){window.clearInterval(collabPollTimer.current);collabPollTimer.current=null;}
    setCollabSession(null);setCollabEvents([]);
    setUser(null);setSessions([]);setMessages([]);setSessionId(null);setTab("copilot");
  }
  async function refreshSessions() {
    const q=new URLSearchParams();if(activeWorkspaceId)q.set("workspace_id",String(activeWorkspaceId));if(sessionSearch)q.set("q",sessionSearch);if(sessionFilter)q.set("session_type",sessionFilter);
    setSessions(await api("/sessions?"+q.toString()));
  }
  async function createSession(kind=sessionType) {
    const s=await api<Session>("/sessions",{method:"POST",body:JSON.stringify({title:"New "+kind+" session",session_type:kind,workspace_id:activeWorkspaceId})});
    setSessionId(s.id);setSessionType(kind);setMode(kind);setMessages([]);setMeetingInsight(null);setMeetingTranscript("");setSessions(old=>[s,...old]);return s.id;
  }
  async function openSession(id:number) {
    const s=await api<any>("/sessions/"+id);setSessionId(id);setSessionType(s.session_type||"interview");setMode(s.session_type||"interview");setMessages(s.messages||[]);setAnswer("");
    setMeetingInsight(null);setMeetingTranscript("");setFollowUpQuestions([]);setAnswerSources([]);
    if(s.session_type==="meeting") {
      try { const insight=await api<MeetingIntelligence>("/meetings/"+id+"/intelligence");setMeetingInsight(insight);setMeetingTranscript(insight.transcript||""); }
      catch(e:any) { if(!String(e.message).includes("not been analyzed")) setError(e.message); }
    }
    setTab("copilot");
  }
  async function deleteSession(id:number) {
    if(!confirm("Delete this session and its saved transcript?"))return;
    await api("/sessions/"+id,{method:"DELETE"});if(sessionId===id){setSessionId(null);setMessages([])}await refreshSessions();
  }
  async function renameSession(id:number) {
    const title=window.prompt("New session title:");if(!title?.trim())return;
    await api("/sessions/"+id,{method:"PATCH",body:JSON.stringify({title:title.trim()})});await refreshSessions();
  }
  async function shareSession(id:number) {
    try {
      const result=await api<{url:string;expires_at:string}>("/sessions/"+id+"/share",{method:"POST",body:JSON.stringify({expires_hours:168})});
      try { await navigator.clipboard.writeText(result.url); setStatus("Read-only share link copied. It expires in 7 days."); }
      catch { window.prompt("Copy this read-only share link (expires in 7 days):",result.url); }
    } catch(e:any) { setError(e.message); }
  }
  async function loadTeamWorkspace(teamId:number) {
    try {
      const [docs,shared]=await Promise.all([api<TeamResource[]>("/teams/"+teamId+"/documents"),api<TeamResource[]>("/teams/"+teamId+"/sessions")]);
      setTeamDocuments(docs);setTeamSessions(shared);
      const role=teams.find(team=>team.id===teamId)?.role;
      if(role==="owner"||role==="admin") setTeamAuditEvents(await api<any[]>("/teams/"+teamId+"/audit"));
      else setTeamAuditEvents([]);
    } catch(e:any){setError(e.message)}
  }
  async function createTeam() {
    const name=window.prompt("Team or organization name:");if(!name?.trim())return;
    try{const row=await api<TeamItem>("/teams",{method:"POST",body:JSON.stringify({name:name.trim()})});setTeams(await api<TeamItem[]>("/teams"));setActiveTeamId(row.id);setStatus("Team workspace created.");}
    catch(e:any){setError(e.message)}
  }
  async function inviteTeamMember() {
    if(!activeTeamId)return;
    const email=window.prompt("Invite member email:");if(!email?.trim())return;
    const role=window.prompt("Role: member or viewer","member")||"member";
    try {
      const result=await api<any>("/teams/"+activeTeamId+"/invites",{method:"POST",body:JSON.stringify({email:email.trim(),role})});
      try{await navigator.clipboard.writeText(result.token);setStatus("Invite token copied. Email delivery is not configured; share this token with the invited account.");}
      catch{window.prompt("Share this one-time invitation token securely:",result.token);}
    }catch(e:any){setError(e.message)}
  }
  async function acceptTeamInvite() {
    const token=window.prompt("Paste the one-time team invitation token:");if(!token?.trim())return;
    try{const result=await api<any>("/teams/invites/accept",{method:"POST",body:JSON.stringify({token:token.trim()})});setTeams(await api<TeamItem[]>("/teams"));setActiveTeamId(result.team_id);setStatus("Joined team workspace.");}
    catch(e:any){setError(e.message)}
  }
  async function unshareTeamDocument(documentId:number) {
    if(!activeTeamId||!confirm("Remove this document from the team workspace?"))return;
    try{await api("/teams/"+activeTeamId+"/documents/"+documentId+"/share",{method:"DELETE"});await loadTeamWorkspace(activeTeamId);setStatus("Document access revoked.");}
    catch(e:any){setError(e.message)}
  }
  async function unshareTeamSession(sessionId:number) {
    if(!activeTeamId||!confirm("Revoke team access to this session?"))return;
    try{await api("/teams/"+activeTeamId+"/sessions/"+sessionId+"/share",{method:"DELETE"});await loadTeamWorkspace(activeTeamId);if(collabSession?.session_id===sessionId){collabSocket.current?.close();collabSocket.current=null;if(collabPollTimer.current!==null){window.clearInterval(collabPollTimer.current);collabPollTimer.current=null;}setCollabSession(null);setCollabEvents([]);}setStatus("Session sharing revoked.");}
    catch(e:any){setError(e.message)}
  }
  async function shareTeamDocument() {
    if(!activeTeamId)return;
    const raw=window.prompt("Enter the ID of a document from your personal Knowledge base:");if(!raw)return;
    try{await api("/teams/"+activeTeamId+"/documents/"+Number(raw)+"/share",{method:"POST"});await loadTeamWorkspace(activeTeamId);setStatus("Document shared with the team.");}
    catch(e:any){setError(e.message)}
  }
  async function shareTeamSession() {
    if(!activeTeamId)return;
    const raw=window.prompt("Enter the ID of a session from your Session history:");if(!raw)return;
    const role=window.prompt("Team session access: viewer or editor","viewer")||"viewer";
    try{await api("/teams/"+activeTeamId+"/sessions/"+Number(raw)+"/share?role="+encodeURIComponent(role),{method:"POST"});await loadTeamWorkspace(activeTeamId);setStatus("Session shared with the team.");}
    catch(e:any){setError(e.message)}
  }
  async function openTeamCollaboration(teamId:number,sessionId:number) {
    try {
      const [snapshot,events]=await Promise.all([api<any>("/teams/"+teamId+"/sessions/"+sessionId),api<any[]>("/teams/"+teamId+"/sessions/"+sessionId+"/events")]);
      collabSocket.current?.close();if(collabPollTimer.current!==null)window.clearInterval(collabPollTimer.current);setCollabSession({...snapshot,team_id:teamId});setCollabEvents(events);
      const endpoint=new URL(API,window.location.origin);endpoint.pathname=endpoint.pathname.replace(/\/+$/,"")+"/ws/teams/"+teamId+"/sessions/"+sessionId;endpoint.protocol=endpoint.protocol==="https:"?"wss:":"ws:";
      const socket=new WebSocket(endpoint.toString());collabSocket.current=socket;
      socket.onopen=()=>socket.send(JSON.stringify({token:accessToken,after_id:events.length?events[events.length-1].id:0}));
      socket.onmessage=event=>{try{const item=JSON.parse(event.data);if(item.type==="ready"){setStatus("Connected to shared team session.");return;}if(item.id)setCollabEvents(old=>old.some(row=>row.id===item.id)?old:[...old,item]);else if(item.type==="error")setError(item.message);}catch{setError("Unreadable collaboration event.");}};
      socket.onerror=()=>setError("Team collaboration connection failed. Refresh the session to reconnect.");
      socket.onclose=()=>{if(collabSocket.current===socket)collabSocket.current=null;};
      let cursor=events.length?events[events.length-1].id:0;
      collabPollTimer.current=window.setInterval(async()=>{
        try {
          const newer=await api<any[]>("/teams/"+teamId+"/sessions/"+sessionId+"/events?after_id="+cursor);
          if(newer.length){cursor=newer[newer.length-1].id;setCollabEvents(old=>{const known=new Set(old.map(row=>row.id));return [...old,...newer.filter(row=>!known.has(row.id))];});}
        }catch{/* websocket remains available; retry on the next poll */}
      },5000);
    }catch(e:any){setError(e.message)}
  }
  async function useTeamSession(teamId:number,sessionId:number) {
    try {
      const snapshot=await api<any>("/teams/"+teamId+"/sessions/"+sessionId);
      if(snapshot.role!=="editor"){setError("This shared session is read-only. Ask a team owner for editor access.");return;}
      setSessionId(sessionId);setSessionType(snapshot.session_type||"interview");setMode(snapshot.session_type||"interview");setMessages(snapshot.messages||[]);setActiveTeamId(teamId);setUseTeamContext(true);setTab("copilot");setStatus("Shared team session opened in Copilot. Team-shared documents are available as context.");
    }catch(e:any){setError(e.message)}
  }
  async function sendCollaborationMessage() {
    if(!collabSession||!collabDraft.trim())return;
    const content=collabDraft.trim();
    try {
      if(collabSocket.current?.readyState===WebSocket.OPEN)collabSocket.current.send(JSON.stringify({type:"message",content}));
      else {
        const result=await api<any>("/teams/"+collabSession.team_id+"/sessions/"+collabSession.session_id+"/events",{method:"POST",body:JSON.stringify({event_type:"message",content})});
        setCollabEvents(old=>[...old,result]);
      }
      setCollabDraft("");
    }catch(e:any){setError(e.message)}
  }

  async function exportSessions() {
    const data=await api("/export/sessions");
    const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});
    const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="helpu-sessions.json";a.click();URL.revokeObjectURL(url);
  }
  async function streamAnswer(payload:any) {
    setAnswerSources([]);
    const headers=new Headers({"Content-Type":"application/json","Authorization":"Bearer "+accessToken});
    let r=await fetch(API+"/ai/stream",{method:"POST",headers,body:JSON.stringify(payload)});
    if(r.status===401 && refreshToken){
      const pair=await api("/auth/refresh",{method:"POST",body:JSON.stringify({refresh_token:refreshToken})});
      accessToken=pair.access_token;refreshToken=pair.refresh_token;
      localStorage.setItem("helpu_token",accessToken);localStorage.setItem("helpu_refresh",refreshToken);
      headers.set("Authorization","Bearer "+accessToken);
      r=await fetch(API+"/ai/stream",{method:"POST",headers,body:JSON.stringify(payload)});
    }
    if(r.status===422) { const fallback=await api<{answer:string;sources:any[]}>("/ai/ask",{method:"POST",body:JSON.stringify(payload)});setAnswerSources(fallback.sources||[]);return fallback.answer; }
    if(!r.ok||!r.body){const d=await r.json().catch(()=>({}));throw new Error(readableError(d.detail??d.message,"AI stream failed ("+r.status+")"))}
    const reader=r.body.getReader(),decoder=new TextDecoder();let buffer="",full="";
    while(true){
      const part=await reader.read();if(part.done)break;
      buffer+=decoder.decode(part.value,{stream:true});
      const events=buffer.split("\n\n");buffer=events.pop()||"";
      for(const event of events){
        const line=event.split("\n").find(x=>x.startsWith("data:"));if(!line)continue;
        const value=line.slice(5).trim();if(value==="[DONE]")continue;
        const item=JSON.parse(value);if(item.error)throw new Error(readableError(item.error));
        if(item.sources)setAnswerSources(item.sources);
        if(item.delta){full+=item.delta;setAnswer(full)}
      }
    }
    return full;
  }
  async function ask() {
    if(!prompt.trim())return;
    setBusy(true);setAnswer("");setError("");
    try {
      const active=sessionId&&sessionType===mode?sessionId:await createSession(mode);
      const result=await streamAnswer({prompt,mode,style,session_id:active,document_ids:activeCollectionId?[]:selectedDocs,collection_id:activeCollectionId&&activeCollectionId!=="__unassigned__"?Number(activeCollectionId):null,include_unassigned:activeCollectionId==="__unassigned__",team_id:useTeamContext&&activeTeamId?activeTeamId:undefined,resume_id:resumeId,assistant_id:activeAssistant||undefined});
      setAnswer(result||"No response returned.");setPrompt("");setFollowUpQuestions([]);
      if(prefs.save_transcripts!==false) {
        const saved=await api<any>("/sessions/"+active);
        setMessages(saved.messages||[]);
      }
      await refreshSessions();
    } catch(e:any){setError(e.message);setAnswer(e.message)} finally{setBusy(false)}
  }
  async function generateFollowUps() {
    if(!sessionId)return;
    setFollowUpBusy(true);setError("");
    try {
      const result=await api<{questions:string[]}>("/ai/follow-ups",{method:"POST",body:JSON.stringify({
        prompt:"Generate the next interviewer questions from my latest answer.",
        mode:"interview",style,session_id:sessionId
      })});
      setFollowUpQuestions(result.questions||[]);
    } catch(e:any) { setError(e.message); }
    finally { setFollowUpBusy(false); }
  }
  function useFollowUp(question:string) {
    setPrompt(question);
    setFollowUpQuestions([]);
    setStatus("Follow-up loaded. Review it and send when ready.");
  }

  useEffect(()=>{
    const onKeyDown=(event:KeyboardEvent)=>{
      const modifier=event.ctrlKey||event.metaKey;
      if(!modifier)return;
      if(event.key==="Enter"&&tab==="copilot"&&!busy&&prompt.trim()){
        event.preventDefault();void ask();
      }
      if(event.shiftKey&&event.key.toLowerCase()==="n"&&tab==="copilot"&&!busy){
        event.preventDefault();void createSession(mode).catch((e:any)=>setError(readableError(e?.message??e)));
      }
    };
    window.addEventListener("keydown",onKeyDown);
    return ()=>window.removeEventListener("keydown",onKeyDown);
  },[tab,busy,prompt,mode]);
  function pinCurrentAnswer(){
    if(!answer.trim())return;
    setPinnedAnswer(answer);localStorage.setItem("helpu_pinned_answer",answer);
    setStatus("Response pinned for quick reference.");
  }
  function clearPinnedAnswer(){
    setPinnedAnswer("");localStorage.removeItem("helpu_pinned_answer");
  }

  async function exportMeetingMinutes() {
    if(!sessionId){setError("Create or open a meeting session before exporting minutes.");return}
    try {
      const result=await api<{filename:string;markdown:string}>("/meetings/"+sessionId+"/export");
      const blob=new Blob([result.markdown],{type:"text/markdown;charset=utf-8"});
      const url=URL.createObjectURL(blob);
      const link=document.createElement("a");link.href=url;link.download=result.filename;link.click();
      URL.revokeObjectURL(url);
      setStatus("Meeting minutes exported.");
    } catch(e:any){setError(e.message)}
  }

  async function summarizeMeeting(transcriptOverride?:string) {
    const transcript=(transcriptOverride??prompt).trim();
    if(transcript.length<20){setError("Add at least 20 characters of meeting transcript.");return}
    setBusy(true);setAnswer("");setError("");
    try {
      const id=sessionId&&sessionType==="meeting"?sessionId:await createSession("meeting");
      const result=await api<{summary:string;analysis:MeetingIntelligence}>("/meetings/summarize",{method:"POST",body:JSON.stringify({transcript,session_id:id,team_id:useTeamContext&&activeTeamId?activeTeamId:undefined})});
      setMeetingInsight(result.analysis);setMeetingTranscript(transcript);setAnswer("");setPrompt("");await refreshSessions();setStatus("Meeting intelligence saved. Review decisions and track follow-ups below.");
    } catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  async function updateMeetingAction(actionId:number,status:"pending"|"in_progress"|"completed") {
    if(!sessionId)return;
    try {
      const updated=await api<MeetingAction>("/meetings/"+sessionId+"/actions/"+actionId,{method:"PATCH",body:JSON.stringify({status})});
      setMeetingInsight(old=>old?{...old,action_items:old.action_items.map(item=>item.id===actionId?{...item,...updated}:item)}:old);
    } catch(e:any){setError(e.message)}
  }
  async function uploadDocument(file?:File) {
    if(!file)return;setBusy(true);setError("");
    try{const form=new FormData();form.append("file",file);if(activeCollectionId&&activeCollectionId!=="__unassigned__")form.append("collection_id",activeCollectionId);if(activeWorkspaceId)form.append("workspace_id",String(activeWorkspaceId));const result=await api("/documents",{method:"POST",body:form});setStatus(file.name+" uploaded · "+result.chunks+" chunks · "+result.retrieval+" retrieval");const docs=await api<DocumentItem[]>(workspacePath("/documents"));setDocuments(docs);setCollections(await api(workspacePath("/collections")));if(activeCollectionId)setSelectedDocs(docs.filter(d=>activeCollectionId==="__unassigned__"?!d.collection_id:d.collection_id===Number(activeCollectionId)).map(d=>d.id))}
    catch(e:any){setError(e.message)}finally{setBusy(false)}
  }
  async function uploadResume(file?:File) {
    if(!file)return;setBusy(true);
    try{const form=new FormData();form.append("file",file);if(activeWorkspaceId)form.append("workspace_id",String(activeWorkspaceId));await api("/resumes",{method:"POST",body:form});setResumes(await api(workspacePath("/resumes")));setStatus(file.name+" uploaded and analyzed")}
    catch(e:any){setError(e.message)}finally{setBusy(false)}
  }
  async function deleteDocument(id:number) {await api("/documents/"+id,{method:"DELETE"});setDocuments(await api(workspacePath("/documents")));setCollections(await api(workspacePath("/collections")));setSelectedDocs(v=>v.filter(x=>x!==id))}
  async function reindexDocument(id:number) {try{const x=await api("/documents/"+id+"/reindex",{method:"POST"});setStatus("Indexed "+x.chunks_indexed+" chunks")}catch(e:any){setError(e.message)}}
  async function deleteResume(id:number) {await api("/resumes/"+id,{method:"DELETE"});setResumes(await api(workspacePath("/resumes")))}
  function toggleDoc(id:number) {setSelectedDocs(v=>v.includes(id)?v.filter(x=>x!==id):[...v,id])}
  async function shareDocumentWithMember(id:number) {
    if(!activeWorkspaceId){setError("Select a workspace before sharing.");return;}
    const email=window.prompt("Share this document with a member's email address:");
    if(!email?.trim())return;
    try {
      const members=await api<any[]>("/workspaces/"+activeWorkspaceId+"/members");
      const member=members.find(item=>String(item.email||"").toLowerCase()===email.trim().toLowerCase()&&item.status==="active");
      if(!member){setError("No active member with that email was found in this workspace.");return;}
      await api("/documents/"+id+"/shares",{method:"POST",body:JSON.stringify({recipient_user_id:member.user_id,permission:"viewer"})});
      setStatus("Document shared with "+member.email+" as read-only.");
    } catch(e:any){setError(e.message)}
  }
  async function manageDocumentShares(id:number) {
    try {
      const grants=await api<any[]>("/documents/"+id+"/shares");
      if(!grants.length){setStatus("This document has no active direct shares.");return;}
      const selected=window.prompt("Active share recipient user IDs: "+grants.map(g=>g.recipient_user_id+" (grant #"+g.id+")").join(", ")+"\nEnter a grant ID to revoke, or Cancel to keep access:");
      if(!selected)return;
      const grant=grants.find(g=>String(g.id)===selected.trim());
      if(!grant){setError("That active share grant was not found.");return;}
      if(!confirm("Revoke this recipient's access to the document?"))return;
      await api("/documents/"+id+"/shares/"+grant.id,{method:"DELETE"});
      setStatus("Document access revoked immediately.");
    } catch(e:any){setError(e.message)}
  }
  async function shareResumeWithMember(id:number) {
    if(!activeWorkspaceId){setError("Select a workspace before sharing.");return;}
    const email=window.prompt("Share this resume with a workspace member's email:");
    if(!email?.trim())return;
    try{const members=await api<any[]>("/workspaces/"+activeWorkspaceId+"/members");const member=members.find(item=>String(item.email||"").toLowerCase()===email.trim().toLowerCase()&&item.status==="active");if(!member){setError("No active member with that email was found in this workspace.");return;}await api("/resumes/"+id+"/shares",{method:"POST",body:JSON.stringify({recipient_user_id:member.user_id,permission:"viewer"})});setStatus("Resume shared read-only with "+member.email+".");}catch(e:any){setError(e.message)}
  }
  async function manageResumeShares(id:number) {
    try{const grants=await api<any[]>("/resumes/"+id+"/shares");if(!grants.length){setStatus("No active resume shares.");return;}const selected=window.prompt("Active grant IDs: "+grants.map(g=>g.id+" → user #"+g.recipient_user_id).join(", ")+"\nEnter a grant ID to revoke:");if(!selected)return;const grant=grants.find(g=>String(g.id)===selected.trim());if(!grant){setError("Active share grant not found.");return;}if(!confirm("Revoke this resume share?"))return;await api("/resumes/"+id+"/shares/"+grant.id,{method:"DELETE"});setStatus("Resume access revoked.");}catch(e:any){setError(e.message)}
  }
  async function shareSessionWithMember(id:number) {
    if(!activeWorkspaceId){setError("Select a workspace before sharing.");return;}
    const email=window.prompt("Share this session with a workspace member's email:");
    if(!email?.trim())return;
    try{const members=await api<any[]>("/workspaces/"+activeWorkspaceId+"/members");const member=members.find(item=>String(item.email||"").toLowerCase()===email.trim().toLowerCase()&&item.status==="active");if(!member){setError("No active member with that email was found in this workspace.");return;}await api("/sessions/"+id+"/member-shares",{method:"POST",body:JSON.stringify({recipient_user_id:member.user_id,permission:"viewer"})});setStatus("Session shared read-only with "+member.email+".");}catch(e:any){setError(e.message)}
  }
  async function manageSessionMemberShares(id:number) {
    try{const grants=await api<any[]>("/sessions/"+id+"/member-shares");if(!grants.length){setStatus("No active session member shares.");return;}const selected=window.prompt("Active grant IDs: "+grants.map(g=>g.id+" → user #"+g.recipient_user_id).join(", ")+"\nEnter a grant ID to revoke:");if(!selected)return;const grant=grants.find(g=>String(g.id)===selected.trim());if(!grant){setError("Active share grant not found.");return;}if(!confirm("Revoke this session share?"))return;await api("/sessions/"+id+"/member-shares/"+grant.id,{method:"DELETE"});setStatus("Session access revoked.");}catch(e:any){setError(e.message)}
  }
  async function refreshSharedResumes(){try{const rows=await api<any[]>("/shared/resumes");setReceivedSharedResumes(rows);setStatus(rows.length+" shared resumes found.");}catch(e:any){setError(e.message)}}
  async function refreshSharedSessions(){try{const rows=await api<any[]>("/shared/sessions");setReceivedSharedSessions(rows);setStatus(rows.length+" shared sessions found.");}catch(e:any){setError(e.message)}}
  async function openSharedResume(id:number){
    try{
      const item=await api<any>("/shared/resumes/"+id);
      setSharedResourceViewer({kind:"resume",title:item.filename||"Shared resume",content:item.content||"No resume text is available."});
    }catch(e:any){setError(e.message)}
  }
  async function openSharedSession(id:number){
    try{
      const item=await api<any>("/shared/sessions/"+id);
      const transcript=(item.messages||[]).map((m:any)=>String(m.role||"message").toUpperCase()+"\n"+String(m.content||"")).join("\n\n");
      setSharedResourceViewer({kind:"session",title:item.title||"Shared session",content:transcript||"This session has no messages."});
    }catch(e:any){setError(e.message)}
  }
  async function loadReceivedSharedDocuments() {
    try{setReceivedSharedDocuments(await api<any[]>("/shared/documents"));setStatus("Shared documents refreshed.");}
    catch(e:any){setError(e.message)}
  }
  async function openReceivedSharedDocument(id:number) {
    try{setActiveSharedDocument(await api<any>("/shared/documents/"+id));}
    catch(e:any){setError(e.message)}
  }

  async function createCollection(){const name=window.prompt("Collection name:");if(!name?.trim())return;try{const created=await api<CollectionItem>("/collections",{method:"POST",body:JSON.stringify({name:name.trim(),workspace_id:activeWorkspaceId})});setCollections(await api(workspacePath("/collections")));chooseCollection(String(created.id));setStatus("Knowledge collection created.")}catch(e:any){setError(e.message)}}
  async function renameCollection(id:number,currentName:string){const name=window.prompt("Rename collection:",currentName);if(!name?.trim())return;try{await api("/collections/"+id,{method:"PATCH",body:JSON.stringify({name:name.trim()})});setCollections(await api(workspacePath("/collections")));setStatus("Collection renamed.")}catch(e:any){setError(e.message)}}
  async function deleteCollection(id:number){if(!window.confirm("Delete this collection? Its documents will remain in your knowledge library."))return;try{await api("/collections/"+id,{method:"DELETE"});setCollections(await api(workspacePath("/collections")));setDocuments(await api(workspacePath("/documents")));if(activeCollectionId===String(id)){setActiveCollectionId("");setSelectedDocs([])}setStatus("Collection deleted. Documents were kept in your library.")}catch(e:any){setError(e.message)}}
  async function moveDocument(id:number,value:string){try{await api("/documents/"+id,{method:"PATCH",body:JSON.stringify({collection_id:value||null})});const docs=await api<DocumentItem[]>(workspacePath("/documents"));setDocuments(docs);setCollections(await api(workspacePath("/collections")));if(activeCollectionId)setSelectedDocs(docs.filter(d=>activeCollectionId==="__unassigned__"?!d.collection_id:d.collection_id===Number(activeCollectionId)).map(d=>d.id))}catch(e:any){setError(e.message)}}
  function chooseCollection(value:string){setActiveCollectionId(value);setSelectedDocs(value==="__unassigned__"?documents.filter(d=>!d.collection_id).map(d=>d.id):value?documents.filter(d=>d.collection_id===Number(value)).map(d=>d.id):[])}
  async function startAudio(system=false) {
    try{
      const stream=system?await navigator.mediaDevices.getDisplayMedia({video:true,audio:true}):await navigator.mediaDevices.getUserMedia({audio:true});
      if(!stream.getAudioTracks().length){stream.getTracks().forEach(t=>t.stop());throw new Error("No audio track was shared.")}
      mediaStream.current=stream;audioParts.current=[];
      const audioOnly=new MediaStream(stream.getAudioTracks());const mr=new MediaRecorder(audioOnly);recorder.current=mr;
      mr.ondataavailable=e=>{if(e.data.size)audioParts.current.push(e.data)};
      mr.start(2500);setRecording(true);setStatus("Audio capture active. Stop when finished.");
    }catch(e:any){setError(e.message)}
  }
  async function stopAudio() {
    const mr=recorder.current;if(!mr||mr.state!=="recording")return;
    await new Promise<void>(resolve=>{mr.onstop=async()=>{
      mediaStream.current?.getTracks().forEach(t=>t.stop());mediaStream.current=null;setRecording(false);
      try{const blob=new Blob(audioParts.current,{type:mr.mimeType||"audio/webm"});const form=new FormData();form.append("file",blob,"meeting.webm");const x=await api("/transcription/transcribe",{method:"POST",body:form});setPrompt(p=>[p,x.text].filter(Boolean).join("\n"));setStatus("Audio transcribed.");}catch(e:any){setError(e.message)}resolve();
    };mr.stop()});
  }
  async function startLiveAudio(system=false) {
    if(liveSocket.current) return;
    try {
      const source=system
        ? await navigator.mediaDevices.getDisplayMedia({video:true,audio:true})
        : await navigator.mediaDevices.getUserMedia({audio:true});
      if(!source.getAudioTracks().length) {
        source.getTracks().forEach(t=>t.stop());
        throw new Error("No audio track was shared. Choose a tab/window with audio or use your microphone.");
      }
      const endpoint=new URL(API,window.location.origin);
      endpoint.pathname=endpoint.pathname.replace(/\/+$/,"")+"/ws/transcription";
      endpoint.protocol=endpoint.protocol==="https:"?"wss:":"ws:";
      const socket=new WebSocket(endpoint.toString());
      liveSocket.current=socket;
      mediaStream.current=source;
      liveTranscript.current=[];
      lastLiveQuestion.current="";
      const audioOnly=new MediaStream(source.getAudioTracks());
      const media=new MediaRecorder(audioOnly);
      recorder.current=media;
      media.ondataavailable=async event=>{
        if(event.data.size&&socket.readyState===WebSocket.OPEN) {
          try { socket.send(await event.data.arrayBuffer()); }
          catch { setError("Could not send an audio segment. Check your connection."); }
        }
      };
      socket.onopen=()=>socket.send(JSON.stringify({token:accessToken,team_id:useTeamCredits&&activeTeamId?activeTeamId:undefined}));
      socket.onmessage=event=>{
        try {
          const item=JSON.parse(event.data);
          if(item.type==="ready") {
            media.start(2500);
            setRecording(true);
            setStatus("Live transcription is active. NOVA is listening only while capture is on.");
          } else if(item.type==="transcript"&&item.text) {
            liveTranscript.current=[...liveTranscript.current,item.text].slice(-12);
            setPrompt(current=>[current,item.text].filter(Boolean).join("\n"));
            const detection=item.question_detection||{};
            setStatus(detection.is_question
              ? "Question detected · "+(detection.kind||"general")
              : "Live transcript updated.");
            const normalized=item.text.trim().toLowerCase();
            if(detection.is_question&&autoAnswerRef.current&&!liveAnswerBusy.current&&normalized!==lastLiveQuestion.current) {
              lastLiveQuestion.current=normalized;
              liveAnswerBusy.current=true;
              setBusy(true);
              void (async()=>{
                try {
                  const activeId=sessionId??await createSession(mode);
                  const context=liveTranscript.current.slice(-6).join("\n");
                  await streamAnswer({
                    prompt:"Answer this detected interviewer question using the recent conversation context. Answer only the question and do not invent personal experience.\nQuestion: "+item.text+"\nRecent conversation:\n"+context,
                    mode,style,session_id:activeId,document_ids:activeCollectionId?[]:selectedDocs,collection_id:activeCollectionId&&activeCollectionId!=="__unassigned__"?Number(activeCollectionId):null,include_unassigned:activeCollectionId==="__unassigned__",team_id:useTeamContext&&activeTeamId?activeTeamId:undefined,resume_id:resumeId,assistant_id:activeAssistant||undefined
                  });
                  setStatus("Interview answer ready · continue when the next question is asked.");
                  await refreshSessions();
                } catch(error:any) {
                  setError("Automatic answer: "+readableError(error?.message??error));
                } finally { liveAnswerBusy.current=false; setBusy(false); }
              })();
            }
          } else if(item.type==="error") {
            setError(item.message||"Live transcription failed.");
          }
        } catch { setError("NOVA received an unreadable transcription event."); }
      };
      socket.onerror=()=>setError("Live transcription connection failed. Check the speech provider configuration.");
      socket.onclose=()=>{
        source.getTracks().forEach(t=>t.stop());
        if(liveSocket.current===socket) liveSocket.current=null;
        if(recorder.current===media) recorder.current=null;
        mediaStream.current=null;
        setRecording(false);
      };
    } catch(error:any) {
      setError(readableError(error?.message??error));
      liveSocket.current?.close();
      liveSocket.current=null;
      mediaStream.current?.getTracks().forEach(t=>t.stop());
      mediaStream.current=null;
    }
  }
  async function stopLiveAudio() {
    const socket=liveSocket.current;
    const media=recorder.current;
    if(media&&media.state==="recording") {
      await new Promise<void>(resolve=>{
        media.onstop=()=>{
          if(socket?.readyState===WebSocket.OPEN) socket.send(JSON.stringify({type:"stop"}));
          socket?.close();
          resolve();
        };
        media.stop();
      });
    } else {
      if(socket?.readyState===WebSocket.OPEN) socket.send(JSON.stringify({type:"stop"}));
      socket?.close();
    }
    mediaStream.current?.getTracks().forEach(t=>t.stop());
    mediaStream.current=null;
    recorder.current=null;
    liveSocket.current=null;
    setRecording(false);
    setStatus("Live capture stopped. Your transcript remains in the question box.");
  }

  async function analyzeScreen() {
    setScreenBusy(true);setError("");
    try{
      const stream=await navigator.mediaDevices.getDisplayMedia({video:true});
      const video=document.createElement("video");video.srcObject=stream;await video.play();
      const canvas=document.createElement("canvas");canvas.width=video.videoWidth;canvas.height=video.videoHeight;
      canvas.getContext("2d")?.drawImage(video,0,0);stream.getTracks().forEach(t=>t.stop());
      const blob=await new Promise<Blob>((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(new Error("Could not capture screenshot")),"image/png"));
      const form=new FormData();form.append("file",blob,"screen.png");form.append("question",prompt||"Extract visible text and explain the screen.");if(sessionId)form.append("session_id",String(sessionId));if(useTeamContext&&activeTeamId)form.append("team_id",String(activeTeamId));
      const result=await api("/screen/analyze",{method:"POST",body:form});setAnswer(result.analysis);setStatus("Screenshot analyzed.");
    }catch(e:any){setError(e.message)}finally{setScreenBusy(false)}
  }
  async function stopContinuousScreen() {
    if(screenTimerRef.current!==null){window.clearInterval(screenTimerRef.current);screenTimerRef.current=null;}
    const active=screenStreamRef.current;screenStreamRef.current=null;
    active?.getTracks().forEach(track=>track.stop());
    setContinuousScreen(false);
    setStatus("Continuous screen understanding stopped. No more frames will be sent.");
  }
  async function startContinuousScreen() {
    if(continuousScreen||screenStreamRef.current)return;
    let active:MediaStream|null=null;
    try {
      active=await navigator.mediaDevices.getDisplayMedia({video:{frameRate:{ideal:2,max:5}},audio:false});
      const track=active.getVideoTracks()[0];
      if(!track)throw new Error("The selected screen/window did not provide a video track.");
      const video=document.createElement("video");video.muted=true;video.playsInline=true;video.srcObject=active;
      await video.play();
      screenStreamRef.current=active;
      track.addEventListener("ended",()=>{if(screenStreamRef.current===active)void stopContinuousScreen();},{once:true});
      setContinuousScreen(true);
      setStatus("Continuous screen understanding is ON. NOVA sends a reduced screenshot every 8 seconds while this visible session is active.");
      const captureFrame=async()=>{
        if(screenFrameBusy.current||screenStreamRef.current!==active||video.readyState<2)return;
        screenFrameBusy.current=true;
        try {
          const scale=Math.min(1,1280/Math.max(video.videoWidth,video.videoHeight));
          const canvas=document.createElement("canvas");canvas.width=Math.max(1,Math.round(video.videoWidth*scale));canvas.height=Math.max(1,Math.round(video.videoHeight*scale));
          canvas.getContext("2d")?.drawImage(video,0,0,canvas.width,canvas.height);
          const blob=await new Promise<Blob>((resolve,reject)=>canvas.toBlob(value=>value?resolve(value):reject(new Error("Could not capture a screen frame.")),"image/jpeg",0.62));
          const form=new FormData();form.append("file",blob,"screen-frame.jpg");form.append("question","Review this newly selected screen frame. Identify visible changes, active questions, errors, or code relevant to the current Copilot session. Report only what is visible.");form.append("continuous","true");if(sessionId)form.append("session_id",String(sessionId));if(useTeamContext&&activeTeamId)form.append("team_id",String(activeTeamId));
          const result=await api("/screen/analyze",{method:"POST",body:form});
          if(screenStreamRef.current===active){setAnswer(result.analysis);setStatus("Continuous screen updated · next frame in 8 seconds. Select Stop screen to end sharing.");}
        } catch(error:any) {
          if(screenStreamRef.current===active){setError("Continuous screen: "+readableError(error?.message??error));void stopContinuousScreen();}
        } finally {screenFrameBusy.current=false;}
      };
      await captureFrame();
      if(screenStreamRef.current===active)screenTimerRef.current=window.setInterval(()=>{void captureFrame();},8000);
    } catch(error:any) {
      active?.getTracks().forEach(track=>track.stop());
      screenStreamRef.current=null;setContinuousScreen(false);setError(readableError(error?.message??error));
    }
  }
  function addCustomAssistant() {
    const name=assistantName.trim(),instructions=assistantInstructions.trim();
    if(!name||!instructions){setError("Add an assistant name and instructions first.");return}
    const profiles=Array.isArray(prefs.custom_assistants)?prefs.custom_assistants:[];
    if(profiles.length>=10){setError("You can create up to 10 custom assistants.");return}
    const profile={id:crypto.randomUUID(),name,description:assistantDescription.trim(),instructions};
    setPrefs({...prefs,custom_assistants:[...profiles,profile]});
    setActiveAssistant(profile.id);setAssistantName("");setAssistantDescription("");setAssistantInstructions("");
    setStatus("Custom assistant added. Save preferences to keep it.");
  }
  function removeCustomAssistant(id:string) {
    setPrefs({...prefs,custom_assistants:(prefs.custom_assistants||[]).filter((item:any)=>item.id!==id)});
    if(activeAssistant===id)setActiveAssistant("");
  }
  async function saveSettings() {
    try{await api("/settings",{method:"PUT",body:JSON.stringify({preferences:prefs})});setStatus("Preferences saved.")}catch(e:any){setError(e.message)}
  }
  async function saveProfile() {
    try{const x=await api("/auth/me",{method:"PATCH",body:JSON.stringify({full_name:fullName})});setUser(x.user);setStatus("Profile updated.")}catch(e:any){setError(e.message)}
  }
  async function changePassword() {
    const current=(document.getElementById("currentPassword") as HTMLInputElement)?.value;
    const next=(document.getElementById("newPassword") as HTMLInputElement)?.value;
    try{await api("/auth/change-password",{method:"POST",body:JSON.stringify({current_password:current,new_password:next})});setStatus("Password changed. Please sign in again.");await logout()}catch(e:any){setError(e.message)}
  }
  async function deleteAccount() {
    const p=window.prompt("Enter your password to permanently delete your NOVA account.");if(!p||!confirm("Permanently delete your account and stored content?"))return;
    try{await api("/auth/me",{method:"DELETE",body:JSON.stringify({password:p})});await logout()}catch(e:any){setError(e.message)}
  }
  async function updatePlan(id:number) {
    const el=document.getElementById("plan-"+id) as HTMLSelectElement;
    try{await api("/admin/users/"+id+"/plan",{method:"PATCH",body:JSON.stringify({plan:el.value})});setAdminUsers((await api("/admin/users")).users)}catch(e:any){setError(e.message)}
  }

  if(!user&&!showAuth) return <LandingPage onGetStarted={()=>{setRegister(true);setShowAuth(true)}} onSignIn={()=>{setRegister(false);setShowAuth(true)}} />;

  if(!user) return <div className="auth-screen">
    <div className="auth-card">
      <div className="brand-mark"><BrainCircuit size={25}/></div>
      <div className="eyebrow">YOUR AI WORK COPILOT</div><h1>NOVA</h1>
      <p className="muted">One intelligent workspace for interviews, meetings and technical work.</p>
      <div className="auth-fields">
        {register&&<input value={fullName} onChange={e=>setFullName(e.target.value)} placeholder="Full name"/>}
        <input value={email} onChange={e=>setEmail(e.target.value)} type="email" placeholder="Email address"/>
        <input value={password} onChange={e=>setPassword(e.target.value)} type="password" placeholder="Password (10+ characters)" onKeyDown={e=>e.key==="Enter"&&authenticate()}/>
        <button className="primary full" disabled={busy||!email||!password||(register&&!fullName)} onClick={authenticate}>{busy?"Please wait…":register?"Create account":"Sign in"}</button>
      </div>
      <div className="auth-actions"><button onClick={()=>{setShowAuth(false);setRegister(false)}}>Back to NOVA home</button><button onClick={()=>setRegister(!register)}>{register?"Already have an account? Sign in":"Create an account"}</button><button onClick={forgotPassword}>Forgot password?</button><button onClick={resendVerification}>Resend verification</button></div>
      {error&&<div className="alert error">{error}</div>}{status&&<div className="alert success">{status}</div>}
      <div className="auth-foot">Free beta · No payment details required</div>
    </div>
  </div>;

  const nav:{id:Tab;label:string;icon:any}[]=[
    {id:"copilot",label:"Copilot",icon:Sparkles},{id:"knowledge",label:"Knowledge base",icon:BookOpen},
    {id:"resumes",label:"Resumes",icon:FileText},{id:"history",label:"Session history",icon:ClipboardList},
    {id:"teams",label:"Teams & collaboration",icon:Users},{id:"analytics",label:"Analytics",icon:Activity},{id:"settings",label:"Settings",icon:Settings},
    {id:"plans",label:"Plans",icon:Shield}
  ];
  if(user.role==="admin"||user.role==="super_admin")nav.push({id:"admin",label:"Admin",icon:Shield});

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><BrainCircuit size={22}/></div><div><b>NOVA</b><small>AI WORK COPILOT</small></div></div>
      <div className="workspace-label">WORKSPACE</div>
      <nav>{nav.map(n=><button key={n.id} className={tab===n.id?"active":""} onClick={()=>setTab(n.id)}><n.icon size={17}/>{navLabel(n.label,prefs.language||"en")}{n.id==="settings"&&notificationUnread>0&&<span className="nav-count">{notificationUnread>99?"99+":notificationUnread}</span>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="user-mini"><div className="avatar">{user.full_name?.slice(0,1)||"U"}</div><div><b>{user.full_name||user.email}</b><small>{user.plan?.toUpperCase()} PLAN</small></div></div><button className="logout" onClick={logout}><LogOut size={16}/> Sign out</button></div>
    </aside>
    <main className="main">
      <header className="topbar"><div><div className="eyebrow">NOVA WORKSPACE</div><h2>{navLabel(nav.find(n=>n.id===tab)?.label||"Copilot",prefs.language||"en")}</h2></div><div className="top-actions"><select aria-label="Active workspace" value={activeWorkspaceId||""} onChange={e=>{if(e.target.value)switchWorkspace(Number(e.target.value))}}>{workspaces.map((workspace:any)=><option key={workspace.id} value={workspace.id}>{workspace.name}</option>)}</select><button className="secondary" onClick={createWorkspace}>New workspace</button><button className="secondary" onClick={openWorkspaceManager}><Users size={15}/> Manage workspace</button><button className="secondary" onClick={inviteWorkspaceMember}>Invite member</button><button className="secondary" onClick={createOrganization}>New organization</button><span className="plan-pill">{user.plan?.toUpperCase()} BETA</span><div className="avatar">{user.full_name?.slice(0,1)||"U"}</div></div></header>
      {error&&<div className="alert error">{error}<button onClick={()=>setError("")}><X size={14}/></button></div>}
      {status&&<div className="alert success">{status}<button onClick={()=>setStatus("")}><X size={14}/></button></div>}

      {workspaceManagerOpen&&<div className="nova-modal-backdrop" role="presentation" onClick={()=>setWorkspaceManagerOpen(false)}>
        <section className="nova-modal workspace-manager-modal" role="dialog" aria-modal="true" aria-labelledby="workspace-manager-title" onClick={event=>event.stopPropagation()}>
          <div className="nova-modal-head"><div><span className="eyebrow">WORKSPACE GOVERNANCE</span><h3 id="workspace-manager-title">{workspaces.find((w:any)=>w.id===activeWorkspaceId)?.name||"Workspace"} · Members & access</h3><p className="muted">Manage active membership, roles, pending invitations and recent audit activity.</p></div><button className="icon-btn" aria-label="Close workspace manager" onClick={()=>setWorkspaceManagerOpen(false)}><X size={18}/></button></div>
          <div className="workspace-manager-toolbar"><button className="primary" onClick={inviteWorkspaceMember}>Invite member</button><button className="secondary" onClick={loadWorkspaceManager} disabled={workspaceManagerBusy}><RefreshCw size={14}/> Refresh</button></div>
          <div className="workspace-manager-section"><div className="panel-head"><div><h4>Organization members</h4><p className="muted">{organizationMembers.length} organization memberships · suspending a member revokes access to all organization workspaces</p></div></div>
            <div className="resource-list">{organizationMembers.map((member:any)=><div className="resource-row workspace-member-row" key={member.user_id}>
              <div className="resource-meta"><b>{member.name||member.email}</b><small>{member.email} · {member.status}</small></div>
              <div className="workspace-member-actions"><select aria-label={"Organization role for "+member.email} value={member.role} disabled={member.role==="owner"||member.status!=="active"} onChange={e=>updateOrganizationMember(member.user_id,{role:e.target.value})}><option value="admin" disabled={workspaces.find((w:any)=>w.id===activeWorkspaceId)?.role!=="owner"&&member.role!=="admin"}>Admin</option><option value="member">Member</option><option value="owner">Owner</option></select>
                {member.role!=="owner"&&<button className="text-btn" onClick={()=>updateOrganizationMember(member.user_id,{status:member.status==="active"?"suspended":"active"})}>{member.status==="active"?"Suspend org access":"Reactivate org access"}</button>}
              </div>
            </div>)}{!organizationMembers.length&&<p className="muted">No organization members found.</p>}</div>
          </div>
          <div className="workspace-manager-section"><div className="panel-head"><div><h4>Members</h4><p className="muted">{workspaceMembers.length} workspace memberships</p></div></div>
            <div className="resource-list">{workspaceMembers.map((member:any)=><div className="resource-row workspace-member-row" key={member.user_id}>
              <div className="resource-meta"><b>{member.name||member.email}</b><small>{member.email} · #{member.user_id} · {member.status}</small></div>
              <div className="workspace-member-actions"><select aria-label={"Role for "+member.email} value={member.role} disabled={member.role==="owner"||member.status!=="active"} onChange={e=>updateWorkspaceMember(member.user_id,{role:e.target.value})}><option value="admin" disabled={workspaces.find((w:any)=>w.id===activeWorkspaceId)?.role!=="owner"&&member.role!=="admin"}>Admin</option><option value="member">Member</option><option value="viewer">Viewer</option><option value="owner">Owner</option></select>
                {member.role!=="owner"&&<button className="text-btn" onClick={()=>updateWorkspaceMember(member.user_id,{status:member.status==="active"?"suspended":"active"})}>{member.status==="active"?"Suspend":"Reactivate"}</button>}
              </div>
            </div>)}{!workspaceMembers.length&&<p className="muted">No members found.</p>}</div>
          </div>
          <div className="workspace-manager-section"><div className="panel-head"><div><h4>Pending invitations</h4><p className="muted">{workspaceInvites.length} awaiting acceptance</p></div></div>
            <div className="resource-list">{workspaceInvites.map((invite:any)=><div className="resource-row" key={invite.id}><div className="resource-meta"><b>{invite.email}</b><small>{invite.role} · Expires {new Date(invite.expires_at).toLocaleDateString()}</small></div><button className="text-btn danger-text" onClick={()=>revokeWorkspaceInvite(invite.id)}>Revoke</button></div>)}{!workspaceInvites.length&&<p className="muted">No pending invitations.</p>}</div>
          </div>
          <div className="workspace-manager-section"><div className="panel-head"><div><h4>Recent audit activity</h4><p className="muted">Latest workspace governance events</p></div></div>
            <div className="resource-list">{workspaceAudit.slice(0,8).map((event:any)=><div className="resource-row" key={event.id}><div className="resource-meta"><b>{String(event.action||"").replace(/\./g," ")}</b><small>{event.resource_type||"workspace"}{event.resource_id?" · #"+event.resource_id:""} · Actor #{event.actor_user_id||"—"}</small></div><small>{new Date(event.created_at).toLocaleString()}</small></div>)}{!workspaceAudit.length&&<p className="muted">No audit events recorded yet.</p>}</div>
          </div>
          <div className="nova-modal-actions"><span className="muted">Owner accounts cannot be demoted or suspended here.</span><button className="primary" onClick={()=>setWorkspaceManagerOpen(false)}>Done</button></div>
        </section>
      </div>}
      {tab==="copilot"&&showSetup&&<section className="panel setup-panel">
        <div className="setup-copy"><span className="eyebrow">YOUR FIRST 3 STEPS</span><h3>Make NOVA ready for your next interview</h3><p>Add your background and role details so answers can be grounded in your own experience.</p></div>
        <div className="setup-steps">
          <button className={resumes.length?"setup-step complete":"setup-step"} onClick={()=>setTab("resumes")}><span className="setup-number">{resumes.length?<Check size={15}/>: "01"}</span><span><b>Add your resume</b><small>{resumes.length?"Resume added":"Upload your latest resume"}</small></span><span className="setup-action">{resumes.length?"Done":"Add"}</span></button>
          <button className={documents.length?"setup-step complete":"setup-step"} onClick={()=>setTab("knowledge")}><span className="setup-number">{documents.length?<Check size={15}/>: "02"}</span><span><b>Add job description or notes</b><small>{documents.length?"Knowledge added":"Upload a JD or preparation notes"}</small></span><span className="setup-action">{documents.length?"Done":"Add"}</span></button>
          <button className={sessions.length?"setup-step complete":"setup-step"} onClick={()=>{setTab("copilot");setPrompt("Help me prepare for my next interview using my resume and job description. Start by asking me one question.");}}><span className="setup-number">{sessions.length?<Check size={15}/>: "03"}</span><span><b>Start your first copilot session</b><small>{sessions.length?"Session started":"Practice with a guided prompt"}</small></span><span className="setup-action">{sessions.length?"Done":"Start"}</span></button>
        </div>
        <button className="setup-dismiss" onClick={()=>{setShowSetup(false);localStorage.setItem("helpu_setup_dismissed","1");}}>Dismiss</button>
      </section>}
      {tab==="copilot"&&<div className="copilot-grid interview-room">
        <section className="panel chat-panel">
          <div className="panel-head"><div><span className="eyebrow">{mode==="meeting"?"MEETING INTELLIGENCE":"LIVE INTERVIEW COACH"}</span><h3>{mode==="meeting"?"Meeting workspace":"Interview answer desk"}</h3></div><button className="icon-btn" onClick={()=>createSession(mode)} title="New session"><Plus size={17}/></button></div>
          <div className="controls-row"><label>Knowledge collection<select value={activeCollectionId} onChange={e=>chooseCollection(e.target.value)}><option value="">No collection selected</option><option value="__unassigned__">Unassigned documents</option>{collections.map(group=><option key={group.id} value={group.id}>{group.name} ({group.document_count})</option>)}</select></label>
            <label>Mode<select value={mode} onChange={e=>setMode(e.target.value)}><option value="interview">Interview copilot</option><option value="meeting">Meeting copilot</option><option value="coding">Coding assistant</option><option value="document">Document assistant</option><option value="general">General assistant</option></select></label>
            <label>Delivery style<select value={style} onChange={e=>setStyle(e.target.value)}><option value="interview-ready">Interview-ready</option><option value="concise">Concise</option><option value="star">STAR method</option><option value="detailed">Detailed</option><option value="step-by-step">Step by step</option><option value="technical">Technical deep dive</option></select></label>
            <label>Custom assistant<select value={activeAssistant} onChange={e=>setActiveAssistant(e.target.value)}><option value="">Default NOVA</option>{(prefs.custom_assistants||[]).map((item:any)=><option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          </div>
          {messages.length>0&&<div className="message-history">{messages.slice(-8).map((m,i)=><div key={i} className={"message "+m.role}><b>{m.role==="user"?"You":"NOVA"}</b><p>{m.content}</p></div>)}</div>}
          <div className="prompt-area interview-composer">
            <textarea value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder={mode==="meeting"?"Paste or review the meeting transcript. NOVA will extract decisions, risks and trackable actions…":"Type the interviewer’s question here. NOVA will prepare one short, natural answer you can say aloud…"}/>
            <div className="prompt-tools">
              <span><Check size={13}/> User-controlled capture · Private sessions</span><label className="live-auto-toggle"><input type="checkbox" checked={autoAnswer} onChange={e=>{setAutoAnswer(e.target.checked);autoAnswerRef.current=e.target.checked;}}/> Auto-answer detected questions</label>{activeTeamId&&<><label className="live-auto-toggle"><input type="checkbox" checked={useTeamContext} onChange={e=>setUseTeamContext(e.target.checked)}/> Use team knowledge/session</label><label className="live-auto-toggle"><input type="checkbox" checked={useTeamCredits} onChange={e=>setUseTeamCredits(e.target.checked)}/> Use team audio credits</label></>}
              <div><button className="secondary" onClick={()=>startLiveAudio(false)} disabled={recording}><Mic size={15}/> Live mic</button><button className="secondary" onClick={()=>startLiveAudio(true)} disabled={recording}><Headphones size={15}/> Live system audio</button><button className="secondary" onClick={analyzeScreen} disabled={screenBusy}><Monitor size={15}/> Screen</button>{continuousScreen?<button className="danger" onClick={stopContinuousScreen}><Monitor size={15}/> Stop screen</button>:<button className="secondary" onClick={startContinuousScreen} disabled={recording||screenBusy}><Monitor size={15}/> Continuous screen</button>}{recording&&<button className="danger" onClick={stopLiveAudio}>Stop capture</button>}</div>
            </div>
            <div className="prompt-tools">
              <div className="doc-select"><span>Use as interview context:</span>{activeCollectionId?<label><input type="checkbox" checked readOnly/>{activeCollectionId==="__unassigned__"?"All unassigned documents":collections.find(x=>String(x.id)===activeCollectionId)?.name+" · all documents"}</label>:documents.slice(0,5).map(d=><label key={d.id}><input type="checkbox" checked={selectedDocs.includes(d.id)} onChange={()=>toggleDoc(d.id)}/>{d.filename}</label>)}</div>
              <label className="resume-select">Resume<select value={resumeId||""} onChange={e=>setResumeId(e.target.value?Number(e.target.value):null)}><option value="">None selected</option>{resumes.map(r=><option key={r.id} value={r.id}>{r.filename}</option>)}</select></label>
            </div>
            <div className="submit-row">{mode==="meeting"?<><button className="primary" onClick={()=>summarizeMeeting()} disabled={busy||prompt.trim().length<20}>{busy?"Analyzing…":"Analyze meeting"}</button>{sessionId&&sessionType==="meeting"&&<button className="secondary" onClick={exportMeetingMinutes} disabled={busy}>Export minutes</button>}</>:<button className="primary answer-submit" onClick={ask} disabled={busy||!prompt.trim()}><Send size={16}/>{busy?"Preparing answer…":"Prepare interview answer"}</button>}</div>
          </div>
          {answer&&<div className="answer-box"><div className="answer-label"><Sparkles size={15}/> {mode==="meeting"?"MEETING SUMMARY":"YOUR SPOKEN ANSWER"}</div><p className="answer-hint">{mode==="meeting"?"Extracted from the reviewed transcript · verify owners and dates":"One question at a time · concise · ready to say aloud"}</p><div className="answer-content">{answer}</div>{answerSources.length>0&&<div className="answer-source-list"><span>GROUNDED IN</span>{answerSources.map((source:any,index:number)=><span className="answer-source" key={source.filename+index}><FileText size={12}/>{source.filename}{source.chunk? " · chunk "+source.chunk:""}</span>)}</div>}<div className="answer-actions"><button className="secondary" onClick={()=>navigator.clipboard.writeText(answer)}>Copy answer</button><button className="secondary" onClick={pinCurrentAnswer}>Pin response</button>{mode==="interview"&&prefs.save_transcripts!==false&&sessionId&&<button className="secondary" onClick={generateFollowUps} disabled={followUpBusy}>{followUpBusy?"Thinking of follow-ups…":"Suggest follow-up questions"}</button>}</div>{followUpQuestions.length>0&&<div className="answer-actions follow-up-questions"><span className="muted">NEXT INTERVIEW QUESTIONS</span>{followUpQuestions.map((question,index)=><button className="secondary" key={index} onClick={()=>useFollowUp(question)}>{question}</button>)}</div>}</div>}
          {meetingInsight&&mode==="meeting"&&<section className="panel page-panel meeting-intelligence-panel">
            <div className="panel-head"><div><span className="eyebrow">REVIEWED MEETING RECORD</span><h3>Meeting intelligence</h3></div><button className="secondary" onClick={exportMeetingMinutes}>Export record</button></div>
            <label>Review transcript<textarea rows={7} value={meetingTranscript} onChange={e=>setMeetingTranscript(e.target.value)}/></label>
            <button className="secondary" onClick={()=>summarizeMeeting(meetingTranscript)} disabled={busy||meetingTranscript.trim().length<20}>Save edits & re-analyze</button>
            <div className="meeting-summary"><h4>Executive summary</h4><p>{meetingInsight.executive_summary||"No summary extracted."}</p></div>
            {([["Key discussion points",meetingInsight.key_points],["Decisions",meetingInsight.decisions],["Risks",meetingInsight.risks],["Open questions",meetingInsight.open_questions],["Follow-ups",meetingInsight.follow_ups]] as [string,string[]][]).map(([heading,items])=><div className="meeting-list-block" key={heading}><h4>{heading}</h4>{items.length?<ul>{items.map((item,index)=><li key={index}>{item}</li>)}</ul>:<p className="muted">None identified in the transcript.</p>}</div>)}
            <div className="meeting-actions"><div className="panel-head"><h4>Action items ({meetingInsight.action_items.length})</h4><span className="muted">{meetingInsight.action_items.filter(x=>x.status==="completed").length} completed</span></div>
              {meetingInsight.action_items.length?meetingInsight.action_items.map(item=><div className="meeting-action-row" key={item.id}><div><b>{item.task}</b><small>Owner: {item.owner} · Due: {item.due_date}</small>{item.source_quote&&<small className="muted">Source: {item.source_quote}</small>}</div><select aria-label={"Action status"} value={item.status} onChange={e=>updateMeetingAction(item.id,e.target.value as any)}><option value="pending">Pending</option><option value="in_progress">In progress</option><option value="completed">Completed</option></select></div>):<p className="muted">No action items were explicitly identified.</p>}
            </div>
          </section>}
          <div ref={answerEnd}/>
        </section>
        <aside className="side-stack">
          <section className="panel quick-panel"><span className="eyebrow">QUICK START</span><h3>What do you need help with?</h3>{[
            ["Interview preparation","Prepare for a technical interview with structured answers.","interview"],
            ["Meeting notes","Summarize discussions and extract action items.","meeting"],
            ["Code review","Explain errors, debug and improve code.","coding"],
            ["Document Q&A","Ask questions grounded in your files.","document"]
          ].map(([title,desc,m])=><button key={m} className="quick-item" onClick={()=>{setMode(m);setTab("copilot");setPrompt("")}}><div><b>{title}</b><small>{desc}</small></div><ChevronDown size={15}/></button>)}</section>
          {pinnedAnswer&&<section className="panel mini-panel pinned-panel"><div className="panel-head"><h3><Pin size={14}/> Pinned response</h3><button className="text-btn" onClick={clearPinnedAnswer}>Clear</button></div><p>{pinnedAnswer}</p></section>}
          <section className="panel mini-panel"><div className="panel-head"><h3>Recent sessions</h3><button className="text-btn" onClick={()=>setTab("history")}>View all</button></div>{sessions.slice(0,5).map(s=><button className="recent-row" key={s.id} onClick={()=>openSession(s.id)}><span className="recent-dot"/><span>{s.title}</span><small>{s.session_type}</small></button>)}</section>
          <section className="panel mini-panel"><div className="panel-head"><h3>Knowledge base</h3><button className="text-btn" onClick={()=>setTab("knowledge")}>Manage</button></div><div className="stat-line"><b>{documents.length}</b><span>Documents uploaded</span></div><div className="stat-line"><b>{resumes.length}</b><span>Resumes analyzed</span></div></section>
        </aside>
      </div>}

      {tab==="knowledge"&&<section className="panel page-panel"><div className="panel-head"><div><span className="eyebrow">YOUR KNOWLEDGE</span><h3>Knowledge collections</h3><p className="muted">Group resumes, job descriptions, technical notes and reference files. Documents are private to your account and searchable by the Copilot.</p></div><button className="primary" onClick={createCollection}><Plus size={16}/> New collection</button></div><div className="collection-grid">{collections.map(group=><div className={activeCollectionId===String(group.id)?"collection-card selected":"collection-card"} key={group.id}><button className="collection-select" onClick={()=>chooseCollection(String(group.id))}><BookOpen size={18}/><b>{group.name}</b><small>{group.document_count} documents</small>{group.description&&<span>{group.description}</span>}</button><div className="collection-actions"><button className="text-btn" onClick={()=>renameCollection(group.id,group.name)}>Rename</button><button className="text-btn danger-text" onClick={()=>deleteCollection(group.id)}>Delete</button></div></div>)}<button className={activeCollectionId==="__unassigned__"?"collection-card selected":"collection-card"} onClick={()=>chooseCollection("__unassigned__")}><BookOpen size={18}/><b>Unassigned documents</b><small>{documents.filter(d=>!d.collection_id).length} documents</small></button></div><div className="knowledge-toolbar"><div><b>{activeCollectionId==="__unassigned__"?"Unassigned documents":activeCollectionId?collections.find(x=>String(x.id)===activeCollectionId)?.name:"All knowledge"}</b><small>Upload into the selected collection. Move existing files using the collection selector.</small></div><label className="primary upload-btn"><Upload size={16}/> Upload document<input type="file" accept=".pdf,.docx,.txt,.md" onChange={e=>uploadDocument(e.target.files?.[0])}/></label></div><div className="resource-list">{documents.filter(d=>activeCollectionId==="__unassigned__"?!d.collection_id:!activeCollectionId||d.collection_id===Number(activeCollectionId)).map(d=><div className="resource-row" key={d.id}><div className="file-icon"><FileText size={18}/></div><div className="resource-meta"><b>{d.filename}</b><small>{d.characters.toLocaleString()} characters · Document ID {d.id}</small></div><select aria-label={"Collection for "+d.filename} value={d.collection_id?String(d.collection_id):""} onChange={e=>moveDocument(d.id,e.target.value)}><option value="">Unassigned</option>{collections.map(group=><option key={group.id} value={group.id}>{group.name}</option>)}</select><button className="secondary" onClick={()=>shareDocumentWithMember(d.id)}><Share2 size={14}/> Share</button><button className="secondary" onClick={()=>manageDocumentShares(d.id)}>Access</button><button className="secondary" onClick={()=>reindexDocument(d.id)}><RefreshCw size={14}/> Reindex</button><button className="icon-btn danger-icon" onClick={()=>deleteDocument(d.id)}><Trash2 size={16}/></button></div>)}{documents.filter(d=>activeCollectionId==="__unassigned__"?!d.collection_id:!activeCollectionId||d.collection_id===Number(activeCollectionId)).length===0&&<div className="empty-state"><BookOpen size={30}/><b>No documents in this view yet</b><span>Create a collection and upload a document to start grounding AI responses in your own material.</span></div>}</div><section className="panel assistant-manager"><div className="panel-head"><div><span className="eyebrow">SHARED WITH ME</span><h3>Direct document shares</h3><p className="muted">Documents explicitly shared with your account. Access is read-only and can be revoked by the owner.</p></div><button className="secondary" onClick={loadReceivedSharedDocuments}>Refresh</button></div><div className="resource-list">{receivedSharedDocuments.map(doc=><div className="resource-row" key={doc.id}><div className="resource-meta"><b>{doc.filename}</b><small>Workspace #{doc.workspace_id} · Read only</small></div><button className="secondary" onClick={()=>openReceivedSharedDocument(doc.id)}>Read</button></div>)}{!receivedSharedDocuments.length&&<p className="muted">No shared documents loaded. Select Refresh to check for new shares.</p>}</div>{activeSharedDocument&&<div className="panel"><div className="panel-head"><h3>{activeSharedDocument.filename}</h3><button className="secondary" onClick={()=>setActiveSharedDocument(null)}>Close</button></div><pre className="shared-document-content">{activeSharedDocument.content}</pre></div>}</section></section>}

      {tab==="resumes"&&<section className="panel page-panel"><div className="panel-head"><div><span className="eyebrow">RESUME INTELLIGENCE</span><h3>Candidate and personal resumes</h3><p className="muted">Extract experience, skills and projects. Always review extracted information before relying on it.</p><button className="secondary" onClick={refreshSharedResumes}>Refresh shared resumes ({receivedSharedResumes.length})</button>{receivedSharedResumes.map(item=><div className="resource-row" key={"shared-resume-"+item.id}><b>{item.filename} · Read only</b><button className="secondary" onClick={()=>openSharedResume(item.id)}>Read</button></div>)}</div><label className="primary upload-btn"><Upload size={16}/> Upload resume<input type="file" accept=".pdf,.docx,.txt,.md" onChange={e=>uploadResume(e.target.files?.[0])}/></label></div><div className="resource-list">{resumes.map(r=><div className="resume-card" key={r.id}><div className="resource-row"><div className="file-icon"><UserRound size={18}/></div><div className="resource-meta"><b>{r.filename}</b><small>{Object.keys(r.extracted||{}).length} extracted fields</small></div><button className="secondary" onClick={()=>shareResumeWithMember(r.id)}><Share2 size={14}/> Share</button><button className="secondary" onClick={()=>manageResumeShares(r.id)}>Access</button><button className="icon-btn danger-icon" onClick={()=>deleteResume(r.id)}><Trash2 size={16}/></button></div><div className="tag-list">{Object.entries(r.extracted||{}).slice(0,12).map(([k,v])=><span key={k}>{k}: {String(v).slice(0,90)}</span>)}</div></div>)}{!resumes.length&&<div className="empty-state"><FileText size={30}/><b>No resumes uploaded</b><span>Upload a resume to analyze skills, experience and projects.</span></div>}</div></section>}

      {tab==="history"&&<section className="panel page-panel"><div className="panel-head"><div><span className="eyebrow">YOUR WORK</span><h3>Session history</h3><button className="secondary" onClick={refreshSharedSessions}>Refresh shared sessions ({receivedSharedSessions.length})</button>{receivedSharedSessions.map(item=><div className="resource-row" key={"shared-session-"+item.id}><b>{item.title} · Read only</b><button className="secondary" onClick={()=>openSharedSession(item.id)}>Read</button></div>)}</div><button className="secondary" onClick={exportSessions}>Export sessions</button></div><div className="filter-row"><div className="search-input"><Search size={16}/><input value={sessionSearch} onChange={e=>setSessionSearch(e.target.value)} placeholder="Search session titles"/></div><select value={sessionFilter} onChange={e=>setSessionFilter(e.target.value)}><option value="">All types</option><option value="interview">Interview</option><option value="meeting">Meeting</option><option value="coding">Coding</option><option value="general">General</option></select><button className="secondary" onClick={refreshSessions}>Search</button></div><div className="resource-list">{sessions.map(s=><div className="resource-row" key={s.id}><div className="file-icon"><ClipboardList size={18}/></div><div className="resource-meta"><b>{s.title}</b><small>{s.session_type} · {new Date(s.created_at).toLocaleString()}</small></div><button className="secondary" onClick={()=>openSession(s.id)}>Open</button><button className="secondary" onClick={()=>shareSession(s.id)}>Link</button><button className="secondary" onClick={()=>shareSessionWithMember(s.id)}>Share with member</button><button className="secondary" onClick={()=>manageSessionMemberShares(s.id)}>Access</button><button className="icon-btn" onClick={()=>renameSession(s.id)}>Rename</button><button className="icon-btn danger-icon" onClick={()=>deleteSession(s.id)}><Trash2 size={16}/></button></div>)}</div></section>}

      {tab==="teams"&&<section className="panel page-panel">
        <div className="panel-head"><div><span className="eyebrow">SHARED WORKSPACE</span><h3>Teams & collaboration</h3><p className="muted">Share selected documents and sessions with team members. Access is controlled by team membership and session role.</p></div><div><button className="secondary" onClick={acceptTeamInvite}>Accept invite</button> <button className="primary" onClick={createTeam}><Plus size={16}/> Create team</button></div></div>
        <div className="controls-row"><label>Team workspace<select value={activeTeamId||""} onChange={e=>setActiveTeamId(e.target.value?Number(e.target.value):null)}><option value="">Select a team</option>{teams.map(team=><option key={team.id} value={team.id}>{team.name} · {team.role}</option>)}</select></label>{activeTeamId&&<><button className="secondary" onClick={inviteTeamMember}>Invite member</button><button className="secondary" onClick={shareTeamDocument}><Share2 size={14}/> Share document</button><button className="secondary" onClick={shareTeamSession}><Share2 size={14}/> Share session</button></>}</div>
        {activeTeamId?<>
          <div className="collection-grid"><div className="collection-card"><b>Shared documents</b><small>{teamDocuments.length} resources</small>{teamDocuments.map(doc=><div className="resource-row" key={doc.id}><span>{doc.filename} · ID {doc.id}</span><button className="text-btn danger-text" onClick={()=>unshareTeamDocument(doc.id)}>Unshare</button></div>)}</div><div className="collection-card"><b>Shared sessions</b><small>{teamSessions.length} sessions</small>{teamSessions.map(sess=><div className="quick-item" key={sess.id}><span><b>{sess.title}</b><small>{sess.session_type} · {sess.role} · #{sess.id}</small></span><div><button className="text-btn" onClick={()=>openTeamCollaboration(activeTeamId,sess.id)}>Collaborate</button>{sess.role==="editor"&&<><button className="text-btn" onClick={()=>useTeamSession(activeTeamId,sess.id)}>Use in Copilot</button><button className="text-btn danger-text" onClick={()=>unshareTeamSession(sess.id)}>Unshare</button></>}</div></div>)}</div></div>
          {(teams.find(team=>team.id===activeTeamId)?.role==="owner"||teams.find(team=>team.id===activeTeamId)?.role==="admin")&&<section className="panel assistant-manager"><div className="panel-head"><div><span className="eyebrow">GOVERNANCE</span><h3>Team audit log</h3><p className="muted">Recent membership and shared-resource changes. Visible to team owners and admins.</p></div><button className="secondary" onClick={()=>loadTeamWorkspace(Number(activeTeamId))}>Refresh</button></div><div className="resource-list">{teamAuditEvents.map(event=><div className="resource-row" key={event.id}><div className="resource-meta"><b>{event.action.replace(/\./g," ")}</b><small>{event.resource_type}{event.resource_id?" · #"+event.resource_id:""} · Actor #{event.actor_user_id}</small></div><small>{new Date(event.created_at).toLocaleString()}</small></div>)}{!teamAuditEvents.length&&<p className="muted">No audit events yet.</p>}</div></section>}
          {collabSession&&collabSession.team_id===activeTeamId&&<div className="panel assistant-manager"><div className="panel-head"><div><span className="eyebrow">LIVE COLLABORATION</span><h3>{collabSession.title}</h3></div><span className="plan-pill">{collabSession.role}</span></div><div className="message-history">{(collabSession.messages||[]).map((message:any)=><div className={"message "+message.role} key={"session-"+message.id}><b>{message.role==="assistant"?"NOVA":"Session history"}</b><p>{message.content}</p></div>)}{collabEvents.map((event:any)=><div className="message user" key={event.id||event.created_at}><b>Member {event.actor_user_id||"Activity"}</b>{event.payload?.prompt&&<p>Question: {event.payload.prompt}</p>}<p>{event.payload?.content||event.payload?.answer||event.type}</p></div>)}{!collabEvents.length&&!(collabSession.messages||[]).length&&<p className="muted">No collaboration messages yet.</p>}</div><div className="prompt-area"><textarea value={collabDraft} onChange={e=>setCollabDraft(e.target.value)} placeholder={collabSession.read_only?"This shared session is read-only.":"Write a message to the team…"} disabled={collabSession.read_only}/><button className="primary" onClick={sendCollaborationMessage} disabled={collabSession.read_only||!collabDraft.trim()}>Send to team</button></div></div>}
        </>:<div className="empty-state"><Users size={30}/><b>No team selected</b><span>Create a team workspace to share documents and collaborate on sessions.</span></div>}
      </section>}

      {tab==="analytics"&&<section className="page-panel"><div className="stats-grid">{[
        ["Sessions",analytics?.total_sessions??"—"],["AI requests",analytics?.ai_requests??"—"],["Input tokens",analytics?.input_tokens??"—"],["Output tokens",analytics?.output_tokens??"—"]
      ].map(([label,value])=><div className="panel stat-card" key={label}><span>{label}</span><b>{value}</b></div>)}</div><div className="panel"><h3>Requests by category</h3><pre>{JSON.stringify(analytics?.requests_by_category||{},null,2)}</pre><h3>Requests by model</h3><pre>{JSON.stringify(analytics?.requests_by_model||{},null,2)}</pre><h3>Daily activity</h3><pre>{JSON.stringify(analytics?.daily_activity||{},null,2)}</pre><h3>Monthly activity</h3><pre>{JSON.stringify(analytics?.monthly_activity||{},null,2)}</pre></div></section>}

      {tab==="settings"&&<section className="panel page-panel"><div className="eyebrow">ACCOUNT</div><h3>Profile and preferences</h3><div className="settings-grid"><label>Full name<input value={fullName} onChange={e=>setFullName(e.target.value)}/></label>
<label>Appearance<select value={prefs.theme||"dark"} onChange={e=>setPrefs({...prefs,theme:e.target.value})}><option value="dark">Dark</option><option value="light">Light</option><option value="system">Follow system</option></select></label>
<label>Interface language<select value={prefs.language||"en"} onChange={e=>setPrefs({...prefs,language:e.target.value})}><option value="en">English</option><option value="te">తెలుగు (Telugu)</option><option value="es">Español (Spanish)</option></select></label><div className="settings-action"><button className="secondary" onClick={saveProfile}>Save profile</button></div><label>Preferred AI model<select value={prefs.preferred_ai_model||providers?.chat?.model||""} onChange={e=>setPrefs({...prefs,preferred_ai_model:e.target.value})}>{(providers?.chat?.allowed_models||[providers?.chat?.model].filter(Boolean)).map((m:string)=><option key={m} value={m}>{m}</option>)}</select></label><label>Transcript retention<select value={prefs.retention_days||90} onChange={e=>setPrefs({...prefs,retention_days:Number(e.target.value)})}><option value={7}>7 days</option><option value={30}>30 days</option><option value={90}>90 days</option><option value={180}>180 days</option><option value={365}>1 year</option></select></label><label className="check-setting"><input type="checkbox" checked={prefs.save_transcripts!==false} onChange={e=>setPrefs({...prefs,save_transcripts:e.target.checked})}/> Save copilot transcripts in session history</label><div className="settings-action"><button className="primary" onClick={saveSettings}>Save preferences</button></div></div><div className="panel assistant-manager"><div className="eyebrow">NOTIFICATIONS</div><h3>Notification preferences</h3><p className="muted">Choose the optional product and workspace updates you want NOVA to prepare for your account. Essential account-security notices remain enabled.</p><div className="settings-grid"><label className="check-setting"><input type="checkbox" checked={prefs.notifications?.workspace_activity!==false} onChange={e=>setPrefs({...prefs,notifications:{...(prefs.notifications||{}),workspace_activity:e.target.checked}})}/> Workspace activity updates</label><label className="check-setting"><input type="checkbox" checked={prefs.notifications?.product_updates===true} onChange={e=>setPrefs({...prefs,notifications:{...(prefs.notifications||{}),product_updates:e.target.checked}})}/> Product news and feature announcements</label><div className="settings-action"><button className="secondary" onClick={saveSettings}>Save notification preferences</button></div></div></div><div className="panel assistant-manager"><div className="eyebrow">INBOX</div><div className="settings-action" style={{justifyContent:"space-between"}}><h3>Notifications {notificationUnread>0&&<span className="plan-pill">{notificationUnread} unread</span>}</h3><button className="secondary" disabled={notificationUnread===0} onClick={markAllNotificationsRead}>Mark all read</button></div>{notifications.length===0?<p className="muted">You are all caught up. Workspace updates and product announcements will appear here when generated.</p>:<div className="assistant-list">{notifications.map((item:any)=><div className="provider-card" key={item.id}><b>{item.title}</b><span>{item.message}</span><small>{item.kind} · {new Date(item.created_at).toLocaleString()}</small>{!item.read&&<button className="secondary" onClick={()=>markNotificationRead(item.id)}>Mark read</button>}</div>)}</div>}</div><div className="panel assistant-manager"><div className="eyebrow">PERSONAL WORKFLOWS</div><h3>Custom AI assistants</h3><p className="muted">Create reusable instructions for interview coaching, coding reviews, meeting notes or other repeatable tasks. Profiles are private to your account.</p><div className="settings-grid"><label>Assistant name<input value={assistantName} onChange={e=>setAssistantName(e.target.value)} placeholder="e.g. Senior Java Interview Coach"/></label><label>Short description<input value={assistantDescription} onChange={e=>setAssistantDescription(e.target.value)} placeholder="What this assistant specializes in"/></label><label className="wide">Instructions<textarea value={assistantInstructions} onChange={e=>setAssistantInstructions(e.target.value)} maxLength={2000} placeholder="Describe its role, response structure, tone and constraints. Do not include secrets."/></label><div className="settings-action"><button className="secondary" onClick={addCustomAssistant}>Add assistant</button></div></div><div className="assistant-list">{(prefs.custom_assistants||[]).map((item:any)=><div className="provider-card" key={item.id}><b>{item.name}</b><span>{item.description||"Custom workflow"}</span><small>{item.instructions.length} / 2000 instruction characters</small><button className="danger" onClick={()=>removeCustomAssistant(item.id)}>Remove</button></div>)}</div><div className="settings-action"><button className="primary" onClick={saveSettings}>Save assistants and preferences</button></div></div><div className="provider-grid"><div className="provider-card"><b>Chat provider</b><span>{providers?.chat?.provider||"—"}</span><small>{providers?.chat?.configured?"API key configured":"API key missing"}</small></div><div className="provider-card"><b>Speech-to-text</b><span>{providers?.transcription?.provider||"—"}</span><small>{providers?.transcription?.configured?"API key configured":"API key missing"}</small></div><div className="provider-card"><b>Screen vision</b><span>{providers?.vision?.model||"—"}</span><small>{providers?.vision?.configured?"API key configured":"API key missing"}</small></div><div className="provider-card"><b>Document embeddings</b><span>{providers?.embeddings?.model||"—"}</span><small>{providers?.embeddings?.configured?"API key configured":"API key missing"}</small></div></div><div className="danger-zone"><h3>Security</h3><label>Current password<input id="currentPassword" type="password" placeholder="Current password"/></label><label>New password<input id="newPassword" type="password" placeholder="New password (10+ characters)"/></label><button className="secondary" onClick={changePassword}>Change password</button><hr/><button className="danger" onClick={deleteAccount}>Delete my account</button></div></section>}

      {tab==="plans"&&<section className="page-panel billing-page">
        <div className="billing-hero panel">
          <div><span className="eyebrow">NOVA ACCOUNT · USAGE & BILLING</span><h3>{(subscription?.plan||user.plan||"free").toUpperCase()} workspace plan</h3><p>{subscription?.status||"active"} · Your current allowances and balances, updated from your account.</p></div>
          <div className="billing-status"><span className="status-dot"/><b>Free beta active</b><small>{billingOverview?.checkout_enabled?"Checkout configured":"Payments currently disabled"}</small></div>
        </div>
        <div className="billing-notice"><Shield size={18}/><div><b>Payments are safely disabled for this launch</b><span>{billingOverview?.message||"Your free allowances remain available. No checkout or payment method is required."}</span></div></div>
        <div className="billing-section-head"><div><span className="eyebrow">CURRENT CYCLE</span><h3>Usage at a glance</h3><p className="muted">Monthly usage is measured against the limits assigned to your plan.</p></div><button className="secondary" onClick={()=>loadTab("plans")}><RefreshCw size={14}/> Refresh usage</button></div>
        <div className="usage-grid">
          <div className="panel usage-card"><div className="usage-card-top"><span className="usage-icon"><Sparkles size={18}/></span><span className="eyebrow">AI REQUESTS</span></div><div className="usage-numbers"><b>{usageSummary?.ai_quota?.used_requests??usageSummary?.request_count??0}</b><span>/ {usageSummary?.ai_quota?.limit_requests??"—"}</span></div><div className="usage-track"><span style={{width:Math.min(100,Math.max(0,((usageSummary?.ai_quota?.used_requests??usageSummary?.request_count??0)/Math.max(1,usageSummary?.ai_quota?.limit_requests||1))*100))+"%"}}/></div><div className="usage-foot"><span>Used this month</span><b>{usageSummary?.ai_quota?.remaining_requests??"—"} remaining</b></div></div>
          <div className="panel usage-card"><div className="usage-card-top"><span className="usage-icon"><AudioLines size={18}/></span><span className="eyebrow">AUDIO MINUTES</span></div><div className="usage-numbers"><b>{Math.ceil((usageSummary?.audio_quota?.used_seconds||0)/60)}</b><span>/ {Math.floor((usageSummary?.audio_quota?.limit_seconds||0)/60)} min</span></div><div className="usage-track"><span className="audio-fill" style={{width:Math.min(100,Math.max(0,((usageSummary?.audio_quota?.used_seconds||0)/Math.max(1,usageSummary?.audio_quota?.limit_seconds||1))*100))+"%"}}/></div><div className="usage-foot"><span>Trial usage this month</span><b>{Math.floor((usageSummary?.audio_quota?.remaining_seconds||0)/60)} min left</b></div></div>
          <div className="panel usage-card"><div className="usage-card-top"><span className="usage-icon"><Headphones size={18}/></span><span className="eyebrow">PERSONAL CREDITS</span></div><div className="usage-numbers"><b>{Math.floor((credits?.personal_credit_seconds||0)/60)}</b><span>minutes</span></div><p className="usage-description">Available audio credit balance for your personal sessions.</p><div className="usage-foot"><span>Credit balance</span><b>{Math.floor((credits?.personal_credit_seconds||0)%60)} sec remainder</b></div></div>
        </div>
        <div className="panel team-credit-panel"><div className="billing-section-head"><div><span className="eyebrow">SHARED RESOURCES</span><h3>Team audio credits</h3><p className="muted">Balances available to teams where you are an active member.</p></div></div>{(credits?.teams||[]).length?<div className="team-credit-grid">{credits.teams.map((team:any)=><div className="team-credit-row" key={team.team_id}><div className="team-credit-avatar"><Users size={17}/></div><div><b>{team.name}</b><small>Team credit pool</small></div><strong>{Math.floor((team.credit_seconds||0)/60)} min</strong></div>)}</div>:<p className="muted">No team credit pools are currently available to your account.</p>}</div>
        <div className="billing-section-head"><div><span className="eyebrow">PLAN CATALOGUE</span><h3>Available plans</h3><p className="muted">Paid tiers are displayed for product transparency; self-service upgrades are not enabled yet.</p></div></div>
        <div className="plan-grid">{plans.map(p=><div className={"panel plan-card "+(p.id==="free"?"plan-card-current":"")} key={p.id}><div className="plan-card-head"><span className="eyebrow">{p.status?.replace(/_/g," ")}</span>{p.id==="free"&&<span className="plan-current-tag">CURRENT</span>}</div><h3>{p.name}</h3><p>{p.id==="free"?"Start with the core NOVA copilot, knowledge and meeting workflows.":"Expanded usage allowances and team capabilities, subject to launch configuration."}</p><div className="plan-features">{(p.features||[]).map((feature:string)=><div className="feature-line" key={feature}><Check size={14}/>{feature}</div>)}</div><div className="plan-card-footer">{p.id==="free"?<span>Included in beta</span>:<span>Coming soon</span>}</div></div>)}</div>
        <div className="billing-footnote"><span>Billing provider</span><b>{billingOverview?.billing_provider||"Not connected"}</b><span>Payment methods</span><b>{billingOverview?.payment_methods?.length||0} on file</b><span>Invoices</span><b>{billingOverview?.invoices?.length||0} available</b></div>
      </section>}

      {tab==="admin"&&<section className="panel page-panel"><span className="eyebrow">ADMINISTRATION</span><h3>System overview</h3><div className="stats-grid"><div className="panel stat-card"><span>Users</span><b>{analytics?.users??"—"}</b></div><div className="panel stat-card"><span>Sessions</span><b>{analytics?.sessions??"—"}</b></div><div className="panel stat-card"><span>AI requests</span><b>{analytics?.ai_requests??"—"}</b></div></div><h3>User management</h3><div className="resource-list">{adminUsers.map(u=><div className="resource-row" key={u.id}><div className="resource-meta"><b>{u.full_name||u.email}</b><small>{u.email} · {u.status}</small></div><select id={"plan-"+u.id} defaultValue={u.plan}><option value="free">Free</option><option value="pro">Pro</option><option value="premium">Premium</option></select><button className="secondary" disabled={user.role!=="super_admin"} onClick={()=>updatePlan(u.id)}>Update</button></div>)}</div>{user.role!=="super_admin"&&<p className="muted">Only super administrators can change plan assignments.</p>}</section>}
      {sharedResourceViewer&&<div className="nova-modal-backdrop" role="presentation" onClick={()=>setSharedResourceViewer(null)}>
        <section className="nova-modal" role="dialog" aria-modal="true" aria-labelledby="shared-resource-title" onClick={event=>event.stopPropagation()}>
          <div className="nova-modal-head"><div><span className="eyebrow">SHARED WITH YOU · READ ONLY</span><h3 id="shared-resource-title">{sharedResourceViewer.title}</h3><p className="muted">This content is shared for viewing. Editing and re-sharing are not available from this view.</p></div><button className="icon-btn" aria-label="Close shared resource" onClick={()=>setSharedResourceViewer(null)}><X size={18}/></button></div>
          <pre className="nova-shared-content">{sharedResourceViewer.content}</pre>
          <div className="nova-modal-actions"><span className="muted">Access is checked by NOVA whenever this item is opened.</span><button className="primary" onClick={()=>setSharedResourceViewer(null)}>Close</button></div>
        </section>
      </div>}
      <footer>NOVA beta · AI responses may be inaccurate. Verify important information before acting. <span className="shortcut-hint">Shortcuts: Ctrl/⌘ + Enter to send · Ctrl/⌘ + Shift + N for a new session</span></footer>
    </main>
  </div>;
}
