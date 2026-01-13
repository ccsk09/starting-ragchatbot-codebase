"""
End-to-end tests for RAG system
"""
import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from rag_system import RAGSystem
from config import config
from models import Course, Lesson, CourseChunk


class TestRAGSystemEndToEnd:
    """End-to-end tests for the complete RAG system"""

    @pytest.fixture
    def rag_system(self, tmp_path):
        """Create a RAG system with temporary storage"""
        # Create temporary config
        temp_config = type('Config', (), {
            'CHUNK_SIZE': config.CHUNK_SIZE,
            'CHUNK_OVERLAP': config.CHUNK_OVERLAP,
            'CHROMA_PATH': str(tmp_path / "test_chroma"),
            'EMBEDDING_MODEL': config.EMBEDDING_MODEL,
            'MAX_RESULTS': config.MAX_RESULTS,
            'ANTHROPIC_API_KEY': config.ANTHROPIC_API_KEY,
            'ANTHROPIC_MODEL': config.ANTHROPIC_MODEL,
            'MAX_HISTORY': config.MAX_HISTORY
        })()

        rag = RAGSystem(temp_config)

        # Add test data
        test_course = Course(
            title="Introduction to RAG Systems",
            course_link="https://example.com/rag",
            instructor="Dr. Test",
            lessons=[
                Lesson(0, "What is RAG?", "https://example.com/rag/lesson0"),
                Lesson(1, "Building RAG Systems", "https://example.com/rag/lesson1"),
            ]
        )

        chunks = [
            CourseChunk(
                content="RAG stands for Retrieval Augmented Generation. It combines retrieval systems with language models to provide factual, grounded responses.",
                course_title="Introduction to RAG Systems",
                lesson_number=0,
                chunk_index=0
            ),
            CourseChunk(
                content="To build a RAG system, you need: 1) A vector database like ChromaDB, 2) An embedding model, 3) A language model like Claude.",
                course_title="Introduction to RAG Systems",
                lesson_number=1,
                chunk_index=1
            ),
        ]

        rag.vector_store.add_course_metadata(test_course)
        rag.vector_store.add_course_content(chunks)

        yield rag

        # Cleanup
        rag.vector_store.clear_all_data()

    def test_tool_manager_initialization(self, rag_system):
        """Test that tool manager is properly initialized"""
        print(f"\n=== Tool Manager Init Test ===")
        print(f"Tool manager: {rag_system.tool_manager}")
        print(f"Registered tools: {list(rag_system.tool_manager.tools.keys())}")

        assert rag_system.tool_manager is not None, "Tool manager should exist"
        assert len(rag_system.tool_manager.tools) > 0, "Should have registered tools"

        tool_defs = rag_system.tool_manager.get_tool_definitions()
        print(f"Tool definitions count: {len(tool_defs)}")
        print(f"Tool definitions: {[t['name'] for t in tool_defs]}")

        assert len(tool_defs) > 0, "Should have tool definitions"

    def test_search_tool_direct_execution(self, rag_system):
        """Test direct execution of search tool"""
        print(f"\n=== Direct Search Tool Test ===")

        result = rag_system.tool_manager.execute_tool(
            "search_course_content",
            query="RAG"
        )

        print(f"Search result: {result}")
        print(f"Sources: {rag_system.tool_manager.get_last_sources()}")

        assert isinstance(result, str), "Result should be a string"
        assert len(result) > 0, "Result should not be empty"
        assert "query failed" not in result.lower(), "Should not have query failed message"

    @pytest.mark.integration
    def test_query_content_question(self, rag_system):
        """Test end-to-end query for content-related question"""
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("ANTHROPIC_API_KEY not configured")

        print(f"\n=== Content Query E2E Test ===")

        query = "What is RAG?"
        response, sources = rag_system.query(query)

        print(f"Query: {query}")
        print(f"Response: {response}")
        print(f"Sources: {sources}")
        print(f"Response type: {type(response)}")

        assert isinstance(response, str), "Response should be a string"
        assert len(response) > 0, "Response should not be empty"
        assert "query failed" not in response.lower(), "Should not fail"
        assert isinstance(sources, list), "Sources should be a list"

    @pytest.mark.integration
    def test_query_with_course_filter(self, rag_system):
        """Test query mentioning specific course"""
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("ANTHROPIC_API_KEY not configured")

        print(f"\n=== Course Filter Query E2E Test ===")

        query = "What does the Introduction to RAG Systems course teach about building RAG?"
        response, sources = rag_system.query(query)

        print(f"Query: {query}")
        print(f"Response: {response}")
        print(f"Sources: {sources}")

        assert isinstance(response, str), "Response should be a string"
        assert len(response) > 0, "Response should not be empty"
        assert "query failed" not in response.lower(), "Should not fail"

    @pytest.mark.integration
    def test_query_general_knowledge(self, rag_system):
        """Test query that doesn't need search (general knowledge)"""
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("ANTHROPIC_API_KEY not configured")

        print(f"\n=== General Knowledge Query Test ===")

        query = "What is 2+2?"
        response, sources = rag_system.query(query)

        print(f"Query: {query}")
        print(f"Response: {response}")
        print(f"Sources: {sources}")

        assert isinstance(response, str), "Response should be a string"
        assert len(response) > 0, "Response should not be empty"
        # General knowledge shouldn't use search tool, so sources might be empty
        assert isinstance(sources, list), "Sources should be a list"

    def test_query_flow_components(self, rag_system):
        """Test that query method properly connects all components"""
        print(f"\n=== Query Flow Components Test ===")

        # Check components exist
        assert rag_system.ai_generator is not None, "AI generator should exist"
        assert rag_system.tool_manager is not None, "Tool manager should exist"
        assert rag_system.vector_store is not None, "Vector store should exist"
        assert rag_system.session_manager is not None, "Session manager should exist"

        # Check tools are registered
        tools = rag_system.tool_manager.get_tool_definitions()
        assert len(tools) > 0, "Tools should be registered"
        print(f"Registered tools: {[t['name'] for t in tools]}")

        # Check search tool can access vector store
        search_result = rag_system.tool_manager.execute_tool(
            "search_course_content",
            query="test"
        )
        print(f"Search tool result type: {type(search_result)}")
        print(f"Search tool result: {search_result[:100] if len(search_result) > 100 else search_result}")

        assert isinstance(search_result, str), "Search tool should return string"


