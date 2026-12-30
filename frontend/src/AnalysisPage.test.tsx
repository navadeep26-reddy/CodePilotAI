// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { useState } from 'react';
import AnalysisPage from './AnalysisPage';
import type { Report } from './AnalysisPage';
import type { Repo } from './api';

const repo:Repo={owner:'demo',name:'example',full_name:'demo/example',description:null,language:'Python',stars:0,forks:0,updated_at:null,default_branch:'main',visibility:'public',url:'https://github.com/demo/example'};
const report:Report={id:'report1',repository:'demo/example',ref:'main',commit:'a'.repeat(40),created_at:'2026-01-01T00:00:00Z',engine:'Ruff',score:91,counts:{high:1,medium:0,low:1},files:[{path:'app.py',lines:2,findings:2}],candidate_count:2,ignored_count:0,unscanned_count:1,partial:true,tree_truncated:false,skipped:[],finding_total:2,findings_truncated:false,findings:[
  {path:'app.py',line:2,column:7,code:'F821',severity:'high',message:'Undefined name missing',recommendation:'Define the name',source:'ruff'},
  {path:'app.py',line:1,column:1,code:'F401',severity:'low',message:'Unused import',recommendation:'Remove unused import',source:'ruff'}
],ai:{status:'not_requested',text:null,model:null}};
function response(data:unknown,status=200){return Promise.resolve(new Response(JSON.stringify(data),{status}));}
function Workspace(){const [reports,setReports]=useState<Report[]>([]);return <AnalysisPage repos={[repo]} reports={reports} onReport={r=>setReports([r])} bugs={false} go={()=>{}}/>;}
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
describe('Analysis workflow',()=>{
  it('runs a static analysis, displays report and filters findings',async()=>{
    vi.stubGlobal('fetch',vi.fn((url:string)=>url.endsWith('/status')?response({ai_configured:false,max_files:10}):response(report)));
    render(<Workspace/>);
    await screen.findByText(/AI model not configured/);
    fireEvent.click(screen.getByRole('button',{name:'Run analysis'}));
    await screen.findByText('91/100');
    expect(screen.getByText('Undefined name missing')).toBeTruthy();
    expect(screen.getByText('Limited scan coverage')).toBeTruthy();
    expect(screen.getByText('AI review was not requested for this scan.')).toBeTruthy();
    fireEvent.change(screen.getByRole('combobox',{name:'Finding severity'}),{target:{value:'high'}});
    expect(screen.queryByText('Unused import')).toBeNull();
    expect(screen.getByRole('button',{name:'Export report'})).toBeTruthy();
  });
  it('bug detector only shows potential correctness findings',()=>{
    vi.stubGlobal('fetch',vi.fn(()=>response({ai_configured:false,max_files:10})));
    render(<AnalysisPage repos={[repo]} reports={[report]} onReport={()=>{}} bugs go={()=>{}}/>);
    expect(screen.getByText('Undefined name missing')).toBeTruthy();
    expect(screen.queryByText('Unused import')).toBeNull();
  });
  it('handles AI opt-in and errors',async()=>{
    vi.stubGlobal('fetch',vi.fn((url:string)=>url.endsWith('/status')?response({ai_configured:true,max_files:10}):response({detail:'Rate limit reached'},429)));
    render(<Workspace/>);
    const checkbox=screen.getByRole('checkbox',{name:'Include AI review'});
    await waitFor(()=>expect((checkbox as HTMLInputElement).disabled).toBe(false));
    fireEvent.click(checkbox);
    fireEvent.click(screen.getByRole('button',{name:'Run analysis'}));
    expect((await screen.findByRole('alert')).textContent).toContain('Rate limit reached');
    expect(vi.mocked(fetch).mock.calls.some(([url,options])=>String(url).endsWith('/run')&&JSON.parse(String(options?.body)).use_ai===true)).toBe(true);
  });
});
