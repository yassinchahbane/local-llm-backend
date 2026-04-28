# Local LLM Backend - FastAPI + Ollama + ChromaDB

A FastAPI server that powers a local LLM chatbot with RAG (Retrieval-Augmented Generation) capabilities using Ollama and ChromaDB.

## 🏗️ Architecture
Android App (Retrofit) → FastAPI Server → Ollama (DeepSeek-R1)
↓
ChromaDB (Vector DB)
↓
Sentence-Transformers (Embeddings)

## ✨ Features

- 🤖 **Local AI Chat**: Run DeepSeek-R1:7b model locally via Ollama
- 📚 **RAG Support**: Upload documents and ask questions about them
- 🔍 **Document Search**: Search stored documents without AI
- 📄 **Multi-format**: Supports PDF, TXT, and DOCX files
- 💾 **Persistent Storage**: Vector database saves between restarts
- 🌐 **REST API**: Clean FastAPI endpoints with Swagger documentation
- ⚡ **Fast Embeddings**: Sentence-Transformers (all-MiniLM-L6-v2)

## 🛠️ Tech Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.12 | Programming Language |
| FastAPI | Latest | Web Framework |
| Uvicorn | Latest | ASGI Server |
| Ollama | Latest | LLM Runner |
| DeepSeek-R1 | 7B | AI Model |
| ChromaDB | 0.4.24 | Vector Database |
| Sentence-Transformers | 2.7.0 | Text Embeddings |
| PyPDF2 | 3.0.1 | PDF Parser |
| python-docx | 1.1.0 | Word Document Parser |

## 📡 API Endpoints

### GET /
Check server status and document count.

**Response:**
```json
{
  "status": "Ollama + Vector DB Server Running",
  "documents_count": 5,
  "endpoints": [...]
}
```

### POST /chat
Send message to AI with optional RAG.

**Request:**
```json
{
  "message": "What is the capital of France?",
  "use_rag": true
}
```

**Response:**
```json
{
  "reply": "The capital of France is Paris.",
  "sources": ["facts.txt"]
}
```

### POST /upload
Upload document to vector database.

**Form Data**: `file` (PDF, TXT, or DOCX)

**Response:**
```json
{
  "message": "Uploaded document.pdf",
  "chunks": 5,
  "total_documents": 6
}
```

### GET /documents
List all stored documents.

**Response:**
```json
{
  "documents": [
    {"filename": "facts.txt", "chunks": 3}
  ],
  "total_chunks": 3
}
```

### GET /search
Search documents without AI.

**Parameters**: `query` (string), `n_results` (int, optional)

**Response:**
```json
{
  "results": [
    {
      "preview": "The capital of France is Paris...",
      "filename": "facts.txt",
      "relevance_score": 0.89
    }
  ]
}
```

## 📁 Project Structure
```text
local-llm-backend/
├── server_with_vectordb.py    # Main server file
├── documents/                 # Uploaded documents (temporary)
├── vector_db/                 # Persistent ChromaDB storage
├── README.md                  # This file
└── .gitignore                 # Git ignore rules
```

## 🚀 Installation

### Prerequisites
- Windows 10/11 (or Linux/Mac)
- Python 3.12+
- 8GB+ RAM
- 10GB free disk space

### Step 1: Install Python
Download from [python.org](https://python.org) and check ✅ "Add Python to PATH"

### Step 2: Install Ollama
Download from [ollama.com](https://ollama.com) and install.

### Step 3: Download AI Model
```bash
ollama pull deepseek-r1:7b
```

### Step 4: Install Python Packages
```bash
pip install fastapi uvicorn ollama pydantic chromadb sentence-transformers PyPDF2 python-docx
```

### Step 5: Run the Server
```bash
cd local-llm-backend
python server_with_vectordb.py
```

### Step 6: Access API Documentation
Open browser → `http://localhost:8000/docs`

## 📖 Usage

### 1. Upload Documents
- Open `http://localhost:8000/docs`
- Use `POST /upload` to add documents
- Supports PDF, TXT, DOCX

### 2. Regular Chat
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello!","use_rag":false}'
```

### 3. RAG Chat
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What is in my documents?","use_rag":true}'
```

### 4. Search Documents
```bash
curl "http://localhost:8000/search?query=capital&n_results=3"
```

## 🔧 Configuration

### Change AI Model
In `server_with_vectordb.py`, change:
```python
model="deepseek-r1:7b"  # Change to any Ollama model
```

### Change Embedding Model
```python
embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"  # Change to another model
)
```

### Change Port
```python
uvicorn.run(app, host="0.0.0.0", port=8000)  # Change port
```

## 🔒 Security Notes
- Server binds to `0.0.0.0` (accessible on local network)
- No authentication (intended for local use only)
- Use firewall to restrict access if needed
- Not recommended for public internet exposure

## 🛠️ Troubleshooting

### Server won't start
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Kill process using port
taskkill /PID [PID] /F
```

### Ollama not responding
```bash
# Restart Ollama
ollama serve
```

### ChromaDB errors
```bash
# Delete and recreate vector database
rm -rf vector_db
# Restart server to recreate
```

### Package not found
```bash
pip install --upgrade [package_name]
```

## 📊 Performance
- DeepSeek-R1:7b uses ~4.7GB VRAM/RAM
- Embedding model: ~80MB
- Response time: 2-10s (regular), 5-30s (RAG)
- Document processing: ~1s per page

## 🔗 Related Projects
- Android App - Frontend client
- Ollama - LLM Runner
- ChromaDB - Vector Database
- FastAPI - Web Framework

## 📝 License
MIT License - Feel free to use and modify!

## 👤 Author
**yassinchahbane**
- GitHub: [@yassinchahbane](https://github.com/yassinchahbane)
- Email: chahbaneyassin@gmail.com
