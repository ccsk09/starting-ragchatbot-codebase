"""
Tests for CourseSearchTool.execute() method
"""
import pytest
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from search_tools import CourseSearchTool


class TestCourseSearchToolExecute:
    """Test cases for CourseSearchTool.execute() method"""

    def test_basic_search_returns_results(self, search_tool):
        """Test that basic search returns formatted results"""
        result = search_tool.execute(query="RAG")

        print(f"\n=== Basic Search Test ===")
        print(f"Query: 'RAG'")
        print(f"Result type: {type(result)}")
        print(f"Result: {result}")
        print(f"Sources tracked: {search_tool.last_sources}")

        assert isinstance(result, str), "Result should be a string"
        assert len(result) > 0, "Result should not be empty"
        assert "No relevant content found" not in result, "Should find relevant content"

    def test_search_with_course_filter(self, search_tool):
        """Test search with course name filter"""
        result = search_tool.execute(
            query="vector database",
            course_name="Test Course"
        )

        print(f"\n=== Course Filter Test ===")
        print(f"Query: 'vector database'")
        print(f"Course filter: 'Test Course'")
        print(f"Result: {result}")
        print(f"Sources: {search_tool.last_sources}")

        assert isinstance(result, str), "Result should be a string"
        assert len(result) > 0, "Result should not be empty"

    def test_search_with_lesson_filter(self, search_tool):
        """Test search with lesson number filter"""
        result = search_tool.execute(
            query="introduction",
            lesson_number=0
        )

        print(f"\n=== Lesson Filter Test ===")
        print(f"Query: 'introduction'")
        print(f"Lesson filter: 0")
        print(f"Result: {result}")
        print(f"Sources: {search_tool.last_sources}")

        assert isinstance(result, str), "Result should be a string"
        assert len(result) > 0, "Result should not be empty"

    def test_search_with_both_filters(self, search_tool):
        """Test search with both course and lesson filters"""
        result = search_tool.execute(
            query="ChromaDB",
            course_name="Test Course on RAG",
            lesson_number=1
        )

        print(f"\n=== Both Filters Test ===")
        print(f"Query: 'ChromaDB'")
        print(f"Course: 'Test Course on RAG'")
        print(f"Lesson: 1")
        print(f"Result: {result}")
        print(f"Sources: {search_tool.last_sources}")

        assert isinstance(result, str), "Result should be a string"

    def test_search_nonexistent_course(self, search_tool):
        """Test search for non-existent course"""
        result = search_tool.execute(
            query="anything",
            course_name="Nonexistent Course"
        )

        print(f"\n=== Nonexistent Course Test ===")
        print(f"Course: 'Nonexistent Course'")
        print(f"Result: {result}")

        assert isinstance(result, str), "Result should be a string"
        assert "No course found" in result or "No relevant content" in result, \
            "Should indicate course not found"

    def test_search_empty_query(self, search_tool):
        """Test search with empty query"""
        result = search_tool.execute(query="")

        print(f"\n=== Empty Query Test ===")
        print(f"Result: {result}")

        assert isinstance(result, str), "Result should be a string"

    def test_sources_tracking(self, search_tool):
        """Test that sources are properly tracked"""
        result = search_tool.execute(query="RAG")

        print(f"\n=== Sources Tracking Test ===")
        print(f"Last sources: {search_tool.last_sources}")
        print(f"Source count: {len(search_tool.last_sources)}")

        assert isinstance(search_tool.last_sources, list), "Sources should be a list"

        if len(search_tool.last_sources) > 0:
            source = search_tool.last_sources[0]
            assert isinstance(source, dict), "Each source should be a dict"
            assert "text" in source, "Source should have 'text' field"
            assert "url" in source, "Source should have 'url' field"
            print(f"Sample source: {source}")

    def test_result_format(self, search_tool):
        """Test that results are properly formatted"""
        result = search_tool.execute(query="RAG")

        print(f"\n=== Result Format Test ===")
        print(f"Result preview: {result[:200] if len(result) > 200 else result}")

        # Check for expected format: [Course Title - Lesson X]\ncontent
        assert "[" in result, "Result should contain course/lesson context in brackets"
        assert "]" in result, "Result should contain closing bracket"


def test_tool_definition_structure(search_tool):
    """Test that tool definition has correct structure for Anthropic API"""
    tool_def = search_tool.get_tool_definition()

    print(f"\n=== Tool Definition Test ===")
    print(f"Tool definition: {tool_def}")

    assert "name" in tool_def, "Tool definition must have 'name'"
    assert "description" in tool_def, "Tool definition must have 'description'"
    assert "input_schema" in tool_def, "Tool definition must have 'input_schema'"

    schema = tool_def["input_schema"]
    assert schema["type"] == "object", "Schema type must be 'object'"
    assert "properties" in schema, "Schema must have 'properties'"
    assert "query" in schema["properties"], "Schema must have 'query' property"
    assert "required" in schema, "Schema must have 'required' field"
    assert "query" in schema["required"], "'query' must be required"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
