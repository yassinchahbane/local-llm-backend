# server_with_vectordb.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import ollama
import chromadb
from chromadb.utils import embedding_functions
import os
import uuid
import PyPDF2
from docx import Document

# ========== FASTAPI APP ==========
app = FastAPI(title="Local LLM with Vector DB")

# ========== VECTOR DATABASE SETUP ==========
print("🔄 Initializing Vector Database...")
chroma_client = chromadb.PersistentClient(path="./vector_db")

# Embedding function (converts text to vectors)
embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

# Get or create collection
try:
    collection = chroma_client.get_collection(
        name="my_documents",
        embedding_function=embedding_function
    )
    print(f"✅ Loaded existing collection with {collection.count()} documents")
except:
    collection = chroma_client.create_collection(
        name="my_documents",
        embedding_function=embedding_function
    )
    print("✅ Created new collection")

# ========== DATA MODELS ==========
class ChatRequest(BaseModel):
    message: str
    use_rag: Optional[bool] = False

class ChatResponse(BaseModel):
    reply: str
    sources: Optional[List[str]] = None

# ========== DOCUMENT PROCESSING ==========
def extract_text_from_pdf(file_path: str) -> str:
    text = ""
    with open(file_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
    return text

def extract_text_from_docx(file_path: str) -> str:
    doc = Document(file_path)
    text = ""
    for paragraph in doc.paragraphs:
        text += paragraph.text + "\n"
    return text

def extract_text_from_txt(file_path: str) -> str:
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def chunk_text(text: str, chunk_size: int = 500) -> List[str]:
    words = text.split()
    chunks = []
    current_chunk = []
    current_length = 0
    
    for word in words:
        current_length += len(word) + 1
        if current_length > chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = [word]
            current_length = len(word)
        else:
            current_chunk.append(word)
    
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    
    return chunks

# ========== API ENDPOINTS ==========
@app.get("/")
async def root():
    return {
        "status": "Ollama + Vector DB Server Running",
        "documents_count": collection.count(),
        "endpoints": [
            "POST /chat - Send message to AI",
            "POST /upload - Upload document to vector DB",
            "GET /documents - List all documents",
            "GET /search - Search documents"
        ]
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if request.use_rag and collection.count() > 0:
        # Search vector database
        results = collection.query(
            query_texts=[request.message],
            n_results=2
        )
        
        contexts = []
        sources = []
        if results['documents'][0]:
            for doc, metadata in zip(results['documents'][0], results['metadatas'][0]):
                contexts.append(doc)
                sources.append(metadata.get('filename', 'unknown'))
        
        # Build prompt with context
        context_text = "\n\n".join(contexts)
        prompt = f"""Context information:
{context_text}

Based on the context above, answer this question: {request.message}

If the context doesn't contain relevant information, say so and provide a general answer."""
        
        response = ollama.chat(
            model="deepseek-r1:7b",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return ChatResponse(
            reply=response['message']['content'],
            sources=sources
        )
    else:
        # Regular chat
        response = ollama.chat(
            model="deepseek-r1:7b",
            messages=[{"role": "user", "content": request.message}]
        )
        return ChatResponse(reply=response['message']['content'])

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    # Validate file type
    if not (file.filename.endswith('.pdf') or 
            file.filename.endswith('.txt') or 
            file.filename.endswith('.docx')):
        raise HTTPException(400, "Only PDF, TXT, and DOCX files allowed")
    
    # Save uploaded file
    temp_path = f"./documents/{file.filename}"
    with open(temp_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Extract text
    try:
        if file.filename.endswith('.pdf'):
            text = extract_text_from_pdf(temp_path)
        elif file.filename.endswith('.docx'):
            text = extract_text_from_docx(temp_path)
        else:
            text = extract_text_from_txt(temp_path)
    except Exception as e:
        os.remove(temp_path)
        raise HTTPException(500, f"Error extracting text: {str(e)}")
    
    # Clean up
    os.remove(temp_path)
    
    # Chunk and add to vector DB
    chunks = chunk_text(text)
    
    for i, chunk in enumerate(chunks):
        doc_id = f"{file.filename}_{uuid.uuid4().hex[:8]}"
        collection.add(
            documents=[chunk],
            metadatas=[{"filename": file.filename, "chunk": i}],
            ids=[doc_id]
        )
    
    return {
        "message": f"Uploaded {file.filename}",
        "chunks": len(chunks),
        "total_documents": collection.count()
    }

@app.get("/documents")
async def list_documents():
    if collection.count() == 0:
        return {"documents": [], "count": 0}
    
    results = collection.get()
    documents = {}
    
    for metadata in results['metadatas']:
        filename = metadata['filename']
        if filename not in documents:
            documents[filename] = {
                "filename": filename,
                "chunks": 0
            }
        documents[filename]["chunks"] += 1
    
    return {
        "documents": list(documents.values()),
        "total_chunks": collection.count()
    }

@app.get("/search")
async def search_documents(query: str, n_results: int = 3):
    if collection.count() == 0:
        return {"results": [], "message": "No documents in database"}
    
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )
    
    formatted_results = []
    if results['documents'][0]:
        for doc, metadata, distance in zip(
            results['documents'][0], 
            results['metadatas'][0],
            results['distances'][0]
        ):
            formatted_results.append({
                "preview": doc[:200] + "...",
                "filename": metadata['filename'],
                "relevance_score": 1 - distance
            })
    
    return {"results": formatted_results}

# ========== SERVER STARTUP ==========
if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("🚀 STARTING FASTAPI SERVER WITH VECTOR DATABASE")
    print("=" * 50)
    print(f"📁 Documents folder: {os.path.abspath('./documents')}")
    print(f"💾 Vector DB folder: {os.path.abspath('./vector_db')}")
    print(f"📚 Documents in database: {collection.count()}")
    print("=" * 50)
    print("🌐 Server will start at: http://0.0.0.0:8000")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)