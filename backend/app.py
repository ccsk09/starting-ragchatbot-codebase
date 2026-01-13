import warnings
warnings.filterwarnings("ignore", message="resource_tracker: There appear to be.*")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os

from config import config
from rag_system import RAGSystem

# Initialize FastAPI app
app = FastAPI(title="Course Materials RAG System", root_path="")

# Add trusted host middleware for proxy
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]
)

# Enable CORS with proper settings for proxy
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Initialize RAG system
rag_system = RAGSystem(config)

# Pydantic models for request/response
class QueryRequest(BaseModel):
    """Request model for course queries"""
    query: str
    session_id: Optional[str] = None

class SourceItem(BaseModel):
    """Source citation with optional link"""
    text: str                    # Display text like "MCP Course - Lesson 5"
    url: Optional[str] = None    # Lesson video URL (if available)

class QueryResponse(BaseModel):
    """Response model for course queries"""
    answer: str
    sources: List[SourceItem]
    session_id: str

class CourseStats(BaseModel):
    """Response model for course statistics"""
    total_courses: int
    course_titles: List[str]

# API Endpoints

@app.post("/api/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Process a query and return response with sources"""
    try:
        # Create session if not provided
        session_id = request.session_id
        if not session_id:
            session_id = rag_system.session_manager.create_session()

        # Process query using RAG system
        answer, sources = rag_system.query(request.query, session_id)

        # Convert sources to SourceItem objects
        source_items = [SourceItem(text=s["text"], url=s.get("url")) for s in sources]

        return QueryResponse(
            answer=answer,
            sources=source_items,
            session_id=session_id
        )
    except Exception as e:
        # Log the full error for debugging
        import traceback
        print(f"Error in /api/query: {e}")
        traceback.print_exc()

        # Return appropriate error code and message
        error_message = str(e)
        if "API" in str(type(e).__name__) or "anthropic" in str(type(e).__module__):
            # Anthropic API errors
            raise HTTPException(status_code=502, detail=f"AI service error: {error_message}")
        elif isinstance(e, ValueError):
            # Validation errors
            raise HTTPException(status_code=400, detail=f"Invalid request: {error_message}")
        else:
            # Other errors
            raise HTTPException(status_code=500, detail=f"Internal error: {error_message}")

@app.get("/api/courses", response_model=CourseStats)
async def get_course_stats():
    """Get course analytics and statistics"""
    try:
        analytics = rag_system.get_course_analytics()
        return CourseStats(
            total_courses=analytics["total_courses"],
            course_titles=analytics["course_titles"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.on_event("startup")
async def startup_event():
    """Load initial documents on startup"""
    # Validate configuration
    print("\n" + "=" * 60)
    print("RAG System Configuration Check")
    print("=" * 60)

    if not config.ANTHROPIC_API_KEY:
        print("[ERROR] ANTHROPIC_API_KEY not configured!")
        print("        Set ANTHROPIC_API_KEY in your .env file")
    else:
        print(f"[OK] ANTHROPIC_API_KEY configured (length: {len(config.ANTHROPIC_API_KEY)})")

    if not config.ANTHROPIC_MODEL:
        print("[ERROR] ANTHROPIC_MODEL not configured!")
    else:
        print(f"[OK] Using model: {config.ANTHROPIC_MODEL}")

    print("=" * 60 + "\n")

    # Load documents
    docs_path = "../docs"
    if os.path.exists(docs_path):
        print("Loading initial documents...")
        try:
            courses, chunks = rag_system.add_course_folder(docs_path, clear_existing=False)
            print(f"Loaded {courses} courses with {chunks} chunks")
        except Exception as e:
            print(f"Error loading documents: {e}")

# Custom static file handler with no-cache headers for development
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
from pathlib import Path


class DevStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if isinstance(response, FileResponse):
            # Add no-cache headers for development
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response
    
    
# Serve static files for the frontend
app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")