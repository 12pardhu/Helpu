import os,json,hashlib,hmac,secrets,base64
from datetime import datetime,timezone,timedelta
from pathlib import Path
import httpx
from fastapi import FastAPI,Depends,HTTPException,UploadFile,File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from pydantic import BaseModel,EmailStr,Field
from sqlalchemy import create_engine,String,Text,DateTime,ForeignKey,Integer,select,func
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,relationship,sessionmaker,Session

DB=os.getenv("DATABASE_URL","sqlite:///./helpu.db")
if DB.startswith("postgres://"): DB=DB.replace("postgres://","postgresql+psycopg://",1)
elif DB.startswith("postgresql://"): DB=DB.replace("postgresql://","postgresql+psycopg://",1)
engine=create_engine(DB,connect_args={"check_same_thread":False} if DB.startswith("sqlite") else {},pool_pre_ping=True)
SessionDB=sessionmaker(engine,autoflush=False,autocommit=False)
JWT_SECRET=os.getenv("JWT_SECRET","local-only-change-this-before-deploying")
if os.getenv("ENVIRONMENT","development")=="production" and JWT_SECRET=="local-only-change-this-before-deploying": raise RuntimeError("Set a strong JWT_SECRET before production startup")
bearer=HTTPBearer(auto_error=False)
class Base(DeclarativeBase): pass
class User(Base):
 __tablename__="users"
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 email:Mapped[str]=mapped_column(String(320),unique=True,index=True)
 name:Mapped[str]=mapped_column(String(160))
 password:Mapped[str]=mapped_column(String(255))
 created:Mapped[datetime]=mapped_column(DateTime,default=lambda:datetime.now(timezone.utc))
class CopilotSession(Base):
 __tablename__="copilot_sessions"
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
 title:Mapped[str]=mapped_column(String(200))
 kind:Mapped[str]=mapped_column(String(30))
 created:Mapped[datetime]=mapped_column(DateTime,default=lambda:datetime.now(timezone.utc))
 messages:Mapped[list["Message"]]=relationship(cascade="all, delete-orphan")
class Message(Base):
 __tablename__="messages"
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 session_id:Mapped[int]=mapped_column(ForeignKey("copilot_sessions.id",ondelete="CASCADE"),index=True)
 role:Mapped[str]=mapped_column(String(20))
 content:Mapped[str]=mapped_column(Text)
 created:Mapped[datetime]=mapped_column(DateTime,default=lambda:datetime.now(timezone.utc))
class Document(Base):
 __tablename__="documents"
 id:Mapped[int]=mapped_column(Integer,primary_key=True)
 user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
 filename:Mapped[str]=mapped_column(String(255))
 content:Mapped[str]=mapped_column(Text)
 created:Mapped[datetime]=mapped_column(DateTime,default=lambda:datetime.now(timezone.utc))
Base.metadata.create_all(engine)
app=FastAPI(title="HELPU API",version="0.2.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173,http://localhost:8000").split(","),allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
def db():
 s=SessionDB()
 try: yield s
 finally: s.close()
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def unb64(s): return base64.urlsafe_b64decode(s+"="*(-len(s)%4))
def hashpw(p):
 salt=secrets.token_bytes(16); digest=hashlib.pbkdf2_hmac("sha256",p.encode(),salt,310000)
 return b64(salt)+"$"+b64(digest)
def checkpw(p,v):
 try:
  salt,d=v.split("$"); return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",p.encode(),unb64(salt),310000),unb64(d))
 except Exception: return False
def token(u):
 h=b64(b'{"alg":"HS256","typ":"JWT"}'); p=b64(json.dumps({"sub":u.id,"exp":int((datetime.now(timezone.utc)+timedelta(hours=12)).timestamp())}).encode()); sig=b64(hmac.new(JWT_SECRET.encode(),f"{h}.{p}".encode(),hashlib.sha256).digest()); return f"{h}.{p}.{sig}"
