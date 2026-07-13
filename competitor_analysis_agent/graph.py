from langgraph.graph import StateGraph, END
from competitor_analysis_agent.state import AgentState
from competitor_analysis_agent.nodes import (
    research_node,
    synthesis_node,
    swot_node,
    compiler_node
)

def build_competitor_analysis_graph():
    """
    Assembles and compiles the StateGraph for the competitor analysis agent.
    Defines the nodes and linear flow of state data.
    """
    # 1. Initialize the graph with the shared AgentState schema
    workflow = StateGraph(AgentState)
    
    # 2. Add nodes to the graph
    workflow.add_node("research", research_node)
    workflow.add_node("synthesis", synthesis_node)
    workflow.add_node("swot", swot_node)
    workflow.add_node("compiler", compiler_node)
    
    # 3. Define control flow (entry point and edges)
    # The state starts at the 'research' node, passes to 'synthesis', then to 'swot',
    # and finally compiles the report at 'compiler'.
    workflow.set_entry_point("research")
    
    workflow.add_edge("research", "synthesis")
    workflow.add_edge("synthesis", "swot")
    workflow.add_edge("swot", "compiler")
    workflow.add_edge("compiler", END)
    
    # 4. Compile the graph into a runnable LangGraph application
    app = workflow.compile()
    return app
