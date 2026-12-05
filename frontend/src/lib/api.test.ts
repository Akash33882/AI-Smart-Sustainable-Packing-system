import {describe,it,expect} from 'vitest';
import {parseAssessment} from './api';
import {fmt} from './format';
const empty={assessment_id:'test-1',status:'insufficient_data',recommendations:[],rejected_materials:[],baseline_impact:null,pareto_options:[],warnings:[],data_confidence:null,sources:[]};
describe('API boundary',()=>{
 it('accepts an explicit empty recommendation response',()=>expect(parseAssessment(empty).recommendations).toEqual([]));
 it('rejects missing canonical fields',()=>expect(()=>parseAssessment({assessment_id:'test'})).toThrow('Missing assessment field'));
 it('rejects malformed recommendation entries',()=>expect(()=>parseAssessment({...empty,recommendations:[{material_id:'m'}]})).toThrow('Missing recommendation field'));
 it('preserves unknown numerical values rather than showing zero',()=>expect(fmt(null,' kg')).toBe('Not available'));
});
