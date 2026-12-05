import {useState} from 'react';
import {BarChart,Bar,CartesianGrid,XAxis,YAxis,Tooltip,ResponsiveContainer} from 'recharts';
import {api,MOCK} from '../lib/api';
import {useAssessment} from '../lib/context';
import {fmt,num,text,isDict,label,money} from '../lib/format';
import type {AssessmentRecord,AssessmentRequest,Dict,ImpactResponse} from '../lib/types';
import {ButtonLink,Card,Details,Empty,Field,Header,NoAssessment,Notice,Sources,Warnings} from '../components/ui';
import {top} from './Results';
import {scenarioFields,scenarioRequest} from '../lib/scenario';
import {write} from '../lib/storage';
export type ImpactRow={name:string;data:Dict};
export function impactRows(record:AssessmentRecord):ImpactRow[]{const a=record.result;return [...(a.baseline_impact?[{name:'Existing packaging',data:a.baseline_impact}]:[]),...top(a).map(r=>({name:r.material_name,data:r.estimated_impact}))];}
const metrics=[{key:'packaging_waste_kg',title:'Packaging waste',unit:'kg',color:'#087f5b'},{key:'food_waste_kg',title:'Potential food waste',unit:'kg',color:'#b7791f'},{key:'carbon_emissions_kg_co2e',title:'Combined carbon impact',unit:'kg CO₂e',color:'#466c60'}];
export function ImpactCharts({rows}:{rows:ImpactRow[]}){return <div className="three-grid">{metrics.map(m=>{const comparable=rows.some(r=>r.name==='Existing packaging')&&rows.some(r=>r.data.carbon_comparable_to_baseline===true);const valueFor=(r:ImpactRow)=>m.key!=='carbon_emissions_kg_co2e'||(comparable&&(r.name==='Existing packaging'||r.data.carbon_comparable_to_baseline===true))?num(r.data[m.key]):null;const data=rows.map((r,i)=>({name:i===0&&r.name==='Existing packaging'?'Existing':`Option ${rows[0]?.name==='Existing packaging'?i:i+1}`,fullName:r.name,value:valueFor(r)}));const available=data.filter(x=>x.value!==null);return <Card key={m.key}><h3>{m.title}</h3><p className="muted text-xs">Backend estimates · {m.unit}</p>{available.length?<><div className="chart" aria-hidden="true"><ResponsiveContainer width="100%" height={210}><BarChart data={data} margin={{left:-14,right:5,top:10,bottom:5}}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name" tick={{fontSize:11}}/><YAxis tick={{fontSize:11}}/><Tooltip formatter={(v)=>[`${v} ${m.unit}`,m.title]} labelFormatter={(_,p)=>p[0]?.payload?.fullName??''}/><Bar dataKey="value" fill={m.color} radius={[5,5,0,0]} isAnimationActive={false}/></BarChart></ResponsiveContainer></div><dl className="chart-values">{rows.map((r,i)=><div key={i}><dt>{r.name}</dt><dd>{fmt(valueFor(r),` ${m.unit}`)}</dd></div>)}</dl></>:<div className="chart-empty">No comparable values supplied.</div>}</Card>})}</div>}
export function Impact(){const {record}=useAssessment();if(!record)return <NoAssessment/>;const a=record.result;return <><Header eyebrow="ANALYSIS / DUAL WASTE" title="Dual Waste Intelligence" description="Compare packaging waste, potential food waste and carbon emissions as separate outcomes. All impact numbers come from the backend." action={<ButtonLink to="/simulate">What-if lab</ButtonLink>}/><Warnings items={a.warnings}/>{top(a)[0]&&<Projection impact={top(a)[0].estimated_impact} name={top(a)[0].material_name}/>}<ImpactCharts rows={impactRows(record)}/><Card><h2>Why lighter is not always better</h2><p>Lower packaging mass can reduce material waste, but inadequate preservation may increase discarded food. Carbon impact is a separate metric and depends on comparable life-cycle boundaries and factors. Never add kilograms of packaging and kilograms of food to carbon emissions.</p><p className="muted mt-3">These are projected estimates, not measured savings or a validated shelf-life prediction.</p></Card><Card><h2>Baseline evidence</h2>{a.baseline_impact?<Details data={a.baseline_impact}/>:<p className="muted">No baseline impact supplied.</p>}<Sources data={a.sources}/></Card></>}
export function Projection({impact,name}:{impact:Dict;name:string}){
  const be=isDict(impact.break_even)?impact.break_even:{};
  return <Card><p className="eyebrow">PROJECTED CHANGE · {name}</p><div className="projection-grid">
    <div><span>Monthly material reduction</span><strong>{fmt(impact.packaging_reduction_kg,' kg')}</strong></div>
    <div><span>Annual material reduction</span><strong>{fmt(impact.annual_material_reduction_kg,' kg')}</strong></div>
    <div><span>Reduction from baseline</span><strong>{fmt(impact.material_reduction_pct,'%')}</strong></div>
    <div><span>Monthly packaging savings</span><strong>{money(impact.cost_savings_inr)}</strong></div>
  </div><p className="muted">Annual projection assumes twelve identical production months. Negative savings indicate an increase.</p>
  {be.alternative_spoilage_threshold_pct!=null&&<p className="summary">At <b>{fmt(be.alternative_spoilage_threshold_pct,'%')} alternative spoilage</b>, the extra food loss offsets the packaging emissions saved for the same input food quantity.</p>}</Card>;
}
export function Simulator(){
  const {record,setRecord}=useAssessment();
  const [values,setValues]=useState<Record<string,string>>({});
  const [mode,setMode]=useState(''),[material,setMaterial]=useState('');
  const [result,setResult]=useState<ImpactResponse|null>(null);
  const [error,setError]=useState(''),[busy,setBusy]=useState(false);
  if(!record)return <NoAssessment/>;
  const options=record.result.recommendations;
  const selected=options.find(v=>v.material_id===material)??options[0];
  const current=record.request;
  const change=(key:string,value:string)=>{setValues(old=>({...old,[key]:value}));setResult(null);setError('');};
  const run=async()=>{
    if(!selected||!current)return;
    setBusy(true);setError('');setResult(null);
    try{
      const assessment=scenarioRequest(current,selected.material_id,values,mode);
      const res=await api.impact({assessment_id:record.result.assessment_id,assessment,candidate_material_ids:[selected.material_id]});
      setResult(res);
      setRecord({...record,latest_simulation:{assessment,material_ids:[selected.material_id],result:res}});
      write(`scenario:${MOCK}:${record.result.assessment_id}`,{assumptions:assessment,result:res,material_id:selected.material_id});
    }catch(e){setError(e instanceof Error?e.message:String(e));}finally{setBusy(false);}
  };
  const ranking=result&&Array.isArray(result.ranking)?result.ranking.filter(isDict):[];
  const after=result?.alternatives[0];
  const afterRows:ImpactRow[]=[];
  if(result?.baseline_impact)afterRows.push({name:'Existing packaging',data:result.baseline_impact});
  if(after&&selected)afterRows.push({name:selected.material_name,data:after});
  return <><Header eyebrow="ANALYSIS / SIMULATION" title="What-if laboratory" description="Change one or more assumptions to screen every configuration again and compare the revised ranking."/>
    {record.result.status==='illustrative_demo'&&<Notice>Illustrative scenario. Both the documentation and the spoilage assumptions are hypothetical.</Notice>}
    {selected&&current?<Card><form onSubmit={e=>{e.preventDefault();void run();}}><fieldset disabled={busy}><h2>Scenario parameters</h2><p className="muted mb-4">Leave fields blank to retain the original inputs. A change in package mass assumes its documented protection still holds. Confirm that assumption on the redesigned pack. Editing an assumed spoilage rate beyond its range expands the sensitivity interval to include it.</p>
      <div className="fields-grid"><Field id="alternative" label="Alternative to simulate"><select id="alternative" value={selected.material_id} onChange={e=>{setMaterial(e.target.value);setValues({});setResult(null);}}>{options.map(r=><option value={r.material_id} key={r.material_id}>{r.material_name}</option>)}</select></Field>
      <Field id="sim-mode" label="Storage mode"><select id="sim-mode" value={mode} onChange={e=>{setMode(e.target.value);setResult(null);}}><option value="">Original storage</option><option value="ambient">Ambient</option><option value="refrigerated">Chilled</option><option value="frozen">Frozen</option></select></Field>
      {scenarioFields.map(f=><Field id={'sim-'+f.key} key={f.key} label={f.label}><input id={'sim-'+f.key} type="number" step={f.integer?1:'any'} min={f.min} max={f.max} value={values[f.key]??''} placeholder={String(current[f.key as keyof AssessmentRequest]??'Original assumption')} onChange={e=>change(f.key,e.target.value)}/></Field>)}</div>
      <details className="disclosure"><summary>Priority weights</summary><div className="fields-grid">{Object.entries(current.priority_weights??{environment:35,preservation:30,cost:20,recyclability:15}).map(([k,v])=><Field id={'weight-'+k} key={k} label={label(k)}><input id={'weight-'+k} type="number" min="0" step="any" placeholder={String(v)} value={values[k]??''} onChange={e=>change(k,e.target.value)}/></Field>)}</div><p>Positive weights are normalized by the engine.</p></details>
      {error&&<Notice error>{error}</Notice>}<div className="form-actions"><button className="btn secondary" type="button" onClick={()=>{setValues({});setMode('');setResult(null);setError('');}}>Reset assumptions</button><button className="btn primary" type="submit">{busy?'Recalculating…':'Calculate scenario'}</button></div>
    </fieldset></form></Card>:<Empty title="No ranked configuration to simulate" description="Review the screening reasons and add finished-pack evidence in the assessment." action={<ButtonLink to="/assessment">Open assessment</ButtonLink>}/>}
    {result&&<><h2>Recalculated scenario</h2>{ranking.length>0&&<Card><h2>Revised first choice · {text(ranking[0].material_name)}</h2><p>Original first choice · {options[0]?.material_name}</p><div className="table-wrap"><table><thead><tr><th>Rank</th><th>Configuration</th><th>Score / 100</th></tr></thead><tbody>{ranking.map(r=><tr key={String(r.material_id)}><td>{text(r.rank)}</td><td>{text(r.material_name)}</td><td>{fmt(r.overall_score)}</td></tr>)}</tbody></table></div></Card>}
      <Warnings items={result.warnings??[]}/>{after&&Array.isArray(after.warnings)&&<Warnings items={after.warnings}/>}
      {after&&selected&&['eligible','illustrative'].includes(String(after.suitability_status))&&<Projection impact={after} name={selected.material_name}/>}
      <ImpactCharts rows={afterRows}/>
      {Array.isArray(result.sensitivity)&&result.sensitivity.length>0&&<Card><h2>Spoilage sensitivity</h2><p className="muted">Only the selected alternative’s spoilage changes between these runs.</p><div className="table-wrap"><table><thead><tr><th>Scenario</th><th>Spoilage</th><th>Combined impact</th><th>First choice</th></tr></thead><tbody>{result.sensitivity.filter(isDict).map(s=><tr key={String(s.scenario)}><th>{text(s.scenario)}</th><td>{fmt(s.spoilage_pct,'%')}</td><td>{fmt(s.combined_kg_co2e,' kg CO₂e')}</td><td>{text(s.first_choice)}</td></tr>)}</tbody></table></div></Card>}
    </>}
    {selected&&<><h2>Original assessment</h2><ImpactCharts rows={impactRows(record).filter(r=>r.name==='Existing packaging'||r.name===selected.material_name)}/></>}
  </>;
}
