import {describe,it,expect} from 'vitest';
import {initialRequest} from './types';
import {validate} from './validation';
const valid={...initialRequest,food_id:'test-food',target_shelf_life_days:5,quantity_units:10,food_weight_g_per_unit:200,storage_mode:'ambient' as const};
describe('assessment request validation',()=>{
 it('allows unknown science values',()=>expect(validate(valid)).toEqual({}));
 it('rejects invalid pH and humidity',()=>expect(validate({...valid,ph:15,humidity_pct:101})).toHaveProperty('ph'));
 it('rejects fractional package quantity',()=>expect(validate({...valid,quantity_units:2.5})).toHaveProperty('quantity_units'));
 it('requires comparable preservation and quantity inputs',()=>expect(validate({...valid,target_shelf_life_days:null,food_weight_g_per_unit:null})).toHaveProperty('target_shelf_life_days'));
 it('requires priority weights total 100',()=>expect(validate({...valid,priority_weights:{cost:80,preservation:50,environment:10,recyclability:0}})).toHaveProperty('priority_weights'));
 it('rejects inconsistent same-basis composition',()=>expect(validate({...valid,moisture_pct:80,fat_pct:30})).toHaveProperty('fat_pct'));
});
