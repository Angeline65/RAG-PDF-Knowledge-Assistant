
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# Load API key from .env
load_dotenv()

# Initialize Gemini embedding model
embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)

# Sample sentences
texts = [
    "A database stores organized information.",
    "A DBMS is software used to manage databases."
]

# Convert sentences into vectors
vectors = embeddings.embed_documents(texts)

# Display results
print("Number of embeddings:", len(vectors))

for i, vector in enumerate(vectors):
    print(f"\nEmbedding {i + 1}")
    print("Vector dimensions:", len(vector))
    print("First 10 values:", vector[:10])
