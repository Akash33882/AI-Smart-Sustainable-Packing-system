import type {ReactNode} from 'react';
import {AlertTriangle,ArrowRight,Loader2,PackageOpen} from 'lucide-react';
import {Link} from 'react-router-dom';
import {isDict,label,text} from '../lib/format';
export function Header({eyebrow,title,description,action}:{eyebrow?:string;title:string;description:string;action?:ReactNode}){return <header className="page-heading"><div>{eyebrow&&<p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1><p className="muted max-w-3xl">{description}</p></div>{action}</header>}
export function Card({children,className=''}:{children:ReactNode;className?:string}){return <section className={`panel ${className}`}>{children}</section>}
export function Notice({children,error=false}:{children:ReactNode;error?:boolean}){return <div className={`notice ${error?'notice-error':''}`} role={error?'alert':'status'}><AlertTriangle size={19} className="shrink-0 mt-0.5"/><div>{children}</div></div>}
export function Loading({message='Loading…'}:{message?:string}){return <div role="status" className="loading"><Loader2 className="animate-spin" size={22}/>{message}</div>}
export function Empty({title='No data available',description,action}:{title?:string;description:string;action?:ReactNode}){return <Card><div className="empty"><PackageOpen size={36}/><h2>{title}</h2><p className="muted">{description}</p>{action}</div></Card>}
export function ButtonLink({to,children,secondary=false}:{to:string;children:ReactNode;secondary?:boolean}){return <Link className={secondary?'btn secondary':'btn primary'} to={to}>{children}<ArrowRight size={16}/></Link>}
export function Field({id,label:caption,hint,error,children}:{id:string;label:string;hint?:string;error?:string;children:ReactNode}){return <div className="field"><label htmlFor={id}>{caption}</label>{children}{hint&&<small id={`${id}-hint`}>{hint}</small>}{error&&<small id={`${id}-error`} className="field-error" role="alert">{error}</small>}</div>}
export function Details({data}:{data:Record<string,unknown>}){return <dl className="details">{Object.entries(data).map(([key,value])=><div key={key}><dt>{label(key)}</dt><dd>{text(value)}</dd></div>)}</dl>}
export function Sources({data}:{data:unknown}){return <div className="source-box"><h3>Sources & evidence</h3>{Array.isArray(data)&&data.length?<ul>{data.map((s,i)=><li key={i}>{isDict(s)?<>{typeof s.url==='string'&&/^https?:\/\//.test(s.url)?<a className="text-link" href={s.url} target="_blank" rel="noreferrer">{text(s.title)}</a>:text(s.title)}{s.notes&&typeof s.notes==='string'?<span> · {s.notes}</span>:null}</>:text(s)}</li>)}</ul>:<p>{text(data)}</p>}</div>}
export function Warnings({items}:{items:unknown[]}){return items.length?<Notice>{items.map((x,i)=><p key={i}>{text(x)}</p>)}</Notice>:null;}
export function NoAssessment(){return <Empty title="Start with an assessment" description="Complete the food assessment to view backend-provided recommendations and estimates." action={<ButtonLink to="/assessment">Start assessment</ButtonLink>}/>}
