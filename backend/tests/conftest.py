"""
Shared test fixtures for RAG system tests
"""
import sys
import os
import pytest
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from models import Course, Lesson, CourseChunk
from vector_store import VectorStore
from search_tools import CourseSearchTool, ToolManager
from config import config

@pytest.fixture
def sample_course():
    """Create a sample course for testing"""
    return Course(
        title="Test Course on RAG",
        course_link="https://example.com/test-course",
        instructor="Test Instructor",
        lessons=[
            Lesson(lesson_number=0, title="Introduction", lesson_link="https://example.com/lesson0"),
            Lesson(lesson_number=1, title="Advanced Topics", lesson_link="https://example.com/lesson1"),
        ]
    )

@pytest.fixture
def sample_chunks():
    """Create sample course chunks for testing"""
    return [
        CourseChunk(
            content="This is an introduction to Retrieval Augmented Generation (RAG). RAG combines search with language models.",
            course_title="Test Course on RAG",
            lesson_number=0,
            chunk_index=0
        ),
        CourseChunk(
            content="Vector databases store embeddings for semantic search. ChromaDB is one popular option.",
            course_title="Test Course on RAG",
            lesson_number=1,
            chunk_index=1
        ),
    ]

@pytest.fixture
def test_vector_store(tmp_path, sample_course, sample_chunks):
    """Create a temporary vector store with test data"""
    chroma_path = str(tmp_path / "test_chroma_db")

    # Initialize vector store
    store = VectorStore(
        chroma_path=chroma_path,
        embedding_model=config.EMBEDDING_MODEL,
        max_results=5
    )

    # Add test data
    store.add_course_metadata(sample_course)
    store.add_course_content(sample_chunks)

    yield store

    # Cleanup
    store.clear_all_data()

@pytest.fixture
def search_tool(test_vector_store):
    """Create a CourseSearchTool with test data"""
    return CourseSearchTool(test_vector_store)

@pytest.fixture
def tool_manager(search_tool):
    """Create a ToolManager with registered search tool"""
    manager = ToolManager()
    manager.register_tool(search_tool)
    return manager
