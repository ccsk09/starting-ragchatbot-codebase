# Course Materials RAG System

A Retrieval-Augmented Generation (RAG) system designed to answer questions about course materials using semantic search and AI-powered responses.

## Overview

This application is a full-stack web application that enables users to query course materials and receive intelligent, context-aware responses. It uses ChromaDB for vector storage, Anthropic's Claude for AI generation, and provides a web interface for interaction.


## Prerequisites

- Python 3.13 or higher
- uv (Python package manager)
- An Anthropic API key (for Claude AI)
- **For Windows**: Use Git Bash to run the application commands - [Download Git for Windows](https://git-scm.com/downloads/win)

## Installation

1. **Install uv** (if not already installed)
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Install Python dependencies**
   ```bash
   uv sync
   ```

3. **Set up environment variables**
   
   Create a `.env` file in the root directory:
   ```bash
   ANTHROPIC_API_KEY=your_anthropic_api_key_here
   ```

## Running the Application

### Quick Start

Use the provided shell script:
```bash
chmod +x run.sh
./run.sh
```

### Manual Start

```bash
cd backend
uv run uvicorn app:app --reload --port 8000
```

The application will be available at:
- Web Interface: `http://localhost:8000`
- API Documentation: `http://localhost:8000/docs`

On startup, the server will:
1. Validate your ANTHROPIC_API_KEY configuration
2. Automatically load documents from the `docs/` folder
3. Build/rebuild the vector database index

## Features

### 🎯 Intelligent Course Search
- Semantic search across all course materials
- Course-specific and lesson-specific filtering
- Smart course name matching (partial names work)

### 🔧 Sequential Tool Calling (NEW!)
- Claude can make **up to 2 tool calls per query** for complex questions
- Supports multi-step queries like:
  - "What lessons in the MCP course cover servers?"
  - "Compare how MCP and RAG courses explain vector databases"
- Automatically determines when multiple searches are needed

### 📊 Course Outline Access
- Get complete course structure with all lessons
- Access lesson links and titles
- View instructor information

### 💬 Conversational Context
- Maintains conversation history (up to 2 exchanges)
- Context-aware responses
- Session-based tracking

### 🔍 Robust Error Handling
- Specific error messages (no more generic "Query failed")
- Detailed server-side logging
- Configuration validation at startup
- Graceful handling of API errors

## Architecture

### Components

**Frontend:**
- Modern web interface with real-time chat
- Source citations with clickable links
- Suggested questions for quick start
- Course statistics display

**Backend:**
- FastAPI server
- Anthropic Claude API integration
- ChromaDB vector database
- Tool-based architecture for extensibility

**AI System:**
- **Sequential tool calling** - Up to 2 rounds per query
- Two available tools:
  - `search_course_content` - Search course materials
  - `get_course_outline` - Get course structure
- Intelligent tool selection based on query type

### How It Works

1. **User submits a query** through the web interface
2. **AI analyzes the query** and decides:
   - Answer directly (general knowledge)
   - Use 1 tool (simple search)
   - Use 2 tools sequentially (complex query)
3. **Tools execute** and return results
4. **AI synthesizes** a response from the gathered information
5. **Sources are provided** with clickable links

#### Example: Sequential Tool Flow
```
Query: "What lessons in the MCP course cover servers?"

Round 1: get_course_outline("MCP")
  → Returns: Course structure with all lessons

Round 2: search_course_content("servers", course="MCP")
  → Returns: Relevant content about servers

Final: AI synthesizes answer from both results
```

## Adding Course Documents

1. Place course document files (`.txt`, `.pdf`, `.docx`) in the `docs/` folder
2. Files should follow this format:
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
3. Restart the server - documents will be automatically processed
4. Existing courses (by title) are skipped to avoid duplicates

## Testing

### Run Unit Tests
```bash
cd backend

# Run all tests
python -m pytest tests/ -v

# Run specific test categories
python -m pytest tests/test_search_tool.py -v      # Search functionality
python -m pytest tests/test_ai_generator.py -v     # AI integration
python -m pytest tests/test_rag_system.py -v       # End-to-end tests

# Run integration tests (requires API key)
python -m pytest tests/ -v -m integration
```

### Run Diagnostic Script
```bash
cd backend
python tests/diagnose_issue.py
```

This will test:
- Tool manager setup
- Direct search execution
- AI generator configuration
- Full query flow with real API calls

## Configuration

### Environment Variables
Create a `.env` file in the project root:
```bash
ANTHROPIC_API_KEY=your_api_key_here
ANTHROPIC_MODEL=claude-sonnet-4-20250514
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHUNK_SIZE=800
CHUNK_OVERLAP=100
MAX_RESULTS=5
MAX_HISTORY=2
CHROMA_PATH=./chroma_db
```

### AI Configuration
- **Model**: claude-sonnet-4-20250514
- **Temperature**: 0 (deterministic responses)
- **Max tokens**: 800
- **Max tool rounds**: 2 (configurable)

### Vector Store Configuration
- **Embedding model**: all-MiniLM-L6-v2 (sentence-transformers)
- **Chunk size**: 800 characters
- **Chunk overlap**: 100 characters
- **Max results per search**: 5

## Troubleshooting

### "Query failed" or API errors
- Check that `ANTHROPIC_API_KEY` is set in `.env`
- Verify your API key is valid and has credits
- Check server logs for specific error details

### No results from searches
- Ensure documents are in the `docs/` folder
- Check that documents follow the expected format
- Restart server to reload documents
- Check `chroma_db/` directory exists and has data

### Server won't start
- Verify port 8000 is not already in use
- Check all dependencies are installed: `uv sync`
- Review startup logs for configuration errors

### ChromaDB corruption
If you see database errors:
```bash
cd backend
rm -rf chroma_db/
# Restart server - it will rebuild automatically
```

## API Endpoints

### `POST /api/query`
Query the course materials.

**Request:**
```json
{
  "query": "What is RAG?",
  "session_id": "optional-session-id"
}
```

**Response:**
```json
{
  "answer": "RAG stands for Retrieval Augmented Generation...",
  "sources": [
    {
      "text": "Advanced Retrieval for AI with Chroma - Lesson 1",
      "url": "https://example.com/lesson1"
    }
  ],
  "session_id": "session_123"
}
```

### `GET /api/courses`
Get course statistics.

**Response:**
```json
{
  "total_courses": 4,
  "course_titles": [
    "Building Towards Computer Use with Anthropic",
    "MCP: Build Rich-Context AI Apps with Anthropic",
    "Advanced Retrieval for AI with Chroma",
    "Prompt Compression and Query Optimization"
  ]
}
```

## Recent Improvements

### Sequential Tool Calling (Latest)
- AI can now make up to 2 tool calls per query
- Enables complex, multi-step questions
- Automatic tool selection based on query complexity
- See `SEQUENTIAL_TOOL_CALLING_IMPLEMENTATION.md` for details

### Enhanced Error Handling
- Specific error messages replace generic "Query failed"
- Full stack traces in server logs
- Configuration validation at startup
- Graceful handling of empty API responses
- See `FIXES_APPLIED.md` for details

### Comprehensive Test Suite
- 24+ unit and integration tests
- Tests for search, AI integration, and end-to-end flow
- Diagnostic script for live system testing
- See `TEST_RESULTS_AND_FIXES.md` for details

## Documentation

- `CLAUDE.md` - Detailed project structure and implementation notes
- `SESSION_SUMMARY.md` - Complete session overview with all improvements
- `SEQUENTIAL_TOOL_CALLING_IMPLEMENTATION.md` - Sequential tool calling details
- `FIXES_APPLIED.md` - Error handling improvements
- `FINAL_TEST_REPORT.md` - Test results and verification

## Technology Stack

- **Backend**: FastAPI, Python 3.13+
- **AI**: Anthropic Claude API (claude-sonnet-4-20250514)
- **Vector Database**: ChromaDB with persistent storage
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2)
- **Frontend**: Vanilla JavaScript, HTML, CSS
- **Package Manager**: uv

## License

See LICENSE file for details.

## Contributing

1. Test your changes thoroughly
2. Update tests in `backend/tests/`
3. Update documentation
4. Follow existing code style
5. Run tests before submitting

