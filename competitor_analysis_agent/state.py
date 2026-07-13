from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    """
    Represents the shared state of the LangGraph agent.
    Each node in the graph reads from and writes to this state.
    """
    # Inputs
    company: str                  # Target company/product to analyze
    industry: str                 # The industry sector
    
    # Processed / Intermediate data
    queries: Optional[List[str]]          # Generated search queries
    raw_search_data: Optional[str]        # Aggregated search results text
    benchmarks: Optional[Dict[str, Any]]  # Standard metrics retrieved for the industry
    
    # Synthesized insights
    competitors: Optional[List[Dict[str, Any]]] # Extracted list of competitors with details
    swot: Optional[Dict[str, str]]        # SWOT Analysis (Strengths, Weaknesses, Opportunities, Threats)
    
    # Outputs
    report_content: Optional[str]         # Generated markdown report content
    report_path: Optional[str]            # Saved file path of the final report
    error: Optional[str]                  # Holds error details if any step fails
