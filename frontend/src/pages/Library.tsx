import {useState} from 'react';
import {api} from '../lib/api';
import {useLoad} from '../lib/hooks';
import {text} from '../lib/format';
import {Card,Details,Header,Loading,Notice,Sources} from '../components/ui';

export function Library(){
  const catalog=useLoad(api.materials);
  const [query,setQuery]=useState('');
  const matches=(catalog.data??[]).filter(m=>[m.name,m.id,text(m.compatible_food_categories)].join(' ').toLowerCase().includes(query.toLowerCase()));
  return <><Header eyebrow="REFERENCE" title="Material knowledge library" description="Browse the configurations used in assessment screening. Expand a material to inspect its evidence and missing specifications."/>
    <label className="field">Search materials or food categories<input type="search" value={query} onChange={e=>setQuery(e.target.value)} placeholder="e.g. pouch, dairy or PET"/></label>
    {catalog.loading&&<Loading/>}{catalog.error&&<Notice error>{catalog.error} <button className="text-link" onClick={catalog.retry}>Retry</button></Notice>}
    {!catalog.loading&&!catalog.error&&!matches.length&&<p>No matching configurations.</p>}
    <div className="two-grid">{matches.map(m=><Card key={m.id}><h2>{m.name}</h2><p className="muted">{text(m.packaging_format)}</p>
      <details className="disclosure"><summary>Specifications and evidence</summary><Details data={{
        food_categories:m.compatible_food_categories,food_contact_documentation:m.food_contact_documentation_status,scope:m.category_scope_note,
        oxygen_transmission:m.otr,otr_conditions:m.otr_test_conditions,water_vapour_transmission:m.wvtr,wvtr_conditions:m.wvtr_test_conditions,
        thickness_µm:m.film_thickness_um,sealability:m.sealability,temperature_limits_c:m.temperature_limits_c,
        local_collection:m.recycling_considerations,disposal:m.disposal_considerations,evidence_date:m.evidence_date,confidence:m.confidence_level
      }}/><Sources data={m.sources}/></details></Card>)}</div></>;
}

export function Methodology(){
  const foods=useLoad(api.foods), materials=useLoad(api.materials);
  const sources=new Map<string,unknown>();
  for(const item of [...(foods.data??[]),...(materials.data??[])])if(Array.isArray(item.sources))for(const s of item.sources)sources.set(s.source_id,s);
  return <><Header eyebrow="REFERENCE" title="Data & methodology" description="Trace the assumptions behind a ranking and the limits of a projected saving."/>
    <div className="two-grid"><Card><h2>Eligibility comes first</h2><p>The engine checks the commodity shortlist, finished-pack contact and performance references, temperature, humidity, transit duration and required shelf life. Missing evidence sends a configuration for verification. A budget can exclude a candidate.</p></Card>
    <Card><h2>Relative suitability</h2><p>Default weights are 35% environmental impact per delivered kg, 30% preservation evidence margin, 20% package cost and 15% local collection. Each criterion is scaled across eligible candidates. A tied criterion earns 50/100. Incomplete criteria are omitted for every candidate and the remaining weights are rescaled.</p></Card>
    <Card><h2>Dual waste and break-even</h2><p>Monthly material use equals packet count × grams per pack ÷ 1,000. Annual projections use twelve identical months. Potential food waste equals packed food mass × assumed spoilage. Only comparable packaging and food emissions in kg CO₂e can be combined. Dividing packaging emissions saved by the food emission factor gives the extra kilograms of lost food that cancel the saving.</p></Card>
    <Card><h2>Evidence and uncertainty</h2><p>Catalog entries describe representative configurations. Product certificates, many test conditions and local recovery rates require verification. User references are recorded as attestations. Demo evidence and emission factors are hypothetical. The engine uses deterministic decision rules. Spoilage ranges show the effect of changing one assumption.</p></Card></div>
    <Card><h2>Catalog evidence</h2>{(foods.loading||materials.loading)&&<Loading/>}{(foods.error||materials.error)&&<Notice error>{foods.error||materials.error} <button className="text-link" onClick={()=>{foods.retry();materials.retry();}}>Retry</button></Notice>}
    <Sources data={[...sources.values()]}/></Card></>;
}
