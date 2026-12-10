
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

# Step 1: Load API key
load_dotenv()

# Step 2: Initialize the embedding model
embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)

# Step 3: Connect to existing ChromaDB
vectorstore = Chroma(
    collection_name="pdf_knowledge_base",
    embedding_function=embeddings,
    persist_directory="vectorstore"
)

# Step 4: Ask a question
question = input("\nAsk a question about your PDF: ")

# Step 5: Search for relevant chunks
results = vectorstore.similarity_search(
    query=question,
    k=3
)

# Step 6: Display retrieved results
print("\n--- RETRIEVED INFORMATION ---")

for i, document in enumerate(results, start=1):

    page = document.metadata.get("page", "Unknown")

    if isinstance(page, int):
        page += 1

    print(f"\nResult {i}")
    print(f"Page: {page}")
    print(document.page_content)

print("\nRetrieval completed!")
