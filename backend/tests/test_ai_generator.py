"""
Tests for AIGenerator tool calling functionality
"""
import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import anthropic

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from ai_generator import AIGenerator
from config import config


class TestAIGeneratorToolCalling:
    """Test cases for AIGenerator tool calling"""

    @pytest.fixture
    def ai_generator(self):
        """Create AIGenerator instance (requires API key)"""
        # Skip if no API key
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("ANTHROPIC_API_KEY not configured")
        return AIGenerator(config.ANTHROPIC_API_KEY, config.ANTHROPIC_MODEL)

    def test_tool_definitions_passed_to_api(self, ai_generator, tool_manager):
        """Test that tool definitions are correctly passed to Claude API"""
        tools = tool_manager.get_tool_definitions()

        print(f"\n=== Tool Definitions Test ===")
        print(f"Number of tools: {len(tools)}")
        print(f"Tools: {tools}")

        assert len(tools) > 0, "Should have at least one tool"

        # Check structure
        for tool in tools:
            assert "name" in tool, f"Tool missing 'name': {tool}"
            assert "description" in tool, f"Tool missing 'description': {tool}"
            assert "input_schema" in tool, f"Tool missing 'input_schema': {tool}"

    @patch('anthropic.Anthropic')
    def test_generate_response_with_tools(self, mock_anthropic_class, tool_manager):
        """Test that generate_response properly handles tools parameter"""
        # Create mock client
        mock_client = Mock()
        mock_anthropic_class.return_value = mock_client

        # Create mock response (no tool use)
        mock_response = Mock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [Mock(text="This is a test response")]
        mock_client.messages.create.return_value = mock_response

        # Create AI generator
        ai_gen = AIGenerator("fake-api-key", "claude-sonnet-4")

        # Get tools
        tools = tool_manager.get_tool_definitions()

        # Generate response
        result = ai_gen.generate_response(
            query="What is RAG?",
            tools=tools,
            tool_manager=tool_manager
        )

        print(f"\n=== Generate Response Test ===")
        print(f"Result: {result}")
        print(f"API called: {mock_client.messages.create.called}")

        # Verify API was called with tools
        assert mock_client.messages.create.called, "API should be called"
        call_kwargs = mock_client.messages.create.call_args[1]

        print(f"API call kwargs keys: {call_kwargs.keys()}")
        print(f"Tools param present: {'tools' in call_kwargs}")

        if 'tools' in call_kwargs:
            print(f"Tools passed to API: {call_kwargs['tools']}")
            assert call_kwargs['tools'] == tools, "Tools should be passed to API"

    @patch('anthropic.Anthropic')
    def test_tool_execution_flow(self, mock_anthropic_class, tool_manager, search_tool):
        """Test the complete tool execution flow"""
        # Create mock client
        mock_client = Mock()
        mock_anthropic_class.return_value = mock_client

        # Create mock initial response with tool use
        mock_tool_block = Mock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.id = "toolu_123"
        mock_tool_block.name = "search_course_content"
        mock_tool_block.input = {"query": "RAG"}

        mock_initial_response = Mock()
        mock_initial_response.stop_reason = "tool_use"
        mock_initial_response.content = [mock_tool_block]

        # Create mock final response after tool use
        mock_final_response = Mock()
        mock_final_response.stop_reason = "end_turn"
        mock_final_response.content = [Mock(text="RAG stands for Retrieval Augmented Generation")]

        # Set up mock to return different responses
        mock_client.messages.create.side_effect = [mock_initial_response, mock_final_response]

        # Create AI generator
        ai_gen = AIGenerator("fake-api-key", "claude-sonnet-4")

        # Generate response
        tools = tool_manager.get_tool_definitions()
        result = ai_gen.generate_response(
            query="What is RAG?",
            tools=tools,
            tool_manager=tool_manager
        )

        print(f"\n=== Tool Execution Flow Test ===")
        print(f"Final result: {result}")
        print(f"API call count: {mock_client.messages.create.call_count}")

        # Verify flow
        assert mock_client.messages.create.call_count == 2, "Should make 2 API calls (initial + follow-up)"
        assert result == "RAG stands for Retrieval Augmented Generation", "Should return final response"

    def test_system_prompt_includes_tool_info(self, ai_generator):
        """Test that system prompt mentions available tools"""
        system_prompt = ai_generator.SYSTEM_PROMPT

        print(f"\n=== System Prompt Test ===")
        print(f"System prompt length: {len(system_prompt)}")
        print(f"System prompt preview:\n{system_prompt[:500]}")

        # Check for tool mentions
        assert "search_course_content" in system_prompt or "tool" in system_prompt.lower(), \
            "System prompt should mention tools"

    @patch('anthropic.Anthropic')
    def test_sequential_tool_calls(self, mock_anthropic_class, tool_manager):
        """Test that multiple sequential tool calls work correctly"""
        # Create mock client
        mock_client = Mock()
        mock_anthropic_class.return_value = mock_client

        # Round 1: Claude requests get_course_outline
        mock_tool_block_1 = Mock()
        mock_tool_block_1.type = "tool_use"
        mock_tool_block_1.id = "toolu_001"
        mock_tool_block_1.name = "get_course_outline"
        mock_tool_block_1.input = {"course_name": "MCP"}

        response_1 = Mock()
        response_1.stop_reason = "tool_use"
        response_1.content = [mock_tool_block_1]

        # Round 2: Claude requests search_course_content
        mock_tool_block_2 = Mock()
        mock_tool_block_2.type = "tool_use"
        mock_tool_block_2.id = "toolu_002"
        mock_tool_block_2.name = "search_course_content"
        mock_tool_block_2.input = {"query": "servers", "course_name": "MCP"}

        response_2 = Mock()
        response_2.stop_reason = "tool_use"
        response_2.content = [mock_tool_block_2]

        # Round 3: Claude provides final answer
        response_3 = Mock()
        response_3.stop_reason = "end_turn"
        response_3.content = [Mock(text="The MCP course covers servers in lessons 4, 6, and 8.", type="text")]

        # Set up mock to return different responses for each call
        mock_client.messages.create.side_effect = [response_1, response_2, response_3]

        # Create AI generator
        ai_gen = AIGenerator("fake-api-key", "claude-sonnet-4")

        # Generate response
        tools = tool_manager.get_tool_definitions()
        result = ai_gen.generate_response(
            query="What lessons in the MCP course cover servers?",
            tools=tools,
            tool_manager=tool_manager
        )

        print(f"\n=== Sequential Tool Calls Test ===")
        print(f"Final result: {result}")
        print(f"API call count: {mock_client.messages.create.call_count}")

        # Verify flow
        assert mock_client.messages.create.call_count == 3, \
            "Should make 3 API calls (tool call 1 + tool call 2 + final response)"
        assert result == "The MCP course covers servers in lessons 4, 6, and 8.", \
            "Should return final synthesized response"

        # Verify messages chain grew correctly
        final_call_kwargs = mock_client.messages.create.call_args_list[2][1]
        messages = final_call_kwargs["messages"]
        print(f"Message chain length: {len(messages)}")
        # Should have: user query + asst response 1 + tool results 1 + asst response 2 + tool results 2
        assert len(messages) == 5, "Message chain should have 5 messages after 2 tool rounds"

    @patch('anthropic.Anthropic')
    def test_max_rounds_limit(self, mock_anthropic_class, tool_manager):
        """Test that max_tool_rounds limit is enforced"""
        # Create mock client
        mock_client = Mock()
        mock_anthropic_class.return_value = mock_client

        # Always return tool_use (simulating Claude always wanting more tools)
        mock_tool_block = Mock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.id = "toolu_endless"
        mock_tool_block.name = "search_course_content"
        mock_tool_block.input = {"query": "test"}

        tool_use_response = Mock()
        tool_use_response.stop_reason = "tool_use"
        tool_use_response.content = [mock_tool_block]

        # Final response after max rounds
        final_response = Mock()
        final_response.stop_reason = "end_turn"
        final_response.content = [Mock(text="Final answer", type="text")]

        # Return tool_use twice, then final
        mock_client.messages.create.side_effect = [
            tool_use_response,  # Round 1
            tool_use_response,  # Round 2
            final_response      # Final call after max rounds
        ]

        # Create AI generator
        ai_gen = AIGenerator("fake-api-key", "claude-sonnet-4")

        # Generate response
        tools = tool_manager.get_tool_definitions()
        result = ai_gen.generate_response(
            query="Test query",
            tools=tools,
            tool_manager=tool_manager,
            max_tool_rounds=2
        )

        print(f"\n=== Max Rounds Limit Test ===")
        print(f"API call count: {mock_client.messages.create.call_count}")
        print(f"Result: {result}")

        # Should make exactly 3 calls: 2 tool rounds + 1 final
        assert mock_client.messages.create.call_count == 3, \
            "Should make 3 API calls (2 tool rounds + final call)"
        assert result == "Final answer", "Should return final response"


