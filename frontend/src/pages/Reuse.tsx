import {useState} from 'react';
import {api} from '../lib/api';
import {Card,Details,Header,Notice} from '../components/ui';
import type {Dict} from '../lib/types';

const inputs=[
 ['monthly_fills','Monthly fills',10000],['cycle_limit','Maximum fills per returnable package',10],
 ['return_rate_pct','Returned after each fill (%)',90],['replacement_pct','Retired among returned packages (%)',5],
 ['single_weight_g','Single-use mass (g)',15],['reusable_weight_g','Returnable mass (g)',150],
 ['single_cost_inr','Single-use price (₹)',4],['reusable_cost_inr','Returnable purchase price (₹)',20],
 ['wash_cost_inr','Cleaning cost per reuse (₹)',1],['cleaning_water_l','Cleaning water per reuse (L)',0.5],
 ['return_transport_inr','Transport cost per returned pack (₹)',1]
] as const;
export function Reuse(){
 const [values,setValues]=useState<Record<string,string>>(Object.fromEntries(inputs.map(([k,,v])=>[k,String(v)])));
 const [result,setResult]=useState<Dict|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 return <><Header title="Reusable packaging simulator" description="Compare monthly material purchases, return costs and cleaning water under your assumed return rate and cycle limit."/>
 <Notice>Starting values are illustrative. Assume equal fills and independently validated hygiene and preservation. The comparison covers new packaging, wash water and return costs. Emissions and spoilage are outside this calculation.</Notice>
 <Card><form onSubmit={async e=>{e.preventDefault();setBusy(true);setError('');setResult(null);try{setResult(await api.reuse(Object.fromEntries(Object.entries(values).map(([k,v])=>[k,Number(v)]))));}catch(err){setError(err instanceof Error?err.message:String(err));}finally{setBusy(false);}}}>
 <fieldset disabled={busy}><div className="fields-grid">{inputs.map(([k,name])=><label key={k} className="field">{name}<input required type="number" step={['cycle_limit','monthly_fills'].includes(k)?1:'any'} min={['cycle_limit','monthly_fills'].includes(k)?1:0} max={k.endsWith('_pct')?100:k==='cycle_limit'?1000:undefined} value={values[k]} onChange={e=>{setValues({...values,[k]:e.target.value});setResult(null);}}/></label>)}</div><button className="btn primary mt-4">{busy?'Calculating…':'Compare packaging systems'}</button></fieldset></form>{error&&<Notice error>{error}</Notice>}</Card>
 {result&&<Card><h2>Expected monthly operation</h2><Details data={Object.fromEntries(Object.entries(result).map(([k,v])=>[k,typeof v==='number'?v.toLocaleString('en-IN',{maximumFractionDigits:2}):v]))}/><p className="muted">The pool operates at steady state. Each return has the entered chance of retirement, and every pack retires at its cycle limit. Cleaning is allocated to repeat fills and transport to all returns.</p></Card>}</>;
}
