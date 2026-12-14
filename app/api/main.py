from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from fastapi import FastAPI, UploadFile, File, HTTPException
from app.ingestion.service import ingest
from app.database.repository import list_documents
from app.retrieval.service import retrieve
from app.agents.workflow import graph
from app.validation.financial import reconcile

import os,hmac
from fastapi import Depends, Header
from app.observability.tracing import setup,traced
from app.memory.store import history,save
from app.financial.service import lookup
from app.api.schemas import FactQuery
setup()
def authenticate(x_api_key:str=Header(default='')):
    expected=os.getenv('API_KEY','')
    if not expected or not hmac.compare_digest(expected,x_api_key): raise HTTPException(401,'Unauthorized')
app=FastAPI(dependencies=[Depends(authenticate)],title='Local Financial RAG')
ingest_lock=Lock()
from app.api.schemas import Query, Balance

@app.get('/documents')
def documents():
    return list_documents()

@app.post('/ingest')
def upload(file:UploadFile=File(...)):
    data=file.file.read(50*1024*1024+1)
    if len(data)>50*1024*1024 or not data.startswith(b'%PDF-'): raise HTTPException(400,'Expected PDF up to 50 MB')
    with ingest_lock, TemporaryDirectory() as tmp:
        path=Path(tmp)/Path(file.filename or 'upload.pdf').name
        path.write_bytes(data); ingest(path)
    return {'status':'indexed'}

@app.post('/search')
def search(q:Query): return retrieve(q.question,q.document_id)

@app.post('/ask')
@traced('api.ask')
def ask(q:Query):
    state=q.model_dump(exclude={'session_id'})
    if q.session_id: state['history']=history(q.session_id,q.document_id)
    result=graph.invoke(state)
    result.pop('history',None)
    if q.session_id: save(q.session_id,q.document_id,q.question,result)
    return result

@app.post('/facts/query')
def facts(q:FactQuery): return lookup(**q.model_dump())

@app.post('/reconcile')
def balance(q:Balance):
    try: return reconcile(**q.model_dump())
    except ValueError as e: raise HTTPException(400,str(e))

