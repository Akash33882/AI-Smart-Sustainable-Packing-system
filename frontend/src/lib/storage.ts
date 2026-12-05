import {initialRequest,type AssessmentRecord,type AssessmentRequest} from './types';
const prefix='ecopack:v1:';
export function read<T>(key:string,fallback:T):T {try{const raw=localStorage.getItem(prefix+key);return raw?JSON.parse(raw) as T:fallback;}catch{return fallback;}}
export function write(key:string,value:unknown){try{localStorage.setItem(prefix+key,JSON.stringify(value));}catch{/* storage unavailable: app remains usable */}}
export function remove(key:string){try{localStorage.removeItem(prefix+key);}catch{/* no-op */}}
export const DRAFT_KEY=import.meta.env.VITE_MOCK_MODE==='true'?'mock-draft':'draft';
export function draft():AssessmentRequest {
 const stored=read<Partial<AssessmentRequest>>(DRAFT_KEY,{});
 const values={...initialRequest,...stored};
 const old=stored.priority_weights as unknown as Record<string,number>|null;
 if(old && 'sustainability' in old)values.priority_weights={cost:old.affordability,preservation:old.preservation,environment:old.sustainability,recyclability:0};
 else values.priority_weights=stored.priority_weights??initialRequest.priority_weights;
 if(String(values.storage_mode)==='chilled')values.storage_mode='refrigerated';
 if(typeof values.recycling_availability==='string')values.recycling_availability=null;
 values.scenario_assumptions=values.scenario_assumptions??{};
 return values;
}
export const records=(mock:boolean)=>read<AssessmentRecord[]>(mock?'mock-records':'records',[]);
export function saveRecord(record:AssessmentRecord){const key=record.mock?'mock-records':'records';write(key,[record,...records(!!record.mock).filter(r=>r.result.assessment_id!==record.result.assessment_id)].slice(0,30));}
export const saved=(mock:boolean)=>read<string[]>(mock?'mock-saved':'saved',[]);
export function toggleSaved(id:string,mock:boolean){const ids=saved(mock);const next=ids.includes(id)?ids.filter(x=>x!==id):[...ids,id];write(mock?'mock-saved':'saved',next);return next;}