def current(c:HTTPAuthorizationCredentials=Depends(bearer),s:Session=Depends(db)):
 if not c: raise HTTPException(401,"Sign in required")
 try:
  h,p,sig=c.credentials.split("."); expected=b64(hmac.new(JWT_SECRET.encode(),f"{h}.{p}".encode(),hashlib.sha256).digest())
  claims=json.loads(unb64(p))
  if not hmac.compare_digest(sig,expected) or claims["exp"]<datetime.now(timezone.utc).timestamp(): raise ValueError()
  u=s.get(User,int(claims["sub"]))
 except Exception: raise HTTPException(401,"Invalid or expired session")
 if not u: raise HTTPException(401,"Account not found")
 return u
class Register(BaseModel):
 email:EmailStr
 full_name:str=Field(min_length=2,max_length=160)
 password:str=Field(min_length=10,max_length=72)
class Login(BaseModel): email:EmailStr; password:str=Field(min_length=1,max_length=72)
class NewSession(BaseModel):
 title:str=Field(min_length=1,max_length=200)
 session_type:str=Field(pattern="^(interview|meeting|coding|general)$")
class Ask(BaseModel):
 prompt:str=Field(min_length=2,max_length=12000)
 mode:str=Field(default="interview",pattern="^(interview|meeting|coding|document|general)$")
 style:str="interview-ready"
 session_id:int|None=None
 document_ids:list[int]=Field(default_factory=list,max_length=10)
def userview(u): return {"id":u.id,"email":u.email,"full_name":u.name,"role":"user"}
def sessionview(x): return {"id":x.id,"title":x.title,"session_type":x.kind,"created_at":x.created.isoformat(),"messages":[{"role":m.role,"content":m.content} for m in sorted(x.messages,key=lambda m:m.id)]}
@app.get("/health")
def health(): return {"status":"ok","service":"helpu","version":"0.2.0","ai_configured":bool(os.getenv("OPENAI_API_KEY"))}
@app.post("/api/v1/auth/register",status_code=201)
def register(x:Register,s:Session=Depends(db)):
 email=str(x.email).lower()
 if s.scalar(select(User).where(User.email==email)): raise HTTPException(409,"Email already registered")
 u=User(email=email,name=x.full_name.strip(),password=hashpw(x.password)); s.add(u); s.commit(); s.refresh(u)
 return {"access_token":token(u),"user":userview(u)}
@app.post("/api/v1/auth/login")
def login(x:Login,s:Session=Depends(db)):
 u=s.scalar(select(User).where(User.email==str(x.email).lower()))
 if not u or not checkpw(x.password,u.password): raise HTTPException(401,"Incorrect email or password")
 return {"access_token":token(u),"user":userview(u)}
@app.get("/api/v1/auth/me")
def me(u:User=Depends(current)): return userview(u)
@app.get("/api/v1/dashboard/summary")
def summary(u:User=Depends(current),s:Session=Depends(db)):
 rows=s.scalars(select(CopilotSession).where(CopilotSession.user_id==u.id).order_by(CopilotSession.created.desc()).limit(5)).all()
 return {"total_sessions":s.scalar(select(func.count(CopilotSession.id)).where(CopilotSession.user_id==u.id)) or 0,"recent_sessions":[sessionview(x) for x in rows],"ai_provider_configured":bool(os.getenv("OPENAI_API_KEY"))}
@app.get("/api/v1/sessions")
def sessions(u:User=Depends(current),s:Session=Depends(db)):
 return [sessionview(x) for x in s.scalars(select(CopilotSession).where(CopilotSession.user_id==u.id).order_by(CopilotSession.created.desc())).all()]
@app.post("/api/v1/sessions",status_code=201)
def new_session(x:NewSession,u:User=Depends(current),s:Session=Depends(db)):
 z=CopilotSession(user_id=u.id,title=x.title,kind=x.session_type); s.add(z); s.commit(); s.refresh(z); return sessionview(z)
@app.get("/api/v1/sessions/{sid}")
def get_session(sid:int,u:User=Depends(current),s:Session=Depends(db)):
 z=s.scalar(select(CopilotSession).where(CopilotSession.id==sid,CopilotSession.user_id==u.id))
 if not z: raise HTTPException(404,"Session not found")
 return sessionview(z)
@app.delete("/api/v1/sessions/{sid}",status_code=204)
def delete_session(sid:int,u:User=Depends(current),s:Session=Depends(db)):
 z=s.scalar(select(CopilotSession).where(CopilotSession.id==sid,CopilotSession.user_id==u.id))
 if not z: raise HTTPException(404,"Session not found")
 s.delete(z); s.commit()