class TestRAGSystemErrorHandling:
    """Test error handling in RAG system"""

    @pytest.fixture
    def rag_system(self, tmp_path):
        """Create a RAG system with temporary storage"""
        temp_config = type('Config', (), {
            'CHUNK_SIZE': config.CHUNK_SIZE,
            'CHUNK_OVERLAP': config.CHUNK_OVERLAP,
            'CHROMA_PATH': str(tmp_path / "test_chroma"),
            'EMBEDDING_MODEL': config.EMBEDDING_MODEL,
            'MAX_RESULTS': config.MAX_RESULTS,
            'ANTHROPIC_API_KEY': config.ANTHROPIC_API_KEY,
            'ANTHROPIC_MODEL': config.ANTHROPIC_MODEL,
            'MAX_HISTORY': config.MAX_HISTORY
        })()

        return RAGSystem(temp_config)

    def test_query_empty_database(self, rag_system):
        """Test query when database is empty"""
        print(f"\n=== Empty Database Test ===")

        result = rag_system.tool_manager.execute_tool(
            "search_course_content",
            query="anything"
        )

        print(f"Result: {result}")

        assert isinstance(result, str), "Should return string"
        # Should handle empty database gracefully

    def test_query_nonexistent_course(self, rag_system):
        """Test query for non-existent course"""
        print(f"\n=== Nonexistent Course Test ===")

        result = rag_system.tool_manager.execute_tool(
            "search_course_content",
            query="test",
            course_name="Nonexistent Course XYZ"
        )

        print(f"Result: {result}")

        assert isinstance(result, str), "Should return string"
        assert "No course found" in result or "No relevant content" in result, \
            "Should indicate course not found"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s", "-m", "not integration"])
