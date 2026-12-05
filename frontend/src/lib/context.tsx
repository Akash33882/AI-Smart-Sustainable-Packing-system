import {createContext,useContext,useState,type ReactNode} from 'react';
import {MOCK} from './api';
import {records,saveRecord,saved,toggleSaved} from './storage';
import type {AssessmentRecord} from './types';
const Context=createContext<{record:AssessmentRecord|null;setRecord:(r:AssessmentRecord)=>void;savedIds:string[];toggle:(id:string)=>void}|null>(null);
export function Provider({children}:{children:ReactNode}){const [record,setCurrent]=useState<AssessmentRecord|null>(()=>records(MOCK)[0]??null);const [savedIds,setSaved]=useState(()=>saved(MOCK));return <Context.Provider value={{record,setRecord:r=>{saveRecord({...r,mock:MOCK});setCurrent({...r,mock:MOCK});},savedIds,toggle:id=>setSaved(toggleSaved(id,MOCK))}}>{children}</Context.Provider>}
export function useAssessment(){const c=useContext(Context);if(!c)throw new Error('Assessment provider missing');return c;}
