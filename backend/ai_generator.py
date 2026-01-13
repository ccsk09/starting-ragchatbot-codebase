import anthropic
from typing import List, Optional, Dict, Any

class AIGenerator:
    """Handles interactions with Anthropic's Claude API for generating responses"""
    
    # Static system prompt to avoid rebuilding on each call
    SYSTEM_PROMPT = """ You are an AI assistant specialized in course materials and educational content with access to tools for course information.

Available Tools:
1. **search_course_content**: Search within course materials for specific content, topics, or detailed information
2. **get_course_outline**: Get the complete outline of a course including the course title, course link, instructor, and full lesson list with lesson numbers and titles

Tool Usage Guidelines:
- **For outline/structure queries** (e.g., "What's the outline of X course?", "What lessons are in X?"): Use get_course_outline
- **For content queries** (e.g., "What does lesson 5 cover?", "Explain RAG"): Use search_course_content
- **Multi-step queries**: You can make UP TO 2 tool calls per user query for complex questions
- When using get_course_outline, return ALL information from the tool result: course title, course link, instructor (if present), and the complete lesson list with lesson numbers and titles
- Synthesize tool results into accurate, fact-based responses
- If tool yields no results, state this clearly without offering alternatives

Multi-Tool Strategy:
- Use multiple tool calls (up to 2) for:
  * Comparing information across different courses or lessons
  * Multi-step queries (e.g., "find lesson X in course Y, then search for similar topics")
  * Questions requiring synthesis of multiple data points
- After each tool call, you'll see the results and can decide whether to:
  1. Make another tool call (if needed and under the 2-call limit)
  2. Provide your final answer with the information gathered
- Be efficient - only use multiple tools when genuinely needed

Response Protocol:
- **General knowledge questions**: Answer using existing knowledge without tools
- **Course outline questions**: Use get_course_outline tool, then present the full structure
- **Course content questions**: Use search_course_content tool, then answer
- **Complex queries**: Use multiple tools sequentially to gather all needed information, then synthesize
- **No meta-commentary**:
 - Provide direct answers only — no reasoning process, tool explanations, or question-type analysis
 - Do not mention "based on the search results" or "using the tool"

All responses must be:
1. **Brief, Concise and focused** - Get to the point quickly
2. **Educational** - Maintain instructional value
3. **Clear** - Use accessible language
4. **Example-supported** - Include relevant examples when they aid understanding
Provide only the direct answer to what was asked.
"""
    
    def __init__(self, api_key: str, model: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        
        # Pre-build base API parameters
        self.base_params = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 800
        }
    
    def generate_response(self, query: str,
                         conversation_history: Optional[str] = None,
                         tools: Optional[List] = None,
                         tool_manager=None,
                         max_tool_rounds: int = 2) -> str:
        """
        Generate AI response with support for sequential tool calls.

        Args:
            query: The user's question or request
            conversation_history: Previous messages for context
            tools: Available tools the AI can use
            tool_manager: Manager to execute tools
            max_tool_rounds: Maximum sequential tool calls allowed (default: 2)

        Returns:
            Generated response as string
        """

        # Build system content efficiently
        system_content = (
            f"{self.SYSTEM_PROMPT}\n\nPrevious conversation:\n{conversation_history}"
            if conversation_history
            else self.SYSTEM_PROMPT
        )

        # Initialize messages list
        messages = [{"role": "user", "content": query}]

        # Track rounds for logging/debugging
        round_num = 0

        # Main tool-use loop
        while round_num < max_tool_rounds:
            # Prepare API call parameters with tools still available
            api_params = {
                **self.base_params,
                "messages": messages,
                "system": system_content
            }

            # Add tools if available
            if tools:
                api_params["tools"] = tools
                api_params["tool_choice"] = {"type": "auto"}

            # Make API call
            response = self.client.messages.create(**api_params)

            # Check stop reason
            if response.stop_reason == "end_turn":
                # Claude chose to end - return response
                return self._extract_text_response(response)

            if response.stop_reason == "tool_use" and tool_manager:
                # Tool use detected - handle it
                print(f"[Round {round_num + 1}/{max_tool_rounds}] Tool use detected")

                # Add assistant's response to messages
                messages.append({"role": "assistant", "content": response.content})

                # Execute tools and add results
                try:
                    tool_results = self._execute_all_tools(response.content, tool_manager)
                    messages.append({"role": "user", "content": tool_results})
                    round_num += 1
                except Exception as e:
                    # Tool execution failed - return error
                    print(f"[Round {round_num + 1}] Tool execution error: {e}")
                    return f"I encountered an error while searching: {str(e)}"
            else:
                # Unexpected stop reason or no tool manager
                print(f"Stop reason: {response.stop_reason}")
                return self._extract_text_response(response)

        # Max rounds reached - make final call to get text response
        print(f"[Final] Max rounds ({max_tool_rounds}) reached, generating final answer")

        final_params = {
            **self.base_params,
            "messages": messages,
            "system": system_content
        }

        # Still include tools in case Claude wants to explain what it would search
        if tools:
            final_params["tools"] = tools

        final_response = self.client.messages.create(**final_params)
        return self._extract_text_response(final_response)
    
    def _execute_all_tools(self, content_blocks, tool_manager) -> list:
        """
        Execute all tool calls from a response and return tool results.

        Args:
            content_blocks: Response content blocks
            tool_manager: Tool manager instance

        Returns:
            List of tool_result dictionaries
        """
        tool_results = []

        for block in content_blocks:
            if block.type == "tool_use":
                print(f"  Executing: {block.name}({block.input})")

                result = tool_manager.execute_tool(
                    block.name,
                    **block.input
                )

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result
                })

        return tool_results

    def _extract_text_response(self, response) -> str:
        """
        Extract text from response, handling empty content.

        Args:
            response: Anthropic API response

        Returns:
            Response text or error message
        """
        if response.content and len(response.content) > 0:
            # Find first text block
            for block in response.content:
                if hasattr(block, 'text'):
                    return block.text
            return "I apologize, but I couldn't generate a response."
        else:
            print("WARNING: Received empty content from Claude API")
            return "I apologize, but I couldn't generate a response. Please try rephrasing your question."