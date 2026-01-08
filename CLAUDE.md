# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Retrieval-Augmented Generation (RAG) system for querying course materials using ChromaDB for vector storage, Anthropic's Claude with tool use for intelligent search, and a FastAPI backend with web interface.

## Common Commands

### Development Setup
```bash
# Install dependencies (uses uv package manager)
uv sync

# Set up environment variables - create .env file with:
ANTHROPIC_API_KEY=your_api_key_here
```

### Running the Application
```bash
# Quick start (recommended)
chmod +x run.sh
./run.sh

# Manual start (from backend directory)
cd backend
uv run uvicorn app:app --reload --port 8000

# Access points:
# - Web interface: http://localhost:8000
# - API docs: http://localhost:8000/docs
```

### Working with Documents
Course documents should be placed in the `docs/` directory at the project root. Documents are automatically loaded on application startup.

Expected document format:
```
Course Title: [Course Name]
Course Link: [URL]
Course Instructor: [Instructor Name]

Lesson 0: [Lesson Title]
Lesson Link: [URL]
[Lesson content...]

Lesson 1: [Lesson Title]
Lesson Link: [URL]
[Lesson content...]
```

## Architecture

### Core Components

**RAGSystem** (`backend/rag_system.py`):
- Main orchestrator that coordinates all components
- Manages the flow: query → tool-based search → AI response generation
- Integrates document processing, vector storage, AI generation, and session management

**VectorStore** (`backend/vector_store.py`):
- Uses ChromaDB with two collections:
  - `course_catalog`: Stores course metadata (titles, instructors, course links, lesson metadata)
  - `course_content`: Stores chunked course content for semantic search
- Embedding model: `all-MiniLM-L6-v2` (sentence-transformers)
- Provides unified search interface with course name resolution and filtering by course/lesson
- Course titles serve as unique identifiers (IDs) in the vector store

**DocumentProcessor** (`backend/document_processor.py`):
- Parses course documents following the expected format
- Chunks text using sentence-based splitting with configurable size (800 chars) and overlap (100 chars)
- Creates Course and CourseChunk objects with metadata
- Adds lesson context to chunks for better retrieval

**AIGenerator** (`backend/ai_generator.py`):
- Handles Anthropic Claude API interactions (model: claude-sonnet-4-20250514)
- Implements tool use pattern for search (search_course_content tool)
- Maximum one search per query to control costs
- Temperature: 0, Max tokens: 800
- Integrates conversation history from SessionManager

**Tool System** (`backend/search_tools.py`):
- Implements Claude's tool use feature for structured search
- `CourseSearchTool`: Provides search_course_content tool to Claude
  - Parameters: query (required), course_name (optional), lesson_number (optional)
  - Uses semantic course name matching for flexible queries
  - Tracks sources from searches for UI display
- `ToolManager`: Registers and executes tools, manages source tracking

**SessionManager** (`backend/session_manager.py`):
- Manages conversation history for context-aware responses
- Configurable history limit (default: 2 exchanges)
- Auto-truncates history to maintain token limits

### API Endpoints

**POST /api/query**:
- Processes user queries through the RAG pipeline
- Request: `{query: string, session_id?: string}`
- Response: `{answer: string, sources: string[], session_id: string}`
- Creates new session if session_id not provided

**GET /api/courses**:
- Returns course statistics
- Response: `{total_courses: number, course_titles: string[]}`

**Startup Event**:
- Automatically loads documents from `../docs` directory on server start
- Skips courses that already exist in vector store (based on title matching)
- Use `clear_existing=True` to force rebuild

### Configuration (`backend/config.py`)

Key settings loaded from environment and defaults:
- `ANTHROPIC_API_KEY`: Required for Claude API
- `ANTHROPIC_MODEL`: claude-sonnet-4-20250514
- `EMBEDDING_MODEL`: all-MiniLM-L6-v2
- `CHUNK_SIZE`: 800 characters
- `CHUNK_OVERLAP`: 100 characters
- `MAX_RESULTS`: 5 search results per query
- `MAX_HISTORY`: 2 conversation exchanges
- `CHROMA_PATH`: ./chroma_db

## Data Models

**Course** (`backend/models.py`):
- `title`: Unique identifier and course name
- `course_link`: URL to course
- `instructor`: Optional instructor name
- `lessons`: List of Lesson objects

**Lesson**:
- `lesson_number`: Sequential lesson number (0, 1, 2...)
- `title`: Lesson title
- `lesson_link`: Optional URL to lesson

**CourseChunk**:
- `content`: Text content with added context (e.g., "Course X Lesson Y content: ...")
- `course_title`: Which course this belongs to
- `lesson_number`: Which lesson (optional)
- `chunk_index`: Position in document

## Search Flow

1. User query sent to `/api/query`
2. RAGSystem receives query and session_id
3. AIGenerator called with query, conversation history, and search tool
4. Claude decides whether to use search_course_content tool:
   - For course-specific questions: Uses tool with appropriate parameters
   - For general knowledge: Answers directly without search
5. If tool used: CourseSearchTool executes:
   - Resolves course name via semantic search on course_catalog
   - Searches course_content with filters (course_title, lesson_number)
   - Returns formatted results with source tracking
6. AIGenerator processes search results and generates response
7. Sources extracted from tool and returned to UI
8. Conversation history updated in SessionManager

## Important Notes

- Course titles must be unique as they serve as IDs in the vector store
- Documents in `docs/` are only processed if not already in the database (compare by title)
- To force rebuild: Use `clear_existing=True` when calling `add_course_folder()`
- ChromaDB data persists in `./chroma_db` directory
- The system uses sentence-based chunking which preserves semantic boundaries
- First chunk of each lesson gets lesson context prepended for better retrieval
- Tool use is limited to one search per query to control API costs
- CORS is wide open (`allow_origins=["*"]`) - tighten for production