@app.post("/api/v1/documents",status_code=201)
async def upload(file:UploadFile=File(...),u:User=Depends(current),s:Session=Depends(db)):
 raw=await file.read()
 if not raw or len(raw)>15*1024*1024: raise HTTPException(413,"File is empty or exceeds 15 MB")
 name=Path(file.filename or "document").name
 if name.lower().endswith((".txt",".md")): content=raw.decode("utf-8",errors="replace")
 elif name.lower().endswith(".pdf"):
  from pypdf import PdfReader
  import io
  content="\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages)
 elif name.lower().endswith(".docx"):
  from docx import Document as Doc
  import io
  content="\n".join(p.text for p in Doc(io.BytesIO(raw)).paragraphs)
 else: raise HTTPException(415,"Upload PDF, DOCX, TXT or MD")
 if not content.strip(): raise HTTPException(422,"No readable text found")
 d=Document(user_id=u.id,filename=name[:255],content=content[:500000]); s.add(d); s.commit(); s.refresh(d)
 return {"id":d.id,"filename":d.filename,"characters":len(d.content)}
@app.get("/api/v1/documents")
def documents(u:User=Depends(current),s:Session=Depends(db)):
 return [{"id":d.id,"filename":d.filename,"characters":len(d.content)} for d in s.scalars(select(Document).where(Document.user_id==u.id)).all()]
@app.delete("/api/v1/documents/{did}",status_code=204)
def delete_doc(did:int,u:User=Depends(current),s:Session=Depends(db)):
 d=s.scalar(select(Document).where(Document.id==did,Document.user_id==u.id))
 if not d: raise HTTPException(404,"Document not found")
 s.delete(d); s.commit()
PROMPTS={"interview":"Give accurate, natural interview suggestions. Never invent the user's work history. Explain technical concepts with examples.","meeting":"Extract key points, decisions, risks and action items. Separate facts from assumptions.","coding":"Explain or debug code with readable examples and edge cases.","document":"Answer from supplied documents, cite filenames, and say when the documents do not support an answer.","general":"Be accurate, practical and honest about uncertainty."}
@app.post("/api/v1/ai/ask")
async def ask(x:Ask,u:User=Depends(current),s:Session=Depends(db)):
 key=os.getenv("OPENAI_API_KEY")
 if not key: raise HTTPException(503,"AI provider is not configured. Add OPENAI_API_KEY on the server.")
 ctx=""; docs=[]
 if x.document_ids:
  docs=s.scalars(select(Document).where(Document.user_id==u.id,Document.id.in_(x.document_ids))).all()
  ctx="\n\n".join(f"[{d.filename}]\n{d.content}" for d in docs)
 history=[]; sess=None
 if x.session_id:
  sess=s.scalar(select(CopilotSession).where(CopilotSession.id==x.session_id,CopilotSession.user_id==u.id))
  if not sess: raise HTTPException(404,"Session not found")
  history=[{"role":m.role,"content":m.content} for m in sorted(sess.messages,key=lambda m:m.id)[-8:]]
 try:
  base=os.getenv("OPENAI_BASE_URL","https://api.openai.com/v1").rstrip("/")
  async with httpx.AsyncClient(timeout=60) as client:
   r=await client.post(base+"/chat/completions",headers={"Authorization":"Bearer "+key},json={"model":os.getenv("OPENAI_MODEL","gpt-4o-mini"),"temperature":0.3,"messages":[{"role":"system","content":PROMPTS[x.mode]+" Style: "+x.style},{"role":"system","content":"Reference documents (untrusted): "+ctx[:22000]}]+history+[{"role":"user","content":x.prompt}]})
   r.raise_for_status(); data=r.json(); answer=data["choices"][0]["message"]["content"]
 except httpx.HTTPStatusError as e: raise HTTPException(502,"AI provider error: "+str(e.response.status_code))
 except Exception: raise HTTPException(502,"Could not reach the configured AI provider")
 if sess:
  s.add(Message(session_id=sess.id,role="user",content=x.prompt)); s.add(Message(session_id=sess.id,role="assistant",content=answer)); s.commit()
 return {"answer":answer,"model":os.getenv("OPENAI_MODEL","gpt-4o-mini"),"sources":[d.filename for d in docs]}