class TestAIGeneratorIntegration:
    """Integration tests with real API (requires API key and internet)"""

    @pytest.fixture
    def ai_generator(self):
        """Create AIGenerator instance (requires API key)"""
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("ANTHROPIC_API_KEY not configured")
        return AIGenerator(config.ANTHROPIC_API_KEY, config.ANTHROPIC_MODEL)

    @pytest.mark.integration
    def test_real_api_call_without_tools(self, ai_generator):
        """Test real API call without tools (requires API key)"""
        result = ai_generator.generate_response(
            query="What is 2+2?"
        )

        print(f"\n=== Real API Call Test (No Tools) ===")
        print(f"Result: {result}")

        assert isinstance(result, str), "Result should be a string"
        assert len(result) > 0, "Result should not be empty"

    @pytest.mark.integration
    def test_real_api_call_with_tools(self, ai_generator, tool_manager):
        """Test real API call with tools - verify tool is considered"""
        tools = tool_manager.get_tool_definitions()

        result = ai_generator.generate_response(
            query="Search for information about RAG in the Test Course",
            tools=tools,
            tool_manager=tool_manager
        )

        print(f"\n=== Real API Call Test (With Tools) ===")
        print(f"Query: 'Search for information about RAG in the Test Course'")
        print(f"Result: {result}")
        print(f"Sources after call: {tool_manager.get_last_sources()}")

        assert isinstance(result, str), "Result should be a string"
        assert len(result) > 0, "Result should not be empty"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
