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
 return """<!doctype html><html><head><meta name=viewport content='width=device-width,initial-scale=1'><title>HELPU</title><style>body{margin:0;background:#090e1b;color:#edf2ff;font:16px system-ui}.wrap{max-width:1050px;margin:45px auto;padding:20px}.brand{font-size:24px;font-weight:800;color:#9db1ff}.card{background:#121d31;border:1px solid #293a59;border-radius:18px;padding:22px;margin:16px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}input,textarea,select{width:100%;box-sizing:border-box;background:#0a1323;color:white;border:1px solid #344461;border-radius:9px;padding:12px;margin:7px 0}button{background:linear-gradient(100deg,#6488ff,#9a79ef);border:0;color:white;border-radius:9px;padding:12px 17px;cursor:pointer;font-weight:700}.muted{color:#9cabc4}pre{white-space:pre-wrap;line-height:1.6}</style></head><body><div class=wrap><div class=brand>✦ HELPU</div><h1>Your intelligent work companion.</h1><p class=muted>Interview preparation · Meeting intelligence · Coding assistance</p><div class=card id=auth><h2>Sign in / Create account</h2><input id=name placeholder='Full name (registration)'><input id=email type=email placeholder='Email'><input id=pw type=password placeholder='Password (10+ characters)'><button onclick=go('login')>Sign in</button> <button onclick=go('register')>Create account</button><p id=err class=muted></p></div><div id=work hidden><div class=grid><div class=card><h3>Interview Copilot</h3><p class=muted>Grounded interview answer suggestions.</p></div><div class=card><h3>Meeting Copilot</h3><p class=muted>Key points, decisions and action items.</p></div><div class=card><h3>Coding Assistant</h3><p class=muted>Code explanations and debugging.</p></div></div><div class=card><h2>Ask HELPU</h2><select id=mode><option>interview</option><option>meeting</option><option>coding</option><option>document</option><option>general</option></select><textarea id=q rows=5 placeholder='Enter a question or meeting topic…'></textarea><button onclick=ask()>Generate response</button><pre id=answer></pre><p class=muted>AI responses require OPENAI_API_KEY configured by the administrator.</p></div><button onclick='localStorage.clear();location.reload()'>Sign out</button></div></div><script>let t=localStorage.getItem('helpu_token')||'';async function req(p,o={}){o.headers={...(o.headers||{}),...(t?{Authorization:'Bearer '+t}:{})};let r=await fetch('/api/v1'+p,o),d=r.status===204?null:await r.json();if(!r.ok)throw Error(d.detail||'Request failed');return d}async function go(a){try{let d=await req('/auth/'+a,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:email.value,password:pw.value,full_name:name.value})});t=d.access_token;localStorage.setItem('helpu_token',t);boot()}catch(e){err.textContent=e.message}}async function boot(){if(!t)return;try{let u=await req('/auth/me');auth.hidden=true;work.hidden=false}catch(e){localStorage.clear();t=''}}async function ask(){answer.textContent='Working…';try{let d=await req('/ai/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:q.value,mode:mode.value})});answer.textContent=d.answer}catch(e){answer.textContent=e.message}}boot()</script></body></html>"""