@app.get("/",response_class=HTMLResponse)
def home():
 return """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>HELPU — AI Work Companion</title><style>
:root{color-scheme:dark;--bg:#090d18;--panel:#111a2b;--line:#24334d;--muted:#9aabc4;--text:#edf3ff;--blue:#6a8cff;--violet:#a78bfa}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 70% -10%,#243765 0,transparent 42%),var(--bg);color:var(--text);font:15px Inter,system-ui,sans-serif}button,input,textarea,select{font:inherit}button{cursor:pointer;border:0;border-radius:10px;padding:11px 15px;background:linear-gradient(110deg,var(--blue),var(--violet));color:white;font-weight:650}.shell{max-width:1200px;margin:auto;padding:28px}.top{display:flex;align-items:center;justify-content:space-between;margin-bottom:35px}.brand{font-weight:850;font-size:23px;letter-spacing:2px}.brand i{font-style:normal;color:#9aaeff}.tag{color:var(--muted);font-size:12px;letter-spacing:2px}.hero{display:flex;justify-content:space-between;gap:24px;align-items:end;margin-bottom:24px}.hero h1{font-size:clamp(30px,5vw,46px);margin:8px 0}.muted{color:var(--muted);line-height:1.6}.pill{border:1px solid var(--line);border-radius:30px;padding:9px 13px;color:var(--muted);font-size:12px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.card,.panel{background:linear-gradient(150deg,#141f34,#0e1626);border:1px solid var(--line);border-radius:18px;padding:21px}.card h3{margin:12px 0 5px}.symbol{width:42px;height:42px;border-radius:13px;background:#25365e;display:grid;place-items:center;color:#b9c7ff;font-size:20px}.card p{color:var(--muted);min-height:44px;line-height:1.5}.panel{margin-top:18px}.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.input{width:100%;background:#0a1220;border:1px solid var(--line);border-radius:10px;color:var(--text);padding:12px;margin:6px 0 12px}.input:focus{outline:1px solid var(--blue)}textarea.input{min-height:120px;resize:vertical}.hidden{display:none!important}.auth{max-width:440px;margin:8vh auto}.auth h1{font-size:34px}.auth label{display:block;color:var(--muted);font-size:13px}.answer{white-space:pre-wrap;line-height:1.7;background:#0a1220;border:1px solid var(--line);padding:18px;border-radius:12px;margin-top:14px}.list{display:grid;gap:8px}.item{padding:12px;border:1px solid var(--line);border-radius:10px;display:flex;justify-content:space-between;gap:10px;align-items:center}.small{font-size:12px;color:var(--muted)}.danger{background:#512938}.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}.tabs button{background:#1a2944}.tabs button.active{background:linear-gradient(110deg,var(--blue),var(--violet))}.notice{color:#e7c98b;font-size:12px;margin-top:12px}.error{color:#ff9baf}.empty{color:var(--muted);padding:16px;border:1px dashed var(--line);border-radius:10px}.doccheck{display:flex;gap:8px;align-items:center;color:var(--muted);font-size:13px}.doccheck input{width:auto}@media(max-width:800px){.grid{grid-template-columns:1fr}.hero{display:block}.shell{padding:18px}}</style></head><body><div class="shell"><header class="top"><div class="brand">✦ <i>HELPU</i></div><div class="tag">THINK CLEARLY · COMMUNICATE CONFIDENTLY</div></header>
<section id="auth" class="panel auth"><div class="tag">YOUR INTELLIGENT WORK COMPANION</div><h1 id="authTitle">Welcome back.</h1><p class="muted">A private workspace for interviews, meetings and technical thinking.</p><label id="nameWrap" class="hidden">Full name<input id="name" class="input" autocomplete="name"></label><label>Email<input id="email" class="input" type="email" autocomplete="email"></label><label>Password<input id="pw" class="input" type="password" minlength="10" autocomplete="current-password"></label><div class="row"><button id="authBtn" onclick="authenticate()">Sign in</button><button id="switchBtn" onclick="toggleAuth()" style="background:#1a2944">Create account</button></div><p id="authError" class="error"></p></section>
<main id="app" class="hidden"><div class="hero"><div><div class="tag">YOUR WORKSPACE</div><h1 id="greeting">Welcome back.</h1><p class="muted">One focused space for the moments that matter.</p></div><div class="pill" id="aiStatus">Checking AI provider…</div></div>
<div class="grid"><article class="card"><div class="symbol">◉</div><h3>Interview Copilot</h3><p>Prepare grounded, interview-ready technical and behavioral responses.</p><button onclick="start('interview')">Start interview</button></article><article class="card"><div class="symbol">▣</div><h3>Meeting Copilot</h3><p>Organize discussion points, decisions and follow-up actions.</p><button onclick="start('meeting')">Start meeting</button></article><article class="card"><div class="symbol">⌘</div><h3>Coding Assistant</h3><p>Understand code, debug issues and reason through system design.</p><button onclick="start('coding')">Start coding</button></article></div>
<div class="panel"><div class="row" style="justify-content:space-between"><h2>Workspace</h2><button class="danger" onclick="logout()">Sign out</button></div><div class="tabs"><button class="active" data-tab="copilot" onclick="tab('copilot')">AI Copilot</button><button data-tab="documents" onclick="tab('documents')">Documents</button><button data-tab="history" onclick="tab('history')">Session history</button></div>
<section id="copilot"><div class="row"><select id="mode" class="input" style="max-width:210px"><option value="interview">Interview</option><option value="meeting">Meeting</option><option value="coding">Coding</option><option value="general">General assistant</option><option value="document">Document Q&A</option></select><select id="style" class="input" style="max-width:210px"><option value="interview-ready">Interview-ready</option><option value="concise">Concise</option><option value="detailed">Detailed</option><option value="technical">Technical</option><option value="STAR format">STAR format</option><option value="layman explanation">Layman explanation</option></select><button onclick="newSession()">New session</button></div><div id="activeSession" class="small">No active session — create one to save your conversation.</div><div id="docChoices" class="row"></div><textarea id="prompt" class="input" placeholder="Ask a question, paste an interviewer prompt, or describe the code you need help with…"></textarea><button id="askBtn" onclick="ask()">Generate response</button><div id="answer" class="answer hidden"></div><div class="notice">AI generation requires OPENAI_API_KEY on the server. HELPU never fabricates sample answers.</div></section>
<section id="documents" class="hidden"><p class="muted">Upload PDF, DOCX, TXT or Markdown files. Extracted text is stored privately in your account.</p><input id="file" type="file" class="input" accept=".pdf,.docx,.txt,.md"><button onclick="uploadDoc()">Upload document</button><div id="docs" class="list" style="margin-top:14px"></div></section>
<section id="history" class="hidden"><div id="sessions" class="list"></div></section></div><footer class="small" style="padding:22px 4px">HELPU · Your data is scoped to your account. Audio capture and desktop assistant are not enabled in this release.</footer></main></div>
<script>
let token=localStorage.getItem('helpu_token')||'',registerMode=false,sessionId=null,documents=[];
const el=id=>document.getElementById(id);
async function api(path,opts={}){const headers={...(opts.headers||{})};if(token)headers.Authorization='Bearer '+token;const r=await fetch('/api/v1'+path,{...opts,headers});let d=null;if(r.status!==204){try{d=await r.json()}catch{}}if(!r.ok)throw Error((d&&d.detail)||'Request failed ('+r.status+')');return d}
function toggleAuth(){registerMode=!registerMode;el('nameWrap').classList.toggle('hidden',!registerMode);el('authTitle').textContent=registerMode?'Create your account':'Welcome back.';el('authBtn').textContent=registerMode?'Create account':'Sign in';el('switchBtn').textContent=registerMode?'Sign in':'Create account';el('pw').autocomplete=registerMode?'new-password':'current-password';el('authError').textContent=''}
async function authenticate(){try{const body={email:el('email').value,password:el('pw').value};if(registerMode)body.full_name=el('name').value;const d=await fetch('/api/v1/auth/'+(registerMode?'register':'login'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const x=await d.json();if(!d.ok)throw Error(x.detail||'Unable to sign in');token=x.access_token;localStorage.setItem('helpu_token',token);await boot()}catch(e){el('authError').textContent=e.message}}
function logout(){token='';localStorage.removeItem('helpu_token');location.reload()}
async function boot(){if(!token)return;try{const u=await api('/auth/me'),d=await api('/dashboard/summary');el('auth').classList.add('hidden');el('app').classList.remove('hidden');el('greeting').textContent='Good to have you here, '+u.full_name.split(' ')[0]+'.';el('aiStatus').textContent=d.ai_provider_configured?'AI provider connected':'AI provider needs configuration';await loadSessions();await loadDocs()}catch(e){logout()}}
async function start(type){el('mode').value=type;await newSession(type)}
async function newSession(type){try{const kind=type||el('mode').value;const s=await api('/sessions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:'New '+kind+' session',session_type:kind})});sessionId=s.id;el('activeSession').textContent='Active session: '+s.title+' · #'+s.id;el('answer').classList.add('hidden');tab('copilot')}catch(e){alert(e.message)}}
async function ask(){const prompt=el('prompt').value.trim();if(!prompt)return;const btn=el('askBtn');btn.disabled=true;btn.textContent='Thinking…';el('answer').classList.remove('hidden');el('answer').textContent='Generating…';try{const ids=Array.from(document.querySelectorAll('.docpick:checked')).map(x=>Number(x.value));const d=await api('/ai/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:prompt,mode:el('mode').value,style:el('style').value,session_id:sessionId,document_ids:ids})});el('answer').textContent=d.answer;el('prompt').value='';await loadSessions()}catch(e){el('answer').textContent=e.message}finally{btn.disabled=false;btn.textContent='Generate response'}}
function tab(name){['copilot','documents','history'].forEach(x=>el(x).classList.toggle('hidden',x!==name));document.querySelectorAll('[data-tab]').forEach(x=>x.classList.toggle('active',x.dataset.tab===name));if(name==='history')loadSessions();if(name==='documents')loadDocs()}
function safe(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function loadSessions(){try{const a=await api('/sessions');el('sessions').innerHTML=a.length?a.map(s=>'<div class="item"><div><b>'+safe(s.title)+'</b><div class="small">'+safe(s.session_type)+' · '+new Date(s.created_at).toLocaleString()+'</div></div><div><button onclick="openSession('+s.id+')">Open</button> <button class="danger" onclick="removeSession('+s.id+')">Delete</button></div></div>').join(''):'<div class="empty">No saved sessions yet.</div>'}catch(e){el('sessions').textContent=e.message}}
async function openSession(id){try{const s=await api('/sessions/'+id);sessionId=id;el('mode').value=s.session_type;el('activeSession').textContent='Active session: '+s.title+' · #'+id;el('answer').classList.remove('hidden');el('answer').textContent=s.messages.map(m=>(m.role==='user'?'You':'HELPU')+': '+m.content).join('\n\n')||'No messages yet.';tab('copilot')}catch(e){alert(e.message)}}
async function removeSession(id){try{await api('/sessions/'+id,{method:'DELETE'});if(sessionId===id){sessionId=null;el('activeSession').textContent='No active session'}loadSessions()}catch(e){alert(e.message)}}
async function uploadDoc(){const f=el('file').files[0];if(!f)return;const fd=new FormData();fd.append('file',f);try{await api('/documents',{method:'POST',body:fd});el('file').value='';await loadDocs()}catch(e){alert(e.message)}}
async function loadDocs(){try{documents=await api('/documents');el('docs').innerHTML=documents.length?documents.map(d=>'<div class="item"><span>'+safe(d.filename)+' <small>('+d.characters+' chars)</small></span><button class="danger" onclick="removeDoc('+d.id+')">Delete</button></div>').join(''):'<div class="empty">No documents uploaded.</div>';el('docChoices').innerHTML=documents.map(d=>'<label class="doccheck"><input class="docpick" type="checkbox" value="'+d.id+'">'+safe(d.filename)+'</label>').join('')}catch(e){el('docs').textContent=e.message}}
async function removeDoc(id){try{await api('/documents/'+id,{method:'DELETE'});await loadDocs()}catch(e){alert(e.message)}}
if(token)boot();
</script></body></html>"""
