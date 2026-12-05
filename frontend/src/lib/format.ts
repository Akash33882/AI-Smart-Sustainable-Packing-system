import type {Dict} from './types';
export const isDict=(x:unknown):x is Dict=>typeof x==='object'&&x!==null&&!Array.isArray(x);
export const num=(x:unknown):number|null=>typeof x==='number'&&Number.isFinite(x)?x:null;
export const label=(s:string)=>s.replace(/_/g,' ').replace(/^./,x=>x.toUpperCase());
export const text=(x:unknown):string=>x==null?'Not available':typeof x==='string'?x:typeof x==='number'||typeof x==='boolean'?String(x):Array.isArray(x)?x.map(text).join(' · ')||'Not available':isDict(x)?Object.entries(x).map(([k,v])=>`${label(k)}: ${text(v)}`).join(' · ')||'Not available':'Not available';
export const fmt=(x:unknown,suffix='')=>num(x)===null?'Not available':`${num(x)!.toLocaleString('en-IN',{maximumFractionDigits:3})}${suffix}`;
export const money=(x:unknown)=>num(x)===null?'Not available':`₹${num(x)!.toLocaleString('en-IN',{maximumFractionDigits:2})}`;
export const arr=(x:unknown):unknown[]=>Array.isArray(x)?x:[];
export const downloadCsv=(rows:unknown[][],name:string)=>{const escape=(v:unknown)=>{let s=v==null?'':typeof v==='object'?JSON.stringify(v):String(v);if(/^[\s]*[=+\-@]/.test(s)&&typeof v!=='number')s="'"+s;return '"'+s.replace(/"/g,'""')+'"';};const blob=new Blob(['\uFEFF'+rows.map(r=>r.map(escape).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
