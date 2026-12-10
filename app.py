import html
import re
from pathlib import Path

import streamlit as st

# Must run before the backend imports so it is the first Streamlit call
st.set_page_config(page_title="PDF Knowledge Assistant", page_icon="📄", layout="wide")

from rag_pipeline import answer_question, refresh_bm25_index
from ingest import ingest_pdf, get_uploaded_documents, delete_pdf
from chat_history import (
    init_db, create_conversation, save_message,
    get_conversations, get_messages, delete_conversation,
)

SUGGESTIONS = [
    "What are the key concepts explained in these documents?",
    "List the important definitions with an example for each.",
    "What advantages and limitations are discussed?",
]
state = st.session_state


def md_escape(text):
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~$:])", r"\\\1", " ".join(text.split()))


# ---------- Actions ----------
def open_chat(cid):
    state.conversation_id = cid


def new_chat():
    # Reuse an empty chat instead of piling up blank ones
    for c in get_conversations():
        if c["title"] == "New chat" and not get_messages(c["id"]):
            return open_chat(c["id"])
    open_chat(create_conversation())


@st.dialog("Delete chat?")
def confirm_delete_chat(cid, title):
    st.write(f"“{md_escape(title)}” and its messages will be permanently removed.")
    if st.button("Delete chat", type="primary", width="stretch"):
        delete_conversation(cid)
        if state.conversation_id == cid:
            remaining = get_conversations()
            state.conversation_id = remaining[0]["id"] if remaining else create_conversation()
        st.rerun()


@st.dialog("Delete document?")
def confirm_delete_doc(document_id, name):
    st.write(f"**{md_escape(name)}** will be removed from the search index.")
    if st.button("Delete document", type="primary", width="stretch"):
        delete_pdf(document_id)
        refresh_bm25_index()
        st.rerun()


def process_files(files):
    notices = []
    with st.spinner("Processing PDFs…"):
        for f in files:
            name = md_escape(f.name)
            try:
                status = (ingest_pdf(f) or {}).get("status")
                if status == "duplicate":
                    notices.append(("info", f"{name} is already indexed."))
                elif status == "empty":
                    notices.append(("warning", f"No text found in {name}. Scanned PDFs need OCR."))
                else:
                    notices.append(("success", f"{name} indexed."))
            except Exception as e:
                notices.append(("error", f"Could not process {name}: {e}"))
        refresh_bm25_index()
    state.notices = notices
    state.upload_round += 1  # clears the uploader
    st.rerun()


def show_sources(sources):
    if not sources:
        return
    label = f"{len(sources)} source{'s' if len(sources) != 1 else ''}"
    with st.expander(label, icon=":material/menu_book:"):
        st.html("".join(
            f"<div class='src'><span>{html.escape(str(s['filename']))}</span>"
            f"<span>Page {html.escape(str(s['page']))}</span></div>"
            for s in sources
        ))


# ---------- Setup ----------
init_db()
css = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
state.setdefault("upload_round", 0)

if "conversation_id" not in state:
    existing = get_conversations()
    state.conversation_id = existing[0]["id"] if existing else create_conversation()

documents = get_uploaded_documents()

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("<div class='brand'><span>P</span>PDF Knowledge Assistant</div>", unsafe_allow_html=True)
    st.button("New chat", icon=":material/edit_square:", width="stretch", on_click=new_chat)

    st.markdown("<div class='section'>Chat history</div>", unsafe_allow_html=True)
    chats = get_conversations()
    with st.container(height=260 if len(chats) > 6 else "content", border=False):
        for c in chats:
            cid = c["id"]
            kind = "active" if cid == state.conversation_id else "chat"
            left, right = st.columns([6, 1], gap="small", vertical_alignment="center")
            left.button(md_escape(c["title"]), key=f"{kind}_{cid}", type="tertiary",
                        width="stretch", on_click=open_chat, args=(cid,))
            if right.button("", key=f"delchat_{cid}", icon=":material/close:",
                            type="tertiary", help="Delete chat"):
                confirm_delete_chat(cid, c["title"])

    st.markdown(f"<div class='section'><span>Documents</span><span>{len(documents)}</span></div>",
                unsafe_allow_html=True)
    files = st.file_uploader("Upload PDF", type=["pdf"], accept_multiple_files=True,
                             key=f"uploader_{state.upload_round}", label_visibility="collapsed")
    if st.button("Process PDFs", type="primary", width="stretch", disabled=not files,
                 icon=":material/play_arrow:"):
        process_files(files)

    for kind, text in state.pop("notices", []):
        getattr(st, kind)(text)

    if not documents:
        st.caption("No documents yet. Add one or more PDFs above, then process them.")
    for d in documents:
        left, right = st.columns([6, 1], gap="small", vertical_alignment="center")
        name = html.escape(d["source"])
        left.markdown(f"<div class='doc' title='{name}'><b>{name}</b><small>● Indexed</small></div>",
                      unsafe_allow_html=True)
        if right.button("", key=f"deldoc_{d['document_id']}", icon=":material/delete:",
                        type="tertiary", help="Delete document"):
            confirm_delete_doc(d["document_id"], d["source"])

# ---------- Workspace ----------
st.markdown(
    "<div class='page-head'><h1>PDF Knowledge Assistant</h1>"
    "<p>Ask questions across your PDFs and check every answer against its source pages.</p></div>",
    unsafe_allow_html=True,
)

cid = state.conversation_id
messages = get_messages(cid)
typed = st.chat_input(
    "Ask a question about your PDFs…" if documents else "Upload and process a PDF to start",
    disabled=not documents,
)
question = typed or state.pop("suggested", None)

if not messages and not question:
    intro = ("Pick a starting point or type your own question below." if documents
             else "Add PDFs in the sidebar and select Process PDFs. Then ask your first question.")
    st.markdown(f"<div class='welcome'><h2>What do you want to find out?</h2><p>{intro}</p></div>",
                unsafe_allow_html=True)
    if documents:
        for i, s in enumerate(SUGGESTIONS):
            st.button(s, key=f"suggest_{i}", width="stretch",
                      on_click=state.__setitem__, args=("suggested", s))

for i, m in enumerate(messages):
    is_user = m["role"] == "user"
    with st.container(key=f"{'user' if is_user else 'bot'}_{i}"):
        with st.chat_message(m["role"], avatar=None if is_user else ":material/auto_awesome:"):
            st.markdown(m["content"])
            if not is_user:
                show_sources(m["sources"])

# A question with no saved answer means generation failed or was interrupted
retry = False
if not question and documents and messages and messages[-1]["role"] == "user":
    st.error(state.get("errors", {}).get(cid, "This question has no answer yet."))
    retry = st.button("Retry", icon=":material/refresh:")
    if retry:
        question = messages[-1]["content"]

if question and documents:
    if not retry:
        save_message(cid, "user", question)
        with st.container(key="user_new"):
            with st.chat_message("user"):
                st.markdown(question)
    with st.container(key="bot_new"):
        with st.chat_message("assistant", avatar=":material/auto_awesome:"):
            with st.spinner("Searching your documents and writing an answer…"):
                try:
                    answer, sources = answer_question(question)
                    save_message(cid, "assistant", answer, sources)
                    state.get("errors", {}).pop(cid, None)
                except Exception as e:
                    state.setdefault("errors", {})[cid] = f"The answer could not be generated: {e}"
    st.rerun()
