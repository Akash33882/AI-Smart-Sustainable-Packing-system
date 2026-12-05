from datetime import datetime, timezone
from sqlalchemy import create_engine, String, Integer, JSON, ForeignKey, select, delete, func, event, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

class Base(DeclarativeBase): pass
class FoodProfile(Base):
    __tablename__='food_profiles'
    id: Mapped[str]=mapped_column(String,primary_key=True)
    payload: Mapped[dict]=mapped_column(JSON)
class Material(Base):
    __tablename__='packaging_materials'
    id: Mapped[str]=mapped_column(String,primary_key=True)
    payload: Mapped[dict]=mapped_column(JSON)
class Assessment(Base):
    __tablename__='assessments'
    id: Mapped[str]=mapped_column(String,primary_key=True)
    created_at: Mapped[str]=mapped_column(String,index=True)
    mode: Mapped[str]=mapped_column(String,index=True)
    inputs: Mapped[dict]=mapped_column(JSON)
    outputs: Mapped[dict]=mapped_column(JSON)
class RecommendationRecord(Base):
    __tablename__='recommendation_results'
    assessment_id: Mapped[str]=mapped_column(ForeignKey('assessments.id'),primary_key=True)
    material_id: Mapped[str]=mapped_column(String,primary_key=True)
    rank: Mapped[int]=mapped_column(Integer)
    payload: Mapped[dict]=mapped_column(JSON)
class Scenario(Base):
    __tablename__='scenario_assumptions'
    assessment_id: Mapped[str]=mapped_column(ForeignKey('assessments.id'),primary_key=True)
    payload: Mapped[dict|None]=mapped_column(JSON,nullable=True)
class Simulation(Base):
    __tablename__ = 'simulation_runs'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assessment_id: Mapped[str] = mapped_column(ForeignKey('assessments.id'), index=True)
    payload: Mapped[dict] = mapped_column(JSON)

class Provenance(Base):
    __tablename__='data_provenance'
    scope: Mapped[str]=mapped_column(String,primary_key=True)
    record_id: Mapped[str]=mapped_column(String,primary_key=True)
    source_index: Mapped[int]=mapped_column(Integer,primary_key=True)
    payload: Mapped[dict]=mapped_column(JSON)
class ScannerRecord(Base):
    __tablename__='scanner_results'
    id: Mapped[str]=mapped_column(String,primary_key=True)
    created_at: Mapped[str]=mapped_column(String)
    payload: Mapped[dict]=mapped_column(JSON)

class Database:
    def __init__(self,url):
        opts={'connect_args':{'check_same_thread':False,'timeout':10}}
        if url in ('sqlite://','sqlite:///:memory:'): opts['poolclass']=StaticPool
        self.engine=create_engine(url,**opts)
        @event.listens_for(self.engine,'connect')
        def sqlite_config(conn,_):
            conn.execute('PRAGMA foreign_keys=ON')
            conn.execute('PRAGMA busy_timeout=10000')
        self.session=sessionmaker(self.engine)
    def initialize(self): Base.metadata.create_all(self.engine)
    def ready(self):
        try:
            with self.session() as s: s.execute(text('SELECT 1'))
            return True
        except Exception: return False
    def seed(self,foods,materials):
        # Full authoritative catalog snapshot; historical records retain their own payloads.
        with self.session.begin() as s:
            for model,items,key,scope in [(FoodProfile,foods,'food_id','food'),(Material,materials,'material_id','material')]:
                ids=[x[key] for x in items]
                s.execute(delete(Provenance).where(Provenance.scope==scope, Provenance.record_id.in_(ids)))
                for x in items:
                    s.merge(model(id=x[key],payload=x))
                    for i,source in enumerate(x['sources']): s.add(Provenance(scope=scope,record_id=x[key],source_index=i,payload=source))
    def store(self,request,response,mode):
        aid=response['assessment_id']
        with self.session.begin() as s:
            s.add(Assessment(id=aid,created_at=datetime.now(timezone.utc).isoformat(),mode=mode,inputs=request,outputs=response))
            s.flush()
            s.add(Scenario(assessment_id=aid,payload=request['scenario_assumptions']))
            for r in response['recommendations']: s.add(RecommendationRecord(assessment_id=aid,material_id=r['material_id'],rank=r['rank'],payload=r))
            sources=response['sources']+[source for group in ('recommendations','rejected_materials') for r in response[group] for source in r['sources']]
            for i,source in enumerate(sources): s.add(Provenance(scope='assessment',record_id=aid,source_index=i,payload=source))
    def store_simulation(self, aid, mode, body, result):
        from .errors import APIError
        with self.session.begin() as s:
            assessment = s.get(Assessment, aid)
            if not assessment or assessment.mode != mode:
                raise APIError(404, 'UNKNOWN_ASSESSMENT', 'Original assessment was not found')
            s.add(Simulation(assessment_id=aid, payload={'assessment': body['assessment'],
                'material_ids': body['candidate_material_ids'], 'result': result,
                'created_at': datetime.now(timezone.utc).isoformat()}))

    def history(self,mode,limit,offset):
        with self.session() as s:
            total=s.scalar(select(func.count()).select_from(Assessment).where(Assessment.mode==mode))
            rows=s.scalars(select(Assessment).where(Assessment.mode==mode).order_by(Assessment.created_at.desc(),Assessment.id.desc()).limit(limit).offset(offset)).all()
            latest_ids=select(func.max(Simulation.id)).where(Simulation.assessment_id.in_([x.id for x in rows])).group_by(Simulation.assessment_id)
            latest={v.assessment_id:v.payload for v in s.scalars(select(Simulation).where(Simulation.id.in_(latest_ids)))}
            return {'items':[{'latest_simulation':latest.get(x.id),'assessment_id':x.id,'created_at':x.created_at,'mode':x.mode,'request':x.inputs,'response':x.outputs} for x in rows],'total':total,'limit':limit,'offset':offset}
