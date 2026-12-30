// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { filterRepos } from './api';
import type { Repo } from './api';

const repo:Repo = {owner:'octocat',name:'Hello-World',full_name:'octocat/Hello-World',description:'Example project',language:'Python',stars:42,forks:3,updated_at:'2026-01-01T00:00:00Z',default_branch:'main',visibility:'public',url:'https://github.com/octocat/Hello-World'};
let saved:Repo[];
function response(data:unknown,status=200){return Promise.resolve(new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json'}}));}
beforeEach(()=>{
  saved=[];
  vi.stubGlobal('fetch',vi.fn((url:string,options?:RequestInit)=>{
    if(url==='/api/health')return response({status:'ok'});
    if(url==='/api/auth/status')return response({configured:false,connected:false,user:null});
    if(url==='/api/repositories')return response(saved);
    if(url==='/api/analysis/reports')return response([]);
    if(url==='/api/analysis/status')return response({ai_configured:false,max_files:10});
    if(url==='/api/repositories/import'){if(JSON.parse(String(options?.body)).repository==='bad')return response({detail:'Invalid repository'},422);saved=[repo];return response(repo);}
    if(url.includes('/branches'))return response({items:['main','develop'],has_more:false});
    if(url.includes('/tree'))return response([{name:'main.py',path:'main.py',type:'file',size:10}]);
    if(url.includes('/file'))return response({name:'main.py',path:'main.py',size:10,text:'print("hello")',reason:null});
    if(url.includes('/readme'))return response({name:'README.md',path:'README.md',size:10,text:'# Hello',reason:null});
    if(url.includes('/commits'))return response({items:[{sha:'abc123456',message:'Initial commit',author:'Octocat',date:'2026-01-01'}],has_more:false});
    if(url.startsWith('/api/search'))return response({items:[repo],has_more:false});
    if(options?.method==='DELETE'){saved=[];return response({removed:true});}
    return response({detail:'Unexpected request'},500);
  }));
});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});

describe('Day 1 workspace',()=>{
  it('renders the dashboard with real empty state and no artificial analysis',async()=>{
    render(<App/>);await screen.findByText('Backend connected');
    expect(screen.getByRole('heading',{name:'Developer dashboard'})).toBeTruthy();
    expect(screen.getAllByText('Not analyzed')).toHaveLength(2);
    expect(screen.getByText('Your workspace is empty')).toBeTruthy();
  });
  it('imports a repository and opens its files, README and commits',async()=>{
    render(<App/>);await screen.findByText('Backend connected');
    fireEvent.click(screen.getByRole('button',{name:'Repositories'}));
    fireEvent.change(screen.getByRole('textbox',{name:'Repository URL'}),{target:{value:repo.url}});
    fireEvent.click(screen.getByRole('button',{name:'Import'}));
    await screen.findByRole('heading',{name:repo.full_name});
    fireEvent.click(await screen.findByRole('button',{name:/main.py/}));
    await screen.findByText('print("hello")');
    fireEvent.click(screen.getByRole('button',{name:'README'}));
    await screen.findByText('# Hello');
    fireEvent.click(screen.getByRole('button',{name:'Commits'}));
    await screen.findByText('Initial commit');
    fireEvent.change(screen.getByRole('combobox',{name:'Branch'}),{target:{value:'develop'}});
    await waitFor(()=>expect(vi.mocked(fetch).mock.calls.some(([url])=>String(url).includes('ref=develop'))).toBe(true));
  });
  it('shows API error on invalid import',async()=>{
    render(<App/>);await screen.findByText('Backend connected');
    fireEvent.click(screen.getByRole('button',{name:'Repositories'}));
    fireEvent.change(screen.getByRole('textbox',{name:'Repository URL'}),{target:{value:'bad'}});
    fireEvent.click(screen.getByRole('button',{name:'Import'}));
    await screen.findByRole('alert');
    expect(screen.getByRole('alert').textContent).toContain('Invalid repository');
  });
  it('shows OAuth configuration status and future-day modules honestly',async()=>{
    render(<App/>);await screen.findByText('Backend connected');
    fireEvent.click(screen.getByRole('button',{name:'Settings'}));
    expect(screen.getByText('OAuth configuration required')).toBeTruthy();
    fireEvent.click(screen.getByRole('button',{name:/Security Scanner/}));
    expect(screen.getByText('Scheduled for Day 3')).toBeTruthy();
  });
  it('searches and filters actual repository data',async()=>{
    saved=[repo];render(<App/>);await screen.findByText('Backend connected');
    fireEvent.click(screen.getByRole('button',{name:'Repositories'}));
    await screen.findByText(repo.full_name);
    fireEvent.change(screen.getByRole('textbox',{name:'Filter repositories'}),{target:{value:'nonexistent'}});
    expect(screen.getByText('No matching repositories')).toBeTruthy();
    fireEvent.click(screen.getByRole('button',{name:'Discover public repos'}));
    fireEvent.change(screen.getByRole('textbox',{name:'Search GitHub'}),{target:{value:'hello'}});
    fireEvent.click(screen.getByRole('button',{name:'Search GitHub'}));
    await screen.findByText(repo.full_name);
    expect(filterRepos([repo],'hello','Python','stars')).toEqual([repo]);
  });
});
