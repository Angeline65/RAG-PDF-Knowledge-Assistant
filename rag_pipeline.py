
import re

from dotenv import load_dotenv
from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI
)

from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate

# Relevance filtering configuration
RELEVANCE_THRESHOLD = 0.45

SEMANTIC_CANDIDATES = 10
BM25_CANDIDATES = 10


# Step 1: Load API key
load_dotenv()


# Step 2: Initialize embedding model
embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)


# Step 3: Connect to ChromaDB
vectorstore = Chroma(
    collection_name="pdf_knowledge_base",
    embedding_function=embeddings,
    persist_directory="vectorstore"
)


# Step 4: Initialize Gemini LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)


# Step 5: Load documents from ChromaDB
def load_bm25_documents():

    result = vectorstore.get(
        include=["documents", "metadatas"]
    )

    documents = []

    for content, metadata in zip(
        result["documents"],
        result["metadatas"]
    ):

        documents.append(
            Document(
                page_content=content,
                metadata=metadata or {}
            )
        )

    return documents


# Step 6: Tokenize text
def tokenize(text):

    return re.findall(
        r"\b\w+\b",
        text.lower()
    )

# Refresh BM25 whenever documents are added or deleted

def refresh_bm25_index():

    global bm25_documents, bm25

    bm25_documents = load_bm25_documents()

    if bm25_documents:

        tokenized_corpus = [
            tokenize(doc.page_content)
            for doc in bm25_documents
        ]

        bm25 = BM25Okapi(tokenized_corpus)

    else:

        bm25 = None

    print(
        "BM25 index refreshed:",
        len(bm25_documents),
        "documents"
    )


# Step 7: Initialize BM25 index
bm25_documents = []
bm25 = None

refresh_bm25_index()


# Step 8: Create prompt template
prompt = ChatPromptTemplate.from_template("""
You are an expert educational assistant.

Your task is to answer the user's question using
the information provided in the retrieved context.

Instructions:

1. Explain the concept clearly and accurately.
2. Start with a simple definition whenever possible.
3. Include important points and examples if available.
4. Use simple language suitable for a college student.
5. Do not introduce facts that are not supported by context.
6. If the context does not contain enough information,
   clearly mention that.

Context:
{context}

Question:
{question}

Answer:
""")


# Step 9: Reciprocal Rank Fusion
def reciprocal_rank_fusion(
    semantic_results,
    keyword_results,
    k=60
):

    scores = {}
    documents = {}

    # Process semantic search results
    for rank, doc in enumerate(semantic_results):

        key = (
            doc.metadata.get("source"),
            doc.metadata.get("page"),
            doc.page_content
        )

        scores[key] = scores.get(key, 0) + 1 / (k + rank + 1)

        documents[key] = doc

    # Process keyword search results
    for rank, doc in enumerate(keyword_results):

        key = (
            doc.metadata.get("source"),
            doc.metadata.get("page"),
            doc.page_content
        )

        scores[key] = scores.get(key, 0) + 1 / (k + rank + 1)

        documents[key] = doc

    # Sort by combined ranking score
    ranked_keys = sorted(
        scores,
        key=lambda key: scores[key],
        reverse=True
    )

    return [
        documents[key]
        for key in ranked_keys
    ]



# Step 10: Hybrid search with relevance filtering

def hybrid_search(question, top_k=5):

    # 1. Semantic search with relevance scores
    semantic_scored_results = (
        vectorstore.similarity_search_with_relevance_scores(
            query=question,
            k=SEMANTIC_CANDIDATES
        )
    )

    # 2. Filter semantic results
    semantic_results = []

    for doc, score in semantic_scored_results:

        print(
            f"Semantic relevance: {score:.4f} | "
            f"Page: {doc.metadata.get('page', 'Unknown')}"
        )

        if score >= RELEVANCE_THRESHOLD:
            semantic_results.append(doc)

    print(
        "Relevant semantic chunks:",
        len(semantic_results)
    )

    # 3. BM25 keyword search
    keyword_results = []

    if bm25 is not None:

        tokenized_question = tokenize(question)

        scores = bm25.get_scores(tokenized_question)

        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )[:BM25_CANDIDATES]

        keyword_results = [
            bm25_documents[i]
            for i in top_indices
            if scores[i] > 0
        ]

    print(
        "BM25 keyword chunks:",
        len(keyword_results)
    )

    # 4. Reciprocal Rank Fusion
    combined_results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results
    )

    # 5. Return top-ranked relevant candidates
    return combined_results[:top_k]




# Step 11: Generate answer


def answer_question(question):

    # Retrieve using hybrid search + relevance filtering
    documents = hybrid_search(question)

    # Check whether relevant documents exist
    if not documents:

        return (
            "I couldn't find sufficiently relevant "
            "information in the uploaded PDF.",
            []
        )

    # Combine retrieved chunks
    context = "\n\n".join(
        doc.page_content
        for doc in documents
    )

    # Generate response
    messages = prompt.invoke({
        "context": context,
        "question": question
    })

    response = llm.invoke(messages)

    # Extract answer text
    if isinstance(response.content, list):

        answer = "\n".join(
            block.get("text", "")
            for block in response.content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    else:
        answer = response.content

    # Collect source filenames and pages
    source_pages = {}

    for doc in documents:

        filename = doc.metadata.get("source", "Unknown PDF")
        page = doc.metadata.get("page")

        if isinstance(page, int):

            page_number = page + 1

            source_key = (filename, page_number)

            source_pages[source_key] = {
                "filename": filename,
                "page": page_number
            }

    sources = list(source_pages.values())

    return answer, sources




# Step 12: Run application
if __name__ == "__main__":

    print("Hybrid PDF Knowledge Assistant is ready!")

    while True:

        question = input(
            "\nAsk a question (type exit to stop): "
        ).strip()

        if question.lower() in ["exit", "stop", "quit"]:

            print("Goodbye!")
            break

        if not question:

            print("Please enter a valid question.")
            continue

        print("\nSearching documents...")

        answer, sources = answer_question(question)

        print("\n--- AI GENERATED ANSWER ---")
        print(answer)

        print("\n--- SOURCES ---")
        print(sources)
