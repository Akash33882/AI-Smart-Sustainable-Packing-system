"""Scenario arithmetic, not a shelf-life prediction or a full life-cycle assessment."""
from .validation import number,positive,count,mapping,EngineError

def one(s):
    s=mapping(s,'scenario')
    n=count(s.get('quantity_units')); w=positive(s.get('food_weight_g_per_unit'),'food_weight_g_per_unit'); food=n*w/1000
    def v(k,hi=None): return number(s.get(k),k,0,hi)
    weight=v('package_weight_g'); cost=v('package_cost_inr'); discard=v('discard_fraction',1); spoil=v('spoilage_fraction',1); price=v('food_price_inr_per_kg'); pe=v('packaging_factor_kgco2e_per_kg'); fe=v('food_factor_kgco2e_per_kg')
    for key in ('packaging_boundary','food_boundary','factor_source'):
        if s.get(key) is not None and (not isinstance(s[key],str) or not s[key].strip()): raise EngineError('INVALID_INPUT',f'{key} must be a nonempty string or null')
    rng=s.get('spoilage_range')
    if rng is not None:
        if not isinstance(rng,(list,tuple)) or len(rng)!=2: raise EngineError('INVALID_INPUT','spoilage_range must contain two fractions')
        rng=[number(x,'spoilage_range',0,1,True) for x in rng]
        if rng[0]>rng[1] or (spoil is not None and not rng[0]<=spoil<=rng[1]): raise EngineError('INVALID_INPUT','Invalid spoilage range or point outside range')
    pack=None if weight is None else n*weight/1000
    waste=None if spoil is None else food*spoil
    pc=None if pack is None or pe is None or not s.get('packaging_boundary') else pack*pe
    fc=None if waste is None or fe is None or not s.get('food_boundary') else waste*fe
    # Only combine when scope and non-overlap are explicitly documented/assumed.
    combined=pc+fc if pc is not None and fc is not None and s.get('non_overlapping_factors') is True else None
    delivered=None if waste is None else food-waste
    total_cost=None if cost is None else n*cost
    combined_range=[pc+food*x*fe for x in rng] if rng is not None and pc is not None and fe is not None and s.get('food_boundary') and s.get('non_overlapping_factors') is True else None
    return {'material_id':s.get('material_id'),'food_id':s.get('food_id'),'quantity_units':n,'food_quantity_kg':food,'target_shelf_life_days':s.get('target_shelf_life_days'),'preservation_requirement_id':s.get('preservation_requirement_id'),'packaging_used_kg':pack,'packaging_discarded_kg':None if pack is None or discard is None else pack*discard,'spoilage_fraction':spoil,'food_waste_kg':waste,'food_waste_range_kg':None if rng is None else [food*x for x in rng],'delivered_food_kg':delivered,'packaging_cost_inr':total_cost,'food_loss_value_inr':None if waste is None or price is None else waste*price,'packaging_emissions_kgco2e':pc,'food_waste_emissions_kgco2e':fc,'combined_emissions_kgco2e':combined,'combined_emissions_range_kgco2e':combined_range,'combined_per_kg_delivered_kgco2e':None if combined is None or not delivered else combined/delivered,'packaging_boundary':s.get('packaging_boundary'),'food_boundary':s.get('food_boundary'),'factor_source':s.get('factor_source'),'value_status':'explicit_scenario_not_prediction','factor_provenance_status':'user_supplied_reference_not_authenticated' if s.get('factor_source') else 'missing_reference','assumptions':{k:s.get(k) for k in ('package_weight_g','package_cost_inr','discard_fraction','spoilage_fraction','spoilage_range','food_price_inr_per_kg','packaging_factor_kgco2e_per_kg','food_factor_kgco2e_per_kg','non_overlapping_factors','factor_source')},'missing_data':[k for k in ('package_weight_g','package_cost_inr','discard_fraction','spoilage_fraction','packaging_factor_kgco2e_per_kg','food_factor_kgco2e_per_kg','packaging_boundary','food_boundary') if s.get(k) is None]}

def calculate_impact(baseline, alternative):
    """Compare a fixed initial quantity, food and preservation target; report delivered quantity separately."""
    a,b=one(baseline),one(alternative)
    for k in ('quantity_units','food_quantity_kg','food_id','target_shelf_life_days','preservation_requirement_id'):
        if a[k]!=b[k] or (k in ('food_id','target_shelf_life_days','preservation_requirement_id') and a[k] is None):
            raise EngineError('NON_EQUIVALENT_SCENARIOS',f'Comparison requires same known {k}')
    def delta(k): return None if a[k] is None or b[k] is None else b[k]-a[k]
    same_pack=bool(a['packaging_boundary']) and a['packaging_boundary']==b['packaging_boundary']
    same_food=bool(a['food_boundary']) and a['food_boundary']==b['food_boundary'] and a['assumptions']['food_factor_kgco2e_per_kg']==b['assumptions']['food_factor_kgco2e_per_kg']
    same=same_pack and same_food and a['assumptions']['non_overlapping_factors'] is True and b['assumptions']['non_overlapping_factors'] is True
    benefit=None if not same_pack or delta('packaging_emissions_kgco2e') is None else -delta('packaging_emissions_kgco2e')
    factor=a['assumptions']['food_factor_kgco2e_per_kg']; base_spoil=a['spoilage_fraction']; be={'status':'missing_or_incomparable_factors','additional_food_waste_kg':None,'additional_spoilage_percentage_points':None,'alternative_spoilage_threshold_pct':None,'packaging_emission_saving_kgco2e':benefit}
    if same and benefit is not None:
        if benefit<=0: be['status']='no_packaging_emission_benefit'
        elif factor==0: be['status']='zero_food_emission_factor'
        elif factor is not None:
            kg=benefit/factor; pp=100*kg/a['food_quantity_kg']; threshold=None if base_spoil is None else 100*base_spoil+pp
            be.update(status='computed' if threshold is None or threshold<=100 else 'threshold_exceeds_possible_spoilage',additional_food_waste_kg=kg,additional_spoilage_percentage_points=pp,alternative_spoilage_threshold_pct=threshold)
    return {'baseline':a,'alternative':b,'comparison_basis':'same input food quantity and stated preservation target; actual delivered food can differ; per delivered kg shown separately','delta':{**{k:delta(k) for k in ('packaging_used_kg','packaging_discarded_kg','food_waste_kg','delivered_food_kg','packaging_cost_inr','food_loss_value_inr')},'combined_emissions_kgco2e':delta('combined_emissions_kgco2e') if same else None},'break_even':be,'warnings':['Scenario arithmetic does not establish equivalent actual shelf life or safety.','Combined estimate excludes unmodeled life-cycle stages; compare only matching boundaries.']+([] if same else ['Emission boundaries/factors are missing or incomparable.'])}
