# 📚 RAG Chatbot (Offline) – Local AI Document Assistant

A **Retrieval-Augmented Generation (RAG) Chatbot** built entirely with **Python** and **Streamlit**, capable of answering questions from uploaded documents without using any cloud APIs.

The application processes documents locally, generates embeddings using **MiniLM**, stores them in **ChromaDB**, and produces responses through a **locally hosted Qwen Large Language Model**. This ensures complete privacy, offline functionality, and secure document processing.

---

# 🚀 Features

- 📄 Upload multiple document formats
  - PDF
  - DOCX
  - TXT
  - CSV
  - XLSX

- 🔍 Intelligent document search using semantic embeddings

- 🤖 Local LLM inference (No OpenAI API)

- 💾 Local vector database using ChromaDB

- 📑 Source citations with filename and page number

- 📝 Chat history storage

- 🔒 Fully Offline & Privacy Preserving

---

# 🏗️ System Architecture

```
![image_alt](https://github.com/Devadharshani13/MULTI-DOCUMENT-RETRIEVAL-AUGMENTED-GENERATION-CHATBOT---RAG-Chatbot-Without-API-Local-Deployment-/blob/main/screenshot/rag%20chatbot%20-%20without%20api.png?raw=true)
```

---

# 🛠 Technology Stack

| Component | Technology |
|------------|------------|
| Frontend | Streamlit |
| Language | Python |
| Document Processing | LangChain |
| Embedding Model | all-MiniLM-L6-v2 |
| Vector Database | ChromaDB |
| Local LLM | Qwen |
| LLM Server | LM Studio |

---

# 📂 Project Structure

```
RAG-Chatbot/
![image_alt](https://github.com/Devadharshani13/MULTI-DOCUMENT-RETRIEVAL-AUGMENTED-GENERATION-CHATBOT---RAG-Chatbot-Without-API-Local-Deployment-/blob/main/screenshot/code%20structure.png?raw=true)
```

---

# ⚙️ Workflow

## Step 1 – Upload Documents

Users upload one or more supported documents.

Supported formats:

- PDF
- DOCX
- TXT
- CSV
- XLSX

---

## Step 2 – Document Processing

The uploaded files are parsed using LangChain document loaders.

The extracted text is cleaned before indexing.

---

## Step 3 – Text Chunking

Large documents are split into manageable chunks.

Typical configuration:

- Chunk Size: **1000**
- Chunk Overlap: **200**

---

## Step 4 – Embedding Generation

Each text chunk is converted into dense vector embeddings using

```
all-MiniLM-L6-v2
```

---

## Step 5 – Store in ChromaDB

Generated embeddings together with metadata are stored locally.

Metadata includes:

- Filename
- Page Number
- Chunk ID

---

## Step 6 – Ask Questions

Users enter natural language questions through the Streamlit interface.

Example:

> What are the objectives of this project?

---

## Step 7 – Similarity Search

The chatbot retrieves the **Top-5** most relevant chunks from ChromaDB.

---

## Step 8 – Generate Response

The retrieved chunks are sent as context to the locally hosted **Qwen** model through **LM Studio**.

The model generates answers using only the retrieved context.

---

## Step 9 – Display Results

The application displays:

- Answer
- Source document
- Page number
- Retrieved references

---

## Step 10 – Save Chat History

All conversations are stored locally for future reference.

---

# 📸 Output

The chatbot provides:

- Accurate document-based answers
- Source citations
- Fast semantic search
- Offline execution
- ![image_alt](https://github.com/Devadharshani13/MULTI-DOCUMENT-RETRIEVAL-AUGMENTED-GENERATION-CHATBOT---RAG-Chatbot-Without-API-Local-Deployment-/blob/main/screenshot/output.png?raw=true)

---

# ⚠️ Challenges & Solutions

| Challenge | Root Cause | Solution |
|------------|------------|----------|
| Slow response | Local LLM running on CPU | Used lightweight Qwen 3B model and Top-5 retrieval |
| High RAM usage | Large language model | Used smaller model and optimized resources |
| Slow indexing | Large documents produced many chunks | Optimized chunk size (1000) and overlap (200) |
| Irrelevant answers | Poor retrieval quality | Improved chunking and stored metadata |
| LM Studio connection issues | Server not running | Started LM Studio server and verified endpoint |
| Hallucinated answers | Model relied on external knowledge | Restricted responses to retrieved document context |

---

# ▶️ Run LM Studio

1. Open LM Studio

2. Download the Qwen model

3. Start the Local Server

Example endpoint

```
http://localhost:1234/v1
```

---

# ▶️ Run the Application

```bash
streamlit run app.py
```

---

# 📦 Required Models

## Embedding Model

```
all-MiniLM-L6-v2
```

## LLM

```
Qwen 3B
```

or

```
Qwen 2.5
```

---

# 📌 Future Improvements

- OCR support for scanned PDFs
- Image understanding using Vision models
- Multi-document comparison
- Voice-based interaction
- Hybrid search (Keyword + Semantic)
- Multi-user authentication
- Docker deployment
- Cloud deployment support
- Incremental document indexing

---

# 🎯 Advantages

- Fully Offline
- No API Cost
- Secure Document Processing
- Fast Semantic Search
- Easy Deployment
- Lightweight Architecture
- Source-Cited Responses
- Privacy Focused

---

# 👩‍💻 Author

**Devadharshani B**

B.Tech Information Technology

Panimalar Engineering College

---

# 📄 License

This project is intended for educational and research purposes.
