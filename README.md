# 📚 Multi-Document RAG Knowledge Assistant

A Retrieval-Augmented Generation (RAG) application that allows users to upload multiple PDF documents, ask questions in natural language, and receive context-aware answers with document-level source citations.

Built using **Python, Streamlit, LangChain, Google Gemini, ChromaDB, BM25, and SQLite**.

The application combines semantic search and keyword-based retrieval to improve document retrieval, while maintaining persistent conversation history across sessions.

---

## 🚀 Features

### 1. Multi-PDF Document Upload
- Upload and process multiple PDF documents.
- Extract text from PDF documents.
- Split documents into smaller, overlapping chunks.
- Generate vector embeddings using Google Gemini.
- Store document embeddings in ChromaDB.
- Detect duplicate uploads.
- Delete individual uploaded documents.

### 2. Hybrid Search Retrieval

Combines two retrieval techniques:

**Semantic Search**
- Uses Gemini embeddings to understand the meaning and context of queries.
- Retrieves semantically similar document chunks using ChromaDB.

**Keyword Search**
- Uses BM25 to identify documents containing relevant keywords.
- Helps retrieve exact technical terms and domain-specific phrases.

**Reciprocal Rank Fusion (RRF)**
- Combines semantic and keyword retrieval results.
- Ranks documents using their positions in both retrieval result lists.

### 3. Relevance Filtering
- Filters semantic retrieval results using a relevance threshold.
- Reduces the chances of passing irrelevant document chunks to the language model.
- Improves the quality of retrieved context.

### 4. Context-Aware Answer Generation
- Uses Google Gemini to generate natural-language responses.
- Supplies retrieved document chunks as context.
- Grounds responses in the uploaded documents.
- Returns source filenames and page numbers.

### 5. Persistent Chat History
- Stores conversations using SQLite.
- Automatically saves questions and generated answers.
- Supports multiple independent conversations.
- Allows users to create new chats.
- Switch between previous conversations.
- Delete individual conversations.
- Preserves chat history after restarting the application.

### 6. Retrieval Evaluation
Includes an evaluation module to measure retrieval performance using:

- Precision@K
- Recall@K
- Mean Reciprocal Rank (MRR)

### 7. RAGAS Evaluation
Includes an evaluation module for assessing RAG quality using:

- Faithfulness
- Answer Relevancy
- Context Precision
- Context Recall

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Interactive user interface |
| LangChain | RAG pipeline and document processing |
| Google Gemini | Embeddings and answer generation |
| ChromaDB | Vector database |
| BM25 | Keyword-based retrieval |
| Reciprocal Rank Fusion | Hybrid result ranking |
| SQLite | Persistent chat history |
| RAGAS | RAG evaluation |
| PyPDFLoader | PDF text extraction |

---

## 🏗️ System Architecture

```text
                 USER
                   |
                   v
          Streamlit Interface
                   |
          +--------+--------+
          |                 |
          v                 v
     PDF Upload         Chat History
          |                 |
          v                 v
     PDF Extraction       SQLite
          |
          v
     Text Chunking
          |
          v
    Gemini Embeddings
          |
          v
       ChromaDB
          |
          |
          v
       USER QUERY
          |
          v
     Hybrid Retrieval
          |
      +---+---+
      |       |
      v       v
  Semantic   BM25
   Search   Search
      |       |
      +---+---+
          |
          v
  Reciprocal Rank Fusion
          |
          v
   Relevance Filtering
          |
          v
   Retrieved Context
          |
          v
    Google Gemini
          |
          v
   Generated Answer
          |
          v
  Source Citations
          |
          v
   Streamlit Chat UI
```

---

## 📂 Project Structure

```text
rag-pdf-assistant/
│
├── app.py
│
├── ingest.py
│
├── rag_pipeline.py
│
├── chat_history.py
│
├── evaluate_retrieval.py
│
├── evaluate_ragas.py
│
├── evaluation_dataset.json
│
├── ragas_dataset.json
│
├── data/
│
├── vectorstore/
│
├── chat_history.db
│
├── .env
│
├── .gitignore
│
└── requirements.txt
```

---

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd rag-pdf-assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Create a `.env` file in the root directory.

```env
GOOGLE_API_KEY=your_google_gemini_api_key
```

Use your own Google Gemini API key.

### 5. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

---

## 📊 Evaluation

The project includes two evaluation approaches.

### Retrieval Evaluation

Measures how effectively the retrieval system finds relevant document chunks.

| Metric | What it measures |
|---|---|
| Precision@K | Proportion of retrieved results that are relevant |
| Recall@K | Proportion of relevant results successfully retrieved |
| MRR | How highly the first relevant result is ranked |

Run:

```bash
python evaluate_retrieval.py
```

### RAGAS Evaluation

Evaluates the quality of generated answers and retrieved context.

| Metric | What it measures |
|---|---|
| Faithfulness | Whether the answer is supported by retrieved context |
| Answer Relevancy | Whether the answer addresses the question |
| Context Precision | Whether relevant context is ranked effectively |
| Context Recall | Whether the retrieved context contains the information needed to answer |

Run:

```bash
python evaluate_ragas.py
```

---

## 🔒 Security

- Store API keys in environment variables.
- Never commit `.env` to GitHub.
- Exclude local databases and generated vector-store files from public repositories unless intentionally sharing test data.

---

## 🔮 Future Improvements

- Streaming responses.
- Conversation memory for follow-up questions.
- Document-level access control.
- Support for DOCX, TXT, and other document formats.
- Reranking using cross-encoder models.
- Better PDF table and image extraction.
- Cloud deployment.
- User authentication and cloud-synchronized chat history.
- Advanced retrieval benchmarking.

---

## 👩‍💻 Author

Developed as an AI/LLM engineering portfolio project.

**Core focus:** Retrieval-Augmented Generation, Hybrid Search, Information Retrieval, LLM Integration, and Evaluation.

---

⭐ If you find this project interesting, consider giving the repository a star.