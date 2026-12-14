import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
import requests
import uuid
import streamlit as st
st.set_page_config(page_title='Financial Document Assistant',layout='wide')
base=os.getenv('API_URL','http://127.0.0.1:8000')
st.title('Financial Document Assistant')
st.caption('Local RAG · Extracted financial values are unverified')
def call(method,path,**kwargs):
    r=requests.request(method,base+path,timeout=900,headers={"X-API-Key":os.getenv("API_KEY","")},**kwargs); r.raise_for_status(); return r.json()
with st.sidebar:
    st.header('Documents')
    file=st.file_uploader('Upload financial PDF',type=['pdf'])
    if st.button('Extract and index',disabled=file is None):
        try:
            with st.spinner('Extracting and embedding…'): call('POST','/ingest',files={'file':(file.name,file.getvalue(),'application/pdf')})
            st.success('Indexed')
        except requests.RequestException as e: st.error(str(e))
    try: docs=call('GET','/documents')
    except requests.RequestException as e: st.error(str(e)); st.stop()
    labels={d['id']:d['filename']+' · '+d['id'][:8] for d in docs}
    selected=st.selectbox('Search scope',[None,*labels],format_func=lambda x:labels.get(x,'All documents'))
    if st.button('Clear chat'): st.session_state.history=[]; st.session_state.session_id=str(uuid.uuid4())
if 'session_id' not in st.session_state: st.session_state.session_id=str(uuid.uuid4())
if 'history' not in st.session_state: st.session_state.history=[]
def render(result):

    answer = result.get("answer", "")
    status = result.get("status", "")
    sources = result.get("sources", [])
    if result.get("status") == "conversational":
        st.markdown(result["answer"])
        return
    if status == "abstained":
        st.warning(answer)
    else:
        st.markdown(answer)
        st.caption(
            "AI-generated answer. "
            "Financial values require verification."
        )

    if sources:

        with st.expander(
            f"Retrieved evidence ({len(sources)} chunks)",
            expanded=False
        ):

            for i, source in enumerate(sources, 1):

                metadata = source.get("metadata", {})

                st.markdown(f"**Source S{i}**")

                st.caption(
                    f"Document: {metadata.get('filename')} | "
                    f"Pages: {metadata.get('pages')}"
                )

                st.write(source["content"])

                st.caption(
                    f"RRF: {source.get('rrf', 0):.4f} | "
                    f"Rerank: "
                    f"{source.get('rerank_score', 0):.3f}"
                )

                st.divider()
for q,result in st.session_state.history:
    with st.chat_message('user'): st.write(q)
    with st.chat_message('assistant'): render(result)
if q:=st.chat_input('Ask about your financial documents'):
    with st.chat_message('user'): st.write(q)
    with st.chat_message('assistant'):
        try:
            with st.spinner('Retrieving evidence…'): result=call('POST','/ask',json={'question':q,'document_id':selected,'session_id':st.session_state.session_id})
            render(result); st.session_state.history.append((q,result))
        except requests.RequestException as e: st.error(str(e))

