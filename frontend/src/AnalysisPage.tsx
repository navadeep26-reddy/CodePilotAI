import { useEffect, useState } from 'react';
import { AlertTriangle, Bug, Code2, Download, FileCode, RefreshCw, Sparkles } from 'lucide-react';
import { api, formatDate } from './api';
import type { Repo } from './api';

export type Finding = { path:string; line:number; column:number; code:string; severity:'high'|'medium'|'low'; message:string; recommendation:string; source:string };
export type Report = {
  id:string; repository:string; ref:string; commit:string; created_at:string; engine:string; score:number|null;
  counts:Record<'high'|'medium'|'low',number>; files:{path:string;lines:number;findings:number}[];
  candidate_count:number; ignored_count:number; unscanned_count:number; partial:boolean; tree_truncated:boolean;
  skipped:{path:string;reason:string}[]; findings:Finding[]; finding_total:number; findings_truncated:boolean;
  ai:{status:string;text:string|null;model:string|null};
};
type Status = {ai_configured:boolean;max_files:number};
function download(report:Report) {
  const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='codepilot-'+report.repository.replace('/','-')+'-'+report.commit.slice(0,7)+'.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export default function AnalysisPage({repos,reports,onReport,bugs,go}:{repos:Repo[];reports:Report[];onReport:(r:Report)=>void;bugs:boolean;go:(page:string)=>void}) {
  const [repo,setRepo]=useState(repos[0]?.full_name||'');
  const [ref,setRef]=useState(repos[0]?.default_branch||'main');
  const [ai,setAi]=useState(false);
  const [status,setStatus]=useState<Status|null>(null);
  const [selected,setSelected]=useState(reports[0]?.id||'');
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [severity,setSeverity]=useState('all');
  const [search,setSearch]=useState('');
  const [page,setPage]=useState(1);
  useEffect(()=>{api<Status>('/analysis/status').then(setStatus).catch(()=>setStatus(null));},[]);
  useEffect(()=>{if(!repo&&repos.length){setRepo(repos[0].full_name);setRef(repos[0].default_branch);}},[repo,repos]);
  const report=reports.find(r=>r.id===selected)||reports[0];
  const filtered=report?.findings.filter(f=>(!bugs||f.severity!=='low')&&(severity==='all'||f.severity===severity)&&(!search||(f.path+' '+f.code+' '+f.message).toLowerCase().includes(search.toLowerCase())))||[];
  const pages=Math.max(1,Math.ceil(filtered.length/20));
  const currentPage=Math.min(page,pages);
  async function scan(){
    setError('');setBusy(true);
    try{
      const result=await api<Report>('/analysis/run',{method:'POST',body:JSON.stringify({repository:repo,ref,use_ai:ai})});
      onReport(result);setSelected(result.id);setPage(1);
    }catch(e){setError((e as Error).message);}finally{setBusy(false);}
  }
  return <>
    <div className="page-heading"><div><h1>{bugs?'Bug detector':'Code review'}</h1><p>{bugs?'Explore potential correctness issues identified by Ruff.':'Analyze Python source on an immutable GitHub commit and review actionable findings.'}</p></div>{report&&<button className="secondary" onClick={()=>download(report)}><Download size={16}/>Export report</button>}</div>
    <section className="panel scan-panel">
      <h2>Run repository analysis</h2><p>Read-only Python static analysis. Up to {status?.max_files||10} files per run.</p>
      {repos.length?<form onSubmit={e=>{e.preventDefault();void scan();}} className="scan-form">
        <label>Repository<select aria-label="Analysis repository" disabled={busy} value={repo} onChange={e=>{setRepo(e.target.value);setRef(repos.find(r=>r.full_name===e.target.value)?.default_branch||'main');}} required>{repos.map(r=><option key={r.full_name}>{r.full_name}</option>)}</select></label>
        <label>Branch or commit<input aria-label="Analysis ref" disabled={busy} value={ref} onChange={e=>setRef(e.target.value)} required maxLength={250}/></label>
        <div className="ai-option"><label><input type="checkbox" checked={ai} disabled={!status?.ai_configured||busy} onChange={e=>setAi(e.target.checked)}/><Sparkles size={17}/>Include AI review</label><small>{status?.ai_configured?'Opt in to send limited public source excerpts and static findings to the server-configured model endpoint.':'AI model not configured. Ruff analysis works without a model or API key.'}</small></div>
        <button className="primary" disabled={busy||!repo||!ref.trim()}>{busy?<RefreshCw className="spin" size={17}/>:<Code2 size={17}/>} {busy?'Analyzing…':'Run analysis'}</button>
      </form>:<div className="empty"><FileCode size={32}/><p>Import a public repository before running an analysis.</p><button className="primary" onClick={()=>go('Repositories')}>Import repository</button></div>}
      {busy&&<div className="loading" role="status">Fetching the selected commit and checking Python files. This can take up to two minutes.</div>}
      {error&&<div className="error" role="alert">{error}</div>}
    </section>
    {report?<>
      <div className="section-heading review-history"><div><h2>Analysis report</h2><p>Saved reports in your workspace</p></div><select aria-label="Saved report" value={report.id} onChange={e=>{setSelected(e.target.value);setPage(1);}}>{reports.map(r=><option key={r.id} value={r.id}>{r.repository} · {r.ref} · {formatDate(r.created_at)} · {new Date(r.created_at).toLocaleTimeString()}</option>)}</select></div>
      <div className="metrics review-metrics">
        <section className="panel metric"><span>Sample quality score</span><strong>{report.score===null?'N/A':report.score+'/100'}</strong><small>Static heuristic</small></section>
        <section className="panel metric"><span>High severity</span><strong className="severity-high">{report.counts.high}</strong><small>Potential correctness issues</small></section>
        <section className="panel metric"><span>Medium / Low</span><strong>{report.counts.medium} / {report.counts.low}</strong><small>Warnings and improvements</small></section>
        <section className="panel metric"><span>Python files scanned</span><strong>{report.files.length}/{report.candidate_count}</strong><small>{report.partial?'Partial coverage':'Eligible files covered'}</small></section>
      </div>
      <section className="panel review-summary"><h2>{report.repository}</h2><p>{report.ref} · commit <code>{report.commit.slice(0,12)}</code> · {report.engine} · {formatDate(report.created_at)}</p>
        <p>Score starts at 100 and subtracts 8 points per high, 3 per medium and 1 per low finding (minimum 0). No score is generated without scanned files. It describes the scanned sample only.</p>
        {report.partial&&<div className="notice"><AlertTriangle size={18}/><div><b>Limited scan coverage</b><p>{report.unscanned_count} eligible files unscanned, {report.ignored_count} ignored.{report.tree_truncated?' GitHub returned a truncated tree.':''} Results do not represent the entire repository.</p></div></div>}
        <details><summary>Scanned files and exclusions</summary><ul>{report.files.map(f=><li key={f.path}><code>{f.path}</code> · {f.lines} lines · {f.findings} findings</li>)}{report.skipped.map(f=><li key={f.path}>{f.path} · {f.reason}</li>)}</ul></details>
      </section>
      <section className="panel findings-panel"><div className="panel-title"><div><h2>{bugs?'Potential bugs':'Static findings'}</h2><p>{filtered.length} visible findings · {report.finding_total} total diagnostics</p></div><Bug size={20}/></div>
        <div className="toolbar"><label className="input-wrap"><input aria-label="Filter findings" placeholder="Filter by file, rule or message" value={search} onChange={e=>{setSearch(e.target.value);setPage(1);}}/></label><select aria-label="Finding severity" value={severity} onChange={e=>{setSeverity(e.target.value);setPage(1);}}><option value="all">All severities</option><option value="high">High</option><option value="medium">Medium</option>{!bugs&&<option value="low">Low</option>}</select></div>
        {report.findings_truncated&&<p className="muted">Showing the first 500 diagnostics, ordered by severity. Counts include all diagnostics.</p>}
        {filtered.length?<div className="findings-list">{filtered.slice((currentPage-1)*20,currentPage*20).map((f,i)=><article key={f.path+':'+f.line+':'+f.column+':'+f.code+':'+i}><div className="finding-title"><span className={'severity-tag severity-'+f.severity}>{f.severity}</span><code>{f.code}</code><a href={'https://github.com/'+report.repository+'/blob/'+report.commit+'/'+f.path.split('/').map(encodeURIComponent).join('/')+'#L'+f.line} target="_blank" rel="noreferrer">{f.path}:{f.line}:{f.column}</a></div><b>{f.message}</b><p>{f.recommendation}</p></article>)}</div>:<div className="empty"><p>{report.files.length?'No findings match the current filter.':'No eligible Python source was scanned.'}</p></div>}
        {pages>1&&<div className="pagination"><button className="secondary" disabled={currentPage===1} onClick={()=>setPage(currentPage-1)}>Previous</button><span>Page {currentPage} of {pages}</span><button className="secondary" disabled={currentPage===pages} onClick={()=>setPage(currentPage+1)}>Next</button></div>}
      </section>
      {!bugs&&<section className="panel ai-review"><div className="panel-title"><div><h2>AI review</h2><p>Advisory model feedback, independent of the static quality score.</p></div><Sparkles size={20}/></div>{report.ai.status==='completed'?<><p>Model: {report.ai.model}</p><pre>{report.ai.text}</pre></>:<p>{report.ai.status==='failed'?'Model request failed. Your static report is saved.':report.ai.status==='unconfigured'?'Model is not configured.':report.ai.status==='no_source'?'No source files were scanned.':'AI review was not requested for this scan.'}</p>}</section>}
    </>:<section className="panel"><div className="empty"><Code2 size={32}/><h3>No analysis reports yet</h3><p>Run a scan to see findings and a quality score.</p></div></section>}
  </>;
}
