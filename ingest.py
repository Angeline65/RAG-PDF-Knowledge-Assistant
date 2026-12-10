
import hashlib
import tempfile
import os

from pathlib import Path
from dotenv import load_dotenv

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma


# Step 1: Load API key

load_dotenv()


# Step 2: Initialize embeddings

embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)


# Step 3: Connect to ChromaDB

vectorstore = Chroma(
    collection_name="pdf_knowledge_base",
    embedding_function=embeddings,
    persist_directory="vectorstore"
)


# Step 4: Initialize text splitter

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150
)


# Step 5: Process and store uploaded PDFs

def ingest_pdf(uploaded_file):

    # Read uploaded PDF bytes
    pdf_bytes = uploaded_file.getvalue()

    # Generate unique document ID
    document_id = hashlib.sha256(
        pdf_bytes
    ).hexdigest()

    filename = Path(uploaded_file.name).name

    # Check whether this PDF already exists
    existing = vectorstore.get(
        where={"document_id": document_id},
        include=["metadatas"]
    )

    if existing["ids"]:

        return {
            "status": "duplicate",
            "filename": filename,
            "chunks": len(existing["ids"])
        }

    # Save uploaded PDF temporarily
    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False
        ) as temp_file:

            temp_file.write(pdf_bytes)
            temp_path = temp_file.name

        # Load PDF pages
        loader = PyPDFLoader(temp_path)

        pages = loader.load()

        # Attach original document metadata
        for page in pages:

            page.metadata["source"] = filename
            page.metadata["document_id"] = document_id

        # Split into chunks
        chunks = text_splitter.split_documents(pages)

        if not chunks:

            return {
                "status": "empty",
                "filename": filename,
                "chunks": 0
            }

        # Generate unique IDs for every chunk
        ids = [
            f"{document_id}-{i}"
            for i in range(len(chunks))
        ]

        # Store chunks without deleting existing documents
        vectorstore.add_documents(
            documents=chunks,
            ids=ids
        )

        return {
            "status": "success",
            "filename": filename,
            "chunks": len(chunks),
            "pages": len(pages),
            "document_id": document_id
        }

    finally:

        # Remove temporary PDF
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# Step 6: Get stored documents


def get_uploaded_documents():

    result = vectorstore.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in result["metadatas"]:

        metadata = metadata or {}

        document_id = metadata.get("document_id")
        source = metadata.get("source")

        if document_id and source:

            documents[document_id] = {
                "document_id": document_id,
                "source": source
            }

    return list(documents.values())



# Step 7: Delete a document

def delete_pdf(document_id):

    existing = vectorstore.get(
        where={"document_id": document_id},
        include=["metadatas"]
    )

    if not existing["ids"]:
        return False

    vectorstore.delete(
        ids=existing["ids"]
    )

    return True


if __name__ == "__main__":

    print("Multi-PDF ingestion module is ready.")

    print(
        "Existing chunks in ChromaDB:",
        vectorstore._collection.count()
    )
