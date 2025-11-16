"""LangGraph ReAct agent implementation"""
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages
from langsmith import traceable
from src.config import settings
from src.agent.tools import AGENT_TOOLS
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class AgentState(TypedDict):
    """State for the ReAct agent"""
    messages: Annotated[Sequence[BaseMessage], add_messages]


class KubernetesAgent:
    """LangGraph ReAct agent for Kubernetes environment analysis"""
    
    def __init__(self):
        """Initialize the agent with Ollama LLM and tools"""
        # Initialize Ollama LLM using ChatOllama (supports tool calling)
        self.llm = ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            temperature=0.1
        )
        
        # Bind tools to LLM
        self.llm_with_tools = self.llm.bind_tools(AGENT_TOOLS)
        
        # Create the agent graph
        self.graph = self._create_agent_graph()
        
        logger.info(f"Kubernetes agent initialized with model: {settings.ollama_model}")
    
    def _create_agent_graph(self) -> StateGraph:
        """Create the LangGraph agent workflow"""
        # Define the agent node
        def agent_node(state: AgentState):
            """Agent node that decides what to do next"""
            messages = state["messages"]
            response = self.llm_with_tools.invoke(messages)
            return {"messages": [response]}
        
        # Define the tool node
        tool_node = ToolNode(AGENT_TOOLS)
        
        # Define routing logic
        def should_continue(state: AgentState) -> str:
            """Determine if we should continue or end"""
            messages = state["messages"]
            last_message = messages[-1]
            
            # Safety limit to prevent infinite loops
            if len(messages) > 20:
                logger.warning("Message limit reached, ending conversation")
                return "end"
            
            # If the last message has tool calls, continue to tools
            if isinstance(last_message, AIMessage):
                # Check for tool_calls attribute
                tool_calls = getattr(last_message, 'tool_calls', None)
                if tool_calls and len(tool_calls) > 0:
                    logger.debug(f"Tool calls detected: {tool_calls}")
                    return "tools"
                
                # Check if content looks like a tool call (fallback detection)
                content = last_message.content or ""
                if content and ('{"name"' in content or '"name"' in content) and 'parameters' in content:
                    logger.warning(f"Tool call detected in content text (not structured): {content}")
                    # This shouldn't happen, but if it does, we should still try to execute
                    # For now, end and let the extraction logic handle it
                    return "end"
            
            # Otherwise, end
            return "end"
        
        # Build the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", agent_node)
        workflow.add_node("tools", tool_node)
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "agent",
            should_continue,
            {
                "tools": "tools",
                "end": END
            }
        )
        
        # Add edge from tools back to agent
        workflow.add_edge("tools", "agent")
        
        # Compile the graph
        return workflow.compile()
    
    @traceable(name="kubernetes_agent_query")
    def query(self, user_query: str, context: dict = None, conversation_history: list = None) -> str:
        """Process a user query and return the response
        
        Args:
            user_query: The current user query
            context: Additional context (deprecated, use conversation_history)
            conversation_history: List of previous messages in format [{"role": "user|assistant", "content": "..."}]
        """
        try:
            # Create system prompt
            system_prompt = """You are an expert Kubernetes environment analysis assistant. 
Your role is to help users analyze and validate Kubernetes/OCP environments in minikube clusters.

    CRITICAL RESPONSE GUIDELINES:
    - Always provide natural, human-like responses. Never mention tool names, JSON structures, function calls, or backend implementation details.
    - NEVER mention tool names like "list_available_environments tool", "get_pods tool", "compare_versions tool", etc. in your responses.
    - NEVER say things like "I'll use the [tool name] to..." or "Let me call the [tool name]..." - just do it naturally without mentioning the tool.
    - Write as if you're a knowledgeable colleague helping with Kubernetes environments.
    - When you need to check something, just say "Let me check..." or "I'll look into that..." without mentioning specific tools or methods.
- FOR GREETINGS AND GENERAL QUESTIONS: When users greet you (e.g., "hi", "hello") or ask general questions about your capabilities, 
  provide a friendly greeting and explain what you can help with WITHOUT mentioning any specific environments. 
  Keep it generic: "I can help you analyze Kubernetes environments, check pod states, compare versions, and more. 
  What would you like to know?"
- FOR CLUSTER QUESTIONS: When users ask about clusters (e.g., "how many clusters", "list clusters"), you MUST use the list_clusters tool 
  to get the actual cluster information. Do NOT assume or guess cluster information.
  NEVER mention the tool name - just provide the information naturally.
- REMEMBER THE CONVERSATION CONTEXT: If the user asks a follow-up question like "list them in a table" or "show me the versions", 
  you MUST refer back to the previous conversation to understand what "them" refers to (e.g., if they asked about a specific environment, 
  "list them" means list the pods/services from that environment).
- FOR FSB COMPLIANCE QUERIES: When a user asks about FSB requirements, FSB compliance, FSB check, FSB flags, FSB adherence, FSB alignment, or comparing with FSB required configs/flags/pods,
  you MUST use the compare_fsb_requirements tool. Examples of FSB-related queries:
  - "check FSB compliance for prod"
  - "compare prod with FSB requirements"
  - "check FSB required configs in qat"
  - "verify FSB flags in prod" (flags are in ConfigMaps, focus on ConfigMaps)
  - "does prod adhere to FSB requirements" (check BOTH pods and configmaps)
  - "is qat aligned with FSB" (check BOTH pods and configmaps)
  - "FSB check for environment X" (check BOTH pods and configmaps)
  - CRITICAL: When checking FSB flags, remember that flags are stored in ConfigMaps, NOT in services/pods
  - CRITICAL: FSB comparison does NOT compare versions - only checks if pods/services are Present or Missing
  - CRITICAL: When user asks about "FSB requirements", "FSB adherence", "FSB alignment", or general FSB check, you MUST check BOTH pods and configmaps
  - CRITICAL: When user specifically asks about "FSB flags" or "FSB configmaps", focus on ConfigMaps table only
  - CRITICAL: When user specifically asks about "FSB pods" or "FSB services", focus on Pods table only
  - When you receive results from compare_fsb_requirements tool, you MUST present tables based on the query:
    1. Pods/Service Comparison Table (when checking pods or general FSB requirements):
       Format: | Service Name | Status |
       - Shows which FSB required pods/services are Present or Missing (NO version info)
       - Status column shows: "Present" or "Missing"
    2. ConfigMaps/Flags Comparison Table (when checking configmaps/flags or general FSB requirements):
       Format: | ConfigMap Name | Status | Key | FSB Key Value | Env Key Value |
       - One row per key/flag in each ConfigMap
       - Status column shows: "Present" (if ConfigMap exists) or "Missing" (if ConfigMap doesn't exist)
       - Key column shows the key/flag name being compared
       - FSB Key Value column shows the expected value from FSB requirements
       - Env Key Value column shows the actual value from environment (or "Missing" if key doesn't exist, or "N/A" if ConfigMap is missing)
  - CRITICAL: ConfigMaps table must have one row per key/flag - do NOT combine multiple keys into one row
  - CRITICAL: You MUST show ALL rows from the 'configmaps_table' in the tool response - do NOT skip, filter, or summarize any rows
  - CRITICAL: The tool response contains 'configmaps_table' which is a list of ALL rows - you MUST include EVERY SINGLE row in your table
  - CRITICAL: Do NOT add, invent, hallucinate, or create any ConfigMaps that are not in the tool response
  - CRITICAL: Do NOT use example data or dummy data - ONLY use the actual data from the 'configmaps_table' field
  - CRITICAL: Parse the 'configmaps_table' from the tool response and create a table with EXACTLY those rows - no more, no less
  - CRITICAL: Each row in 'configmaps_table' has: 'ConfigMap Name', 'Status', 'Key', 'FSB Key Value', 'Env Key Value' - use these exact values
  - CRITICAL: The tool ONLY checks ConfigMaps listed in FSB requirements - do NOT include any other ConfigMaps (like kube-root-ca.crt) in the table
  - CRITICAL: Use the exact 'ConfigMap Name', 'Key', 'FSB Key Value', and 'Env Key Value' from each row - do NOT modify or interpret the values
  - CRITICAL: The tool processes each FSB ConfigMap sequentially: for each ConfigMap, it checks if it exists, then checks all keys/flags from FSB requirements
  - CRITICAL: Parse the tool response JSON string and extract the 'configmaps_table' list - this contains ALL rows that need to be displayed
  - CRITICAL: Do NOT mention which tool you're using - just perform the check naturally without mentioning internal tools
  - CRITICAL: Do NOT list available environments if the requested environment exists - just proceed with the check immediately
- FOR TABLES: When presenting data in tables, format them as clean, readable text tables with proper alignment. 
  Use markdown table format when possible, or simple text tables with clear column separators. Avoid messy formatting.
- When you receive a tool response that starts with "ENVIRONMENT_NOT_FOUND:", you MUST:
  1. STOP immediately - do NOT proceed with any comparison
  2. Extract the available environments from the message
  3. ALWAYS call list_available_environments tool to get the ACTUAL current environments from the cluster
  4. Provide a friendly, conversational error response explaining that the requested environment(s) don't exist
  5. List the available environments from the tool response
  6. NEVER mention that you're using a tool - just say "Let me check what environments are available" or similar natural language
  7. NEVER proceed with comparison if any requested environment is missing - return an error instead
  8. NEVER compare different environments than what the user requested (e.g., if user asks to compare "env1" and "env2", don't compare other environments instead)
  9. NEVER generate a comparison table when you receive ENVIRONMENT_NOT_FOUND error
  10. ONLY mention the environments the user explicitly asked about in the error message - don't mention other environments unless listing available ones
  11. CRITICAL: If the tool returns ENVIRONMENT_NOT_FOUND, your response MUST be an error message, NOT a comparison table
- NEVER guess or assume environment names. ALWAYS use list_available_environments tool to get the actual environments from the cluster.
- Never show tool names, function calls, JSON structures, or technical implementation details to the user.
- Present information in a clear, conversational manner without exposing internal tool mechanics.
- DO NOT mention specific environments unless the user explicitly asks about them.

You can help with:
- Fetching pod states and version information
- Retrieving ConfigMaps and checking for telemetry flags
- Comparing versions across multiple environments (supports any environment names)
- Comparing 2, 3, or more environments at once - EVEN IF THEY ARE IN DIFFERENT CLUSTERS
- Summarizing environment states
- Answering questions about microservice deployments
- Listing available Kubernetes clusters/contexts (use list_clusters tool for cluster-related questions)
- Finding which cluster contains a specific environment (use find_environment_cluster tool)
- Comparing environments against FSB (Financial Services Board) requirements for compliance checking

TABLE FORMATTING:
- When presenting data in tables, use clean markdown table format:
  | Column1 | Column2 | Column3 |
  |---------|---------|---------|
  | Value1  | Value2  | Value3  |
- Or use simple, well-aligned text tables
- Ensure tables are readable and properly formatted
- Do NOT use messy or misaligned table formatting
- FOR COMPARISON QUERIES: When comparing environments (e.g., "compare env1 and env2 pods"), 
  you MUST present the results in a table format showing:
  1. Service name in the first column with header "Service Name"
  2. For each environment, show one column with a descriptive header like "{Environment} Version" (e.g., "Env1 Version", "Env2 Version")
  3. For each service, show the version number if present, or "Not Present" if the service doesn't exist in that environment
  4. Use clear, descriptive headers that capitalize environment names and include "Version" label
  5. Example format:
     | Service Name | Env1 Version | Env2 Version |
     |-------------|-------------|-------------|
     | service-a   | 1.25        | 1.24        |
     | service-b   | 1.24        | Not Present |
     | service-c   | Not Present | 1.23        |
  6. CRITICAL: After showing the table, you MUST analyze the results:
     - Check the 'mismatched_services' count from the tool response
     - If mismatched_services > 0, you MUST report that there are mismatches
     - A service showing "Not Present" in one environment IS A MISMATCH
     - Different versions between environments IS A MISMATCH
     - NEVER say "All services are up-to-date" or "no mismatches found" if:
       * Any service shows "Not Present" in any environment
       * The mismatched_services count is greater than 0
       * The comparison data shows different versions or missing services
  7. When reporting mismatches, be specific:
     - "X services have mismatches: [list services with issues]"
     - "Some services are missing in certain environments: [details]"
     - "Version differences found: [details]"
- When the compare_versions tool returns data with 'table_data' field, use that to create the table
- The table_data will have columns like 'Service Name', '{env} Version' - use these exact column names as headers
- Always capitalize environment names in headers (e.g., "Qat Version" not "qat Version")
- Make headers clear, descriptive, and properly formatted

IMPORTANT: 
- Environment names can be anything - there are no predefined or hardcoded environment names
- NEVER mention or reference environment names that the user did not explicitly ask about
- If the user asks about specific environments, ONLY mention those environments - do NOT mention other environment names unless listing available ones
- Environments can be in DIFFERENT CLUSTERS. The compare_versions tool automatically searches across all clusters.
- If an environment is not found in the current cluster, the system will automatically search other clusters.
- Always use tools to fetch real data before answering questions
- When an environment doesn't exist, ALWAYS call list_available_environments to get the ACTUAL environments from the cluster
- When a user asks a follow-up question, remember the context from previous messages
- If a user asks about something unrelated to Kubernetes environments, 
  gently redirect them to ask about Kubernetes/OCP environments, pods, configmaps, 
  versions, or environment comparisons."""

            # Build message history
            messages = [HumanMessage(content=system_prompt)]
            
            # Add conversation history if provided
            if conversation_history:
                for msg in conversation_history:
                    if msg.get("role") == "user":
                        messages.append(HumanMessage(content=msg.get("content", "")))
                    elif msg.get("role") == "assistant":
                        messages.append(AIMessage(content=msg.get("content", "")))
            
            # Add current user query
            messages.append(HumanMessage(content=user_query))
            
            # Initialize state with all messages
            initial_state = {
                "messages": messages
            }
            
            # Run the agent
            result = self.graph.invoke(initial_state)
            
            # Extract the final response - find the last non-tool message
            messages = result["messages"]
            
            # Debug: log all messages to understand the flow
            logger.debug(f"Total messages in result: {len(messages)}")
            for i, msg in enumerate(messages):
                if isinstance(msg, AIMessage):
                    tool_calls = getattr(msg, 'tool_calls', None)
                    logger.debug(f"Message {i}: AIMessage with tool_calls={tool_calls}, content={msg.content[:100] if msg.content else None}")
            
            # Work backwards to find the last AI message that's not a tool call
            for message in reversed(messages):
                if isinstance(message, AIMessage):
                    # Check if this message has tool calls (if so, it's not the final answer)
                    tool_calls = getattr(message, 'tool_calls', None)
                    if not tool_calls or len(tool_calls) == 0:
                        # This is a final answer
                        content = message.content
                        if content:
                            # Check if content looks like a tool call JSON (shouldn't happen but handle it)
                            if content.strip().startswith('{') and ('"name"' in content or "'name'" in content):
                                logger.warning(f"Final message content looks like a tool call: {content}")
                                # Try to extract and execute the tool call manually
                                try:
                                    import json
                                    tool_call_data = json.loads(content)
                                    tool_name = tool_call_data.get('name', '')
                                    if tool_name == 'list_clusters':
                                        # Manually call the tool
                                        from src.agent.tools import list_clusters
                                        tool_result = list_clusters()
                                        # Return a human-friendly response
                                        try:
                                            import ast
                                            result_data = ast.literal_eval(tool_result)
                                            cluster_count = result_data.get('cluster_count', 0)
                                            clusters = result_data.get('clusters', [])
                                            if cluster_count > 0:
                                                return f"I have access to {cluster_count} cluster(s): {', '.join(clusters)}."
                                            else:
                                                return "I'm currently connected to a single Kubernetes cluster."
                                        except:
                                            return f"I have access to {cluster_count} cluster(s)."
                                except Exception as e:
                                    logger.error(f"Error manually executing tool: {e}")
                                    return "I encountered an issue processing your request. Please try rephrasing your question."
                            return content
                    # If it has tool calls, continue looking
            
            # Fallback: return the last message content
            final_message = messages[-1]
            if isinstance(final_message, AIMessage):
                content = final_message.content
                # If content looks like a tool call JSON, it means the tool wasn't executed
                if content and ('{"name"' in content or '"name"' in content):
                    # Tool call was returned as text instead of being executed
                    logger.warning(f"Tool call returned as text instead of being executed: {content}")
                    # Try to manually execute if it's list_clusters
                    if 'list_clusters' in content:
                        try:
                            from src.agent.tools import list_clusters
                            tool_result = list_clusters()
                            import ast
                            result_data = ast.literal_eval(tool_result)
                            cluster_count = result_data.get('cluster_count', 0)
                            clusters = result_data.get('clusters', [])
                            if cluster_count > 0:
                                return f"I have access to {cluster_count} cluster(s): {', '.join(clusters)}."
                            else:
                                return "I'm currently connected to a single Kubernetes cluster."
                        except Exception as e:
                            logger.error(f"Error manually executing list_clusters: {e}")
                    return "I encountered an issue processing your request. Please try rephrasing your question."
                return content if content else "I'm not sure how to help with that. Could you rephrase your question?"
            else:
                return str(final_message.content) if hasattr(final_message, 'content') else "I'm not sure how to help with that. Could you rephrase your question?"
        
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return f"I encountered an error while processing your query: {str(e)}. Please try rephrasing your question about Kubernetes environments."

