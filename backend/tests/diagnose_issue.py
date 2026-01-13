"""
Direct diagnostic script to identify the 'query failed' issue
"""
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from config import config
from rag_system import RAGSystem


def test_tool_manager():
    """Test that tool manager is properly set up"""
    print("=" * 80)
    print("TEST 1: Tool Manager Setup")
    print("=" * 80)

    rag = RAGSystem(config)

    print(f"\n[OK] Tool manager exists: {rag.tool_manager is not None}")
    print(f"[OK] Number of registered tools: {len(rag.tool_manager.tools)}")
    print(f"[OK] Tool names: {list(rag.tool_manager.tools.keys())}")

    tool_defs = rag.tool_manager.get_tool_definitions()
    print(f"[OK] Tool definitions count: {len(tool_defs)}")

    for tool_def in tool_defs:
        print(f"\n  Tool: {tool_def['name']}")
        print(f"  Description: {tool_def['description']}")
        print(f"  Required params: {tool_def['input_schema'].get('required', [])}")

    return rag


def test_direct_search(rag):
    """Test direct search tool execution"""
    print("\n" + "=" * 80)
    print("TEST 2: Direct Search Tool Execution")
    print("=" * 80)

    # Test basic search
    print("\n--- Test 2a: Basic search without filters ---")
    result = rag.tool_manager.execute_tool(
        "search_course_content",
        query="MCP"
    )
    print(f"Result type: {type(result)}")
    print(f"Result length: {len(result)}")
    print(f"Result preview: {result[:300] if len(result) > 300 else result}")
    print(f"Sources: {rag.tool_manager.get_last_sources()}")

    # Test with course name
    print("\n--- Test 2b: Search with course name filter ---")
    result = rag.tool_manager.execute_tool(
        "search_course_content",
        query="introduction",
        course_name="MCP"
    )
    print(f"Result preview: {result[:300] if len(result) > 300 else result}")

    # Check for errors
    if "error" in result.lower() or "failed" in result.lower():
        print("\n[WARN]  WARNING: Error detected in search results!")
        print(f"Full result: {result}")


def test_ai_generator_mock(rag):
    """Test AI generator setup without actually calling API"""
    print("\n" + "=" * 80)
    print("TEST 3: AI Generator Configuration")
    print("=" * 80)

    print(f"\n[OK] AI Generator exists: {rag.ai_generator is not None}")
    print(f"[OK] Model: {rag.ai_generator.model}")
    print(f"[OK] API key configured: {config.ANTHROPIC_API_KEY is not None and len(config.ANTHROPIC_API_KEY) > 0}")

    # Check system prompt
    system_prompt = rag.ai_generator.SYSTEM_PROMPT
    print(f"[OK] System prompt length: {len(system_prompt)}")
    print(f"\nSystem prompt preview:")
    print(system_prompt[:500])

    # Check for tool mentions
    if "search_course_content" in system_prompt or "tool" in system_prompt.lower():
        print("\n[OK] System prompt mentions tools")
    else:
        print("\n[WARN]  WARNING: System prompt may not mention tools")


def test_full_query_flow(rag):
    """Test full query flow (requires API key)"""
    print("\n" + "=" * 80)
    print("TEST 4: Full Query Flow (Real API Call)")
    print("=" * 80)

    if not config.ANTHROPIC_API_KEY:
        print("[WARN]  Skipping: ANTHROPIC_API_KEY not configured")
        return

    print("\n--- Test 4a: Simple content query ---")
    query = "What is MCP?"

    try:
        response, sources = rag.query(query)

        print(f"\nQuery: {query}")
        print(f"Response type: {type(response)}")
        print(f"Response length: {len(response)}")
        print(f"Response: {response}")
        print(f"\nSources count: {len(sources)}")
        print(f"Sources: {sources}")

        # Check for failure indicators
        if "query failed" in response.lower():
            print("\n[ERROR] PROBLEM FOUND: Response contains 'query failed'")
            print("This indicates the RAG system is returning an error response")
        elif "error" in response.lower():
            print("\n[WARN]  WARNING: Response contains 'error'")
        else:
            print("\n[OK] Response appears successful")

    except Exception as e:
        print(f"\n[ERROR] ERROR during query: {e}")
        import traceback
        traceback.print_exc()

    # Test another query
    print("\n--- Test 4b: Course-specific query ---")
    query = "What does the MCP course teach about servers?"

    try:
        response, sources = rag.query(query)

        print(f"\nQuery: {query}")
        print(f"Response: {response[:500]}")
        print(f"Sources: {sources}")

        if "query failed" in response.lower():
            print("\n[ERROR] PROBLEM FOUND: Response contains 'query failed'")
        else:
            print("\n[OK] Response appears successful")

    except Exception as e:
        print(f"\n[ERROR] ERROR during query: {e}")


def main():
    print("\n" + "=" * 80)
    print("RAG SYSTEM DIAGNOSTIC TOOL")
    print("=" * 80)
    print("\nThis script will test each component of the RAG system")
    print("to identify where the 'query failed' issue originates.\n")

    try:
        # Test 1: Tool manager setup
        rag = test_tool_manager()

        # Test 2: Direct search
        test_direct_search(rag)

        # Test 3: AI generator
        test_ai_generator_mock(rag)

        # Test 4: Full query flow
        test_full_query_flow(rag)

        print("\n" + "=" * 80)
        print("DIAGNOSTIC COMPLETE")
        print("=" * 80)

    except Exception as e:
        print(f"\n[ERROR] FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
