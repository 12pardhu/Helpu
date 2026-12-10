import { useMemo, useState } from "react";
import "./LandingPage.css";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowRight, AudioLines, BrainCircuit, Check, ChevronDown, Code2, Eye,
  FileText, Headphones, LockKeyhole, Mic2, Monitor, Play, ShieldCheck,
  Sparkles, Users, Video, Zap
} from "lucide-react";

type Props = { onGetStarted: () => void; onSignIn: () => void };
const spring = { type: "spring" as const, stiffness: 300, damping: 30 };
const useCases = {
  Meetings: {
    label: "Live meeting copilot", transcript: ["Maya: We need to move the launch date by two weeks.", "You: What are the main risks if we keep the original date?", "Maya: QA coverage and the vendor handoff are the biggest concerns."],
    answer: "The two biggest launch risks are incomplete QA coverage and a delayed vendor handoff. A two-week extension gives the team time to close both gaps before release.",
    tag: "Meeting summary"
  },
  Interviews: {
    label: "Interview copilot", transcript: ["Interviewer: Tell me about a challenging project you worked on.", "You: I led a migration that had a strict uptime requirement.", "Interviewer: What was the biggest technical challenge?"],
    answer: "The biggest challenge was migrating services without interrupting customer traffic. I introduced a phased rollout, added health checks and validated each cutover before moving the next service.",
    tag: "Interview-ready · STAR"
  },
  "Sales Calls": {
    label: "Sales conversation copilot", transcript: ["Prospect: We already have a tool for this.", "You: What is working well with your current setup?", "Prospect: Reporting is good, but follow-up is still manual."],
    answer: "Acknowledge their reporting strength, then explore the manual follow-up workflow. Ask how much time the team spends on it and whether missed follow-ups affect conversion.",
    tag: "Suggested response"
  },
  Coding: {
    label: "Technical interview copilot", transcript: ["Interviewer: How would you find the longest substring without repeating characters?", "You: I would use a sliding window and a map of last-seen indexes."],
    answer: "Use a sliding window with two pointers. Move the left boundary past a repeated character, update each character's last-seen index, and track the maximum window length. Time: O(n), space: O(min(n, alphabet)).",
    tag: "Approach · Complexity"
  },
  Research: {
    label: "Research copilot", transcript: ["You: Compare the trade-offs of vector search and keyword search.", "Notes: Retrieval quality, explainability, latency, operational cost."],
    answer: "Keyword search is precise for known terms and easier to explain. Vector search captures semantic similarity but depends on embedding quality. A hybrid retriever can combine both strengths.",
    tag: "Evidence-led insight"
  }
};
const cases = Object.keys(useCases) as Array<keyof typeof useCases>;
const painPoints = [
  ["01", "Context gets lost", "Repeating your background and switching between tabs breaks your flow.", "MessageSquare"],
  ["02", "Answers arrive too late", "Searching notes while someone waits makes every conversation harder.", "Clock"],
  ["03", "Generic AI responses", "Without your resume, documents or meeting context, answers miss the point.", "FileQuestion"],
  ["04", "Too many disconnected tools", "Audio, notes, documents and follow-ups live in separate places.", "Layers"]
];
const faqs = [
  ["What is HELPU?", "HELPU is an AI copilot for interviews, meetings, coding conversations and research. It can use the context you choose to provide more relevant answers."],
  ["Can I use my resume and job description as context?", "Yes. Upload your resume and job description, then select the documents you want HELPU to use in your Copilot session."],
  ["Does HELPU listen to my meetings automatically?", "No. Audio and screen capture are user-controlled. You choose when to start and stop capture, and can review the active capture status."],
  ["Does HELPU have a free plan?", "Yes. You can create a free account. Usage allowances and available capabilities are shown in your workspace."],
  ["Can I use HELPU on desktop?", "HELPU includes a Windows desktop companion. macOS packaging is being prepared; device-level support should be checked before distribution."],
  ["Are AI answers always correct?", "No AI system is perfect. HELPU can show document sources when available, but you should verify important facts before relying on an answer."]
];
export default function LandingPage({ onGetStarted, onSignIn }: Props) {
  const [activeCase, setActiveCase] = useState<keyof typeof useCases>("Interviews");
  const [split, setSplit] = useState(54);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const active = useCases[activeCase];
  const previewRows = useMemo(() => active.transcript, [active]);
  return <div className="landing">
    <div className="ambient ambient-one"/><div className="ambient ambient-two"/>
    <header className="landing-nav">
      <a className="landing-brand" href="#top" aria-label="HELPU home"><span className="landing-brand-icon"><BrainCircuit size={21}/></span><span>HELPU<small>AI WORK COPILOT</small></span></a>
      <nav className="landing-links"><a href="#how-it-works">How it works</a><a href="#features">Features</a><a href="#comparison">Comparison</a><a href="#pricing">Pricing</a><a href="#faq">FAQ</a></nav>
      <div className="landing-nav-actions"><button className="nav-signin" onClick={onSignIn}>Sign in</button><button className="pill-button primary-cta nav-cta" onClick={onGetStarted}>Try free <ArrowRight size={15}/></button></div>
    </header>
    <main id="top">
      <section className="hero-section">
        <motion.div className="hero-copy" initial={{opacity:0,y:18}} animate={{opacity:1,y:0}} transition={spring}>
          <div className="status-pill"><span className="status-pulse"/> Real-time AI assistant <span className="status-separator"/> Free tier available</div>
          <h1>Stay in the moment.<br/><span>Let HELPU handle the context.</span></h1>
          <p className="hero-subtitle">Your AI copilot for interviews, meetings and technical conversations. Get clear, context-aware help without losing your flow.</p>
          <div className="hero-actions"><button className="pill-button primary-cta" onClick={onGetStarted}>Get started free <ArrowRight size={17}/></button><a className="pill-button glass-cta" href="#live-preview"><Play size={15}/> Explore the live preview</a></div>
          <div className="hero-proof"><span><ShieldCheck size={15}/> You control capture</span><span><LockKeyhole size={15}/> Private workspace</span><span><Zap size={15}/> Streaming responses</span></div>
        </motion.div>
        <motion.div className="preview-wrap" id="live-preview" initial={{opacity:0,y:26,scale:.98}} animate={{opacity:1,y:0,scale:1}} transition={{...spring,delay:.08}}>
          <div className="preview-glow"/>
          <div className="preview-window glass-surface">
            <div className="preview-topbar"><div className="window-dots"><i/><i/><i/></div><div className="preview-title"><span className="tiny-live-dot"/> HELPU LIVE COPILOT</div><span className="preview-lock"><LockKeyhole size={13}/> Private preview</span></div>
            <div className="case-switcher">{cases.map(item=><button key={item} onClick={()=>setActiveCase(item)} className={activeCase===item?"case-pill active":"case-pill"}>{item}</button>)}</div>
            <div className="preview-content">
              <div className="transcript-pane"><div className="pane-label"><span><AudioLines size={15}/> LIVE TRANSCRIPT</span><span className="listening-chip">Listening</span></div><AnimatePresence mode="wait"><motion.div key={activeCase} className="transcript-lines" initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-6}} transition={{duration:.18}}>{previewRows.map((line,i)=><p key={i}><b>{line.split(":")[0]}:</b> {line.split(":").slice(1).join(":").trim()}</p>)}</motion.div></AnimatePresence><div className="waveform">{Array.from({length: thirty()},(_,i)=><i key={i} style={{height:(9+(i*7)%23)+"px"}}/>)}</div><div className="transcript-foot"><span><span className="tiny-live-dot"/> Capture is user-controlled</span><span>00:24</span></div></div>
              <div className="answer-pane"><div className="pane-label"><span><Sparkles size={15}/> HELPU RESPONSE</span><span className="instant-chip">Ready</span></div><AnimatePresence mode="wait"><motion.div key={activeCase+"answer"} className="answer-preview-card" initial={{opacity:0,x:10}} animate={{opacity:1,x:0}} exit={{opacity:0,x:-8}} transition={{duration:.2}}><span className="answer-type">{active.tag}</span><p>{active.answer}</p><div className="answer-card-foot"><span><Check size={13}/> Context-aware draft</span><span>Just now</span></div></motion.div></AnimatePresence><div className="answer-tools"><span><FileText size={13}/> Selected context</span><span>Resume · Job description</span></div></div>
            </div>
            <div className="preview-bottom"><span><ShieldCheck size={14}/> Demo content — no recording is active</span><span>Built for real conversations <ArrowRight size={13}/></span></div>
          </div>
        </motion.div>
      </section>
      <section className="trust-strip"><span>ONE WORKSPACE FOR</span><b><Mic2 size={16}/> Interviews</b><b><Headphones size={16}/> Meetings</b><b><Code2 size={16}/> Technical work</b><b><Users size={16}/> Teams</b></section>
      <section className="section-block pain-section"><div className="section-heading"><span className="eyebrow-pill">THE PROBLEM</span><h2>Great conversations shouldn't feel like multitasking.</h2><p>Too much context switching gets between you and your best work.</p></div><div className="pain-grid">{painPoints.map((item,i)=><motion.article className="pain-card glass-surface" key={item[0]} whileHover={{y:-5}} transition={spring}><span className="pain-number">{item[0]}</span><span className="pain-icon"><Sparkles size={17}/></span><h3>{item[1]}</h3><p>{item[2]}</p></motion.article>)}</div></section>
      <section className="section-block privacy-section"><div className="privacy-copy"><span className="eyebrow-pill">PRIVACY BY DESIGN</span><h2>Your screen.<br/>Your choice.</h2><p>Capture stays visible and user-controlled. Start, pause and stop screen sharing whenever you choose.</p><div className="privacy-checks"><span><Check size={15}/> Explicit capture controls</span><span><Check size={15}/> Clear recording status</span><span><Check size={15}/> Stop sharing instantly</span></div></div><div className="privacy-demo glass-surface"><div className="privacy-labels"><span>Visible to you</span><span>Shared screen view</span></div><div className="privacy-stage"><div className="privacy-before"><div className="fake-app-bar"><span/> Workspace preview</div><div className="fake-app-content"><div className="fake-sidebar"/><div className="fake-work"><div className="fake-line long"/><div className="fake-line"/><div className="fake-line short"/><div className="fake-card"/></div></div></div><div className="privacy-after" style={{clipPath:"inset(0 0 0 "+split+"%)"}}><div className="fake-overlay"><span className="landing-brand-icon"><BrainCircuit size={18}/></span><b>HELPU Copilot</b><small>Private assistant window</small><span className="overlay-state"><Eye size={13}/> Visible only in this preview</span></div></div><input aria-label="Adjust privacy comparison split" className="privacy-range" type="range" min="0" max="100" value={split} onChange={e=>setSplit(Number(e.target.value))}/><div className="privacy-divider" style={{left:split+"%"}}><span>↔</span></div></div><p className="privacy-caption">Illustrative privacy comparison. Actual screen-sharing visibility depends on the app and capture configuration.</p></div></section>
      <section className="section-block" id="features"><div className="section-heading"><span className="eyebrow-pill">CAPABILITIES</span><h2>Everything you need.<br/><span>Nothing pulling you away.</span></h2><p>One assistant that understands the work in front of you.</p></div><div className="bento-grid">
        <motion.article className="bento-card bento-large glass-surface" whileHover={{y:-4}} transition={spring}><div className="bento-copy"><span className="feature-icon"><BrainCircuit size={20}/></span><span className="feature-kicker">01 · CONTEXT AWARENESS</span><h3>Answers grounded in your world.</h3><p>Bring your resume, job description, notes and selected knowledge into the same conversation.</p></div><div className="context-stack"><div className="context-file"><FileText size={16}/><span><b>Resume.pdf</b><small>Skills · Projects · Experience</small></span><Check size={15}/></div><div className="context-file"><FileText size={16}/><span><b>Job description.docx</b><small>Requirements · Responsibilities</small></span><Check size={15}/></div><div className="context-match"><Sparkles size={15}/> Context ready for HELPU</div></div></motion.article>
        <motion.article className="bento-card glass-surface" whileHover={{y:-4}} transition={spring}><span className="feature-icon"><Zap size={20}/></span><span className="feature-kicker">02 · RESPONSE MODES</span><h3>Say it your way.</h3><p>Choose interview-ready, STAR, concise, detailed or technical responses for the moment.</p><div className="mode-chips"><span>STAR</span><span>Concise</span><span>Technical</span><span>Detailed</span></div></motion.article>
        <motion.article className="bento-card glass-surface" whileHover={{y:-4}} transition={spring}><span className="feature-icon"><Eye size={20}/></span><span className="feature-kicker">03 · SCREEN VISION</span><h3>Make the visible context useful.</h3><p>Share a screen or window intentionally. HELPU can analyze selected frames and explain what is visible.</p><div className="screen-mock"><div/><div/><div/><span><Monitor size={14}/> Screen context</span></div></motion.article>
        <motion.article className="bento-card glass-surface" whileHover={{y:-4}} transition={spring}><span className="feature-icon"><AudioLines size={20}/></span><span className="feature-kicker">04 · LIVE AUDIO</span><h3>Stay with the conversation.</h3><p>Use live transcription and question detection with clear capture status and stop controls.</p><div className="audio-mock"><div className="audio-bars">{Array.from({length:22},(_,i)=><i key={i} style={{height:(8+(i*11)%24)+"px"}}/>)}</div><span><span className="tiny-live-dot"/> Live capture controls</span></div></motion.article>
      </div></section>
      <section className="section-block" id="how-it-works"><div className="section-heading"><span className="eyebrow-pill">GET STARTED</span><h2>From setup to support<br/>in three simple steps.</h2></div><div className="steps-grid"><div className="step-connector"/>{[["01","Choose your mode","Start with an interview, meeting, coding or research session."],["02","Add your context","Upload your resume, job description or relevant documents."],["03","Launch live assist","Ask a question or enable the capture you choose to use."]].map((step,i)=><motion.article key={step[0]} className="step-card glass-surface" whileHover={{y:-4}} transition={spring}><span className="step-index">{step[0]}</span><div className="step-icon">{i===0?<Sparkles size={20}/>:i===1?<FileText size={20}/>:<Headphones size={20}/>}</div><h3>{step[1]}</h3><p>{step[2]}</p></motion.article>)}</div></section>
      <section className="section-block comparison-section" id="comparison"><div className="section-heading"><span className="eyebrow-pill">WHY HELPU</span><h2>More than a single-purpose assistant.</h2><p>A practical comparison of workflows, not an unsupported claim about every competitor.</p></div><div className="comparison-card glass-surface"><div className="comparison-scroll"><table><thead><tr><th>Capability</th><th className="highlight-col">HELPU</th><th>Generic AI chat</th><th>Meeting notes app</th><th>Manual prep</th></tr></thead><tbody>{[["Resume + JD context",true,false,false,true],["Live audio transcription",true,false,true,false],["Screen-aware assistance",true,false,false,false],["STAR response style",true,false,false,true],["Meeting summaries + actions",true,false,true,false],["Reusable knowledge collections",true,false,false,true],["Shared team workspace",true,false,true,true],["User-controlled capture",true,false,true,true]].map(row=><tr key={String(row[0])}><td>{row[0]}</td>{row.slice(1).map((value,i)=><td key={i} className={i===0?"highlight-col":""}>{value?<Check className="table-check" size={18}/>:<span className="table-dash">—</span>}</td>)}</tr>)}</tbody></table></div></div></section>
      <section className="section-block pricing-section" id="pricing"><div className="section-heading"><span className="eyebrow-pill">SIMPLE PLANS</span><h2>Start free. Grow when you're ready.</h2><p>Explore HELPU without a payment card. Current limits are visible in your workspace.</p></div><div className="pricing-grid">
        <article className="price-card glass-surface"><span className="plan-name">FREE</span><h3>$0<span>/ forever</span></h3><p>Try the core HELPU experience.</p><ul><li><Check/> Free monthly AI allowance</li><li><Check/> Interview and meeting copilot</li><li><Check/> Resume and document context</li><li><Check/> Session history</li></ul><button className="pill-button glass-cta full-width" onClick={onGetStarted}>Create free account</button></article>
        <article className="price-card popular glass-surface"><span className="popular-badge">MOST POPULAR</span><span className="plan-name">PRO</span><h3>Coming soon</h3><p>For people who use HELPU every day.</p><ul><li><Check/> Higher configurable usage</li><li><Check/> Expanded audio credits</li><li><Check/> Advanced workflows</li><li><Check/> Priority product updates</li></ul><button className="pill-button primary-cta full-width" onClick={onGetStarted}>Join the free beta <ArrowRight size={15}/></button></article>
        <article className="price-card glass-surface"><span className="plan-name">ENTERPRISE</span><h3>Let's talk</h3><p>For teams building a shared workflow.</p><ul><li><Check/> Team workspaces</li><li><Check/> Shared documents and sessions</li><li><Check/> Role-based collaboration</li><li><Check/> Configurable usage policies</li></ul><button className="pill-button glass-cta full-width" onClick={onGetStarted}>Explore team features</button></article>
      </div></section>
      <section className="section-block testimonials-section"><div className="section-heading"><span className="eyebrow-pill">BUILT FOR REAL WORK</span><h2>A calmer way to think on your feet.</h2><p>Product principles, not invented customer testimonials.</p></div><div className="testimonial-grid"><article className="testimonial-card glass-surface"><span className="quote-mark">“</span><p>Keep the answer focused on the question, not a wall of generated text.</p><b>Interview-ready by design</b><small>Product principle</small></article><article className="testimonial-card glass-surface"><span className="quote-mark">“</span><p>Your resume and documents should inform the answer—not be replaced by guesses.</p><b>Grounded in your context</b><small>Product principle</small></article><article className="testimonial-card glass-surface"><span className="quote-mark">“</span><p>Capture should always be visible, intentional and easy to stop.</p><b>Privacy stays in your hands</b><small>Product principle</small></article></div></section>
      <section className="section-block faq-section" id="faq"><div className="section-heading"><span className="eyebrow-pill">FAQ</span><h2>Good questions. Clear answers.</h2></div><div className="faq-card glass-surface">{faqs.map((faq,i)=><div className="faq-item" key={faq[0]}><button aria-expanded={openFaq===i} onClick={()=>setOpenFaq(openFaq===i?null:i)}><span>{faq[0]}</span><ChevronDown className={openFaq===i?"faq-chevron open": "faq-chevron"}/></button><AnimatePresence initial={false}>{openFaq===i&&<motion.div className="faq-answer" initial={{height:0,opacity:0}} animate={{height:"auto",opacity:1}} exit={{height:0,opacity:0}} transition={{duration:.22}}><p>{faq[1]}</p></motion.div>}</AnimatePresence></div>)}</div></section>
      <section className="bottom-cta"><div><span className="eyebrow-pill light">YOUR NEXT CONVERSATION STARTS HERE</span><h2>Be present. Be prepared.<br/>Bring HELPU along.</h2><p>One calm workspace for the moments that matter.</p></div><button className="pill-button white-cta" onClick={onGetStarted}>Get started for free <ArrowRight size={16}/></button></section>
    </main>
    <footer className="landing-footer"><a className="landing-brand" href="#top"><span className="landing-brand-icon"><BrainCircuit size={19}/></span><span>HELPU<small>AI WORK COPILOT</small></span></a><span>© {new Date().getFullYear()} HELPU · Your work, with more clarity.</span><div><a href="#features">Features</a><a href="#faq">Privacy & FAQ</a><button onClick={onSignIn}>Sign in</button></div></footer>
  </div>;
}
function thirty(){return 30;}
