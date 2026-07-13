import json
import logging
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from competitor_analysis_agent.config import Config
from competitor_analysis_agent.state import AgentState
from competitor_analysis_agent.tools import web_search, retrieve_benchmarks, save_report

# Setup logger
logger = logging.getLogger("CompetitorAgent.Nodes")

# Initialize Gemini LLM
Config.validate()
llm = ChatGoogleGenerativeAI(
    model=Config.GOOGLE_LLM_MODEL,
    google_api_key=Config.GOOGLE_API_KEY,
    temperature=0.2
)


# --- Pydantic Schemas for Structured Output ---

class SearchQueries(BaseModel):
    """List of web search queries to gather intelligence."""
    queries: List[str] = Field(
        ..., 
        description="Exactly 3 diverse search queries targeting competitor names, pricing, and product details."
    )


class CompetitorProfile(BaseModel):
    """Structured details of a competitor."""
    name: str = Field(..., description="Name of the competitor company or product")
    features: List[str] = Field(..., description="Key features or product offerings")
    pricing: str = Field(..., description="Pricing models, subscriptions, or pricing tiers if found, otherwise 'Unknown'")
    strengths: List[str] = Field(..., description="Key advantages/strengths of this competitor")
    weaknesses: List[str] = Field(
        default_factory=list, description="Key limitations/weaknesses of this competitor"
    )


class CompetitorList(BaseModel):
    """List of extracted competitor profiles."""
    competitors: List[CompetitorProfile] = Field(..., description="List of top 2 to 3 main competitors found")


class SwotAnalysis(BaseModel):
    """SWOT Analysis categories."""
    strengths: str = Field(..., description="Strengths of the target company relative to the market")
    weaknesses: str = Field(..., description="Weaknesses/gaps of the target company compared to others")
    opportunities: str = Field(..., description="Opportunities in the market for the target company to exploit")
    threats: str = Field(..., description="Threats posed by competitors or industry trends")


# --- Nodes Implementation ---

def research_node(state: AgentState) -> Dict[str, Any]:
    """
    Formulates search queries using the LLM and runs web searches to aggregate
    data about the target company and its market competitors.
    """
    company = state["company"]
    industry = state["industry"]
    logger.info(f"Node: Researching {company} in {industry} industry")
    
    # 1. Generate search queries
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert market research assistant. Generate exactly 3 targeted search queries to identify the main competitors, pricing models, and feature sets for a company in a specific industry."),
        ("user", "Company: {company}\nIndustry: {industry}")
    ])
    
    try:
        structured_llm = llm.with_structured_output(SearchQueries)
        query_chain = prompt | structured_llm
        search_queries_obj = query_chain.invoke({"company": company, "industry": industry})
        queries = search_queries_obj.queries
    except Exception as e:
        logger.error(f"Error generating search queries: {e}")
        # Fallback queries
        queries = [
            f"{company} competitors and alternatives",
            f"{company} pricing plans and features",
            f"{company} review and market share in {industry}"
        ]
    
    logger.info(f"Generated queries: {queries}")
    
    # 2. Run searches and compile results
    search_data_snippets = []
    for query in queries:
        snippet = web_search(query)
        search_data_snippets.append(f"### Query: {query}\n{snippet}\n")
    
    raw_data = "\n".join(search_data_snippets)
    
    return {
        "queries": queries,
        "raw_search_data": raw_data
    }


def synthesis_node(state: AgentState) -> Dict[str, Any]:
    """
    Parses raw search data, extracts competitor details, and retrieves
    industry standard benchmarks for comparison.
    """
    company = state["company"]
    industry = state["industry"]
    raw_search_data = state.get("raw_search_data", "")
    
    logger.info(f"Node: Synthesizing research for {company}")
    
    # 1. Retrieve local industry benchmarks
    benchmarks = retrieve_benchmarks(industry)
    
    # 2. Extract competitor details from search data using LLM structured output
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a business analyst. Read the provided web search data and extract "
            "details of the top 2-3 main competitors of the target company. "
            "For each competitor, identify their name, key features, pricing, strengths, and weaknesses."
        )),
        ("user", "Target Company: {company}\nIndustry: {industry}\n\nSearch Data:\n{search_data}")
    ])
    
    try:
        structured_llm = llm.with_structured_output(CompetitorList)
        synthesis_chain = prompt | structured_llm
        competitor_list_obj = synthesis_chain.invoke({
            "company": company,
            "industry": industry,
            "search_data": raw_search_data
        })
        competitors = [c.dict() for c in competitor_list_obj.competitors]
    except Exception as e:
        logger.error(f"Error extracting competitor profiles: {e}")
        # Fallback empty profile list
        competitors = []
    
    logger.info(f"Synthesized {len(competitors)} competitors.")
    
    return {
        "benchmarks": benchmarks,
        "competitors": competitors
    }


def swot_node(state: AgentState) -> Dict[str, Any]:
    """
    Performs a SWOT analysis of the target company based on competitor capabilities
    and industry benchmarks.
    """
    company = state["company"]
    industry = state["industry"]
    competitors = state.get("competitors", [])
    benchmarks = state.get("benchmarks", {})
    
    logger.info(f"Node: SWOT analysis for {company}")
    
    competitors_str = json.dumps(competitors, indent=2)
    benchmarks_str = json.dumps(benchmarks, indent=2)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a strategic management consultant. Perform a SWOT analysis for the target company. "
            "Evaluate its positioning compared to competitors and standard industry benchmarks. "
            "Provide highly actionable, concise details for Strengths, Weaknesses, Opportunities, and Threats."
        )),
        ("user", "Target Company: {company}\nIndustry: {industry}\n\nCompetitors:\n{competitors}\n\nIndustry Benchmarks:\n{benchmarks}")
    ])
    
    try:
        structured_llm = llm.with_structured_output(SwotAnalysis)
        swot_chain = prompt | structured_llm
        swot_obj = swot_chain.invoke({
            "company": company,
            "industry": industry,
            "competitors": competitors_str,
            "benchmarks": benchmarks_str
        })
        swot_dict = swot_obj.dict()
    except Exception as e:
        logger.error(f"Error executing SWOT analysis: {e}")
        swot_dict = {
            "strengths": "Failed to analyze strengths.",
            "weaknesses": "Failed to analyze weaknesses.",
            "opportunities": "Failed to analyze opportunities.",
            "threats": "Failed to analyze threats."
        }
        
    return {
        "swot": swot_dict
    }


def compiler_node(state: AgentState) -> Dict[str, Any]:
    """
    Compiles all research, benchmarks, and SWOT analysis into a professional
    Markdown report and saves it to a file.
    """
    company = state["company"]
    industry = state["industry"]
    queries = state.get("queries", [])
    benchmarks = state.get("benchmarks", {})
    competitors = state.get("competitors", [])
    swot = state.get("swot", {})
    
    logger.info(f"Node: Compiling final report for {company}")
    
    # Structure the report
    report_lines = []
    report_lines.append(f"# Market Research & Competitive Intelligence Report: {company}")
    report_lines.append(f"**Industry**: {industry}")
    report_lines.append(f"**Generated via**: LangChain & LangGraph Autonomous Agent (Gemini)")
    report_lines.append("\n---\n")
    
    # 1. Executive Summary / Benchmarks
    report_lines.append("## 1. Industry Benchmarks & Market Standard")
    report_lines.append("Standard operational and financial metrics in this industry sector:")
    for key, val in benchmarks.items():
        metric_name = key.replace("_", " ").title()
        report_lines.append(f"- **{metric_name}**: {val}")
    report_lines.append("")
    
    # 2. Competitor Landscaping
    report_lines.append("## 2. Competitor Landscape & Profiles")
    if not competitors:
        report_lines.append("No competitor profiles could be successfully parsed from the search results.")
    else:
        for idx, comp in enumerate(competitors, 1):
            report_lines.append(f"### 2.{idx} {comp['name']}")
            report_lines.append(f"- **Pricing Model**: {comp.get('pricing', 'Unknown')}")
            report_lines.append("- **Key Features**:")
            for feature in comp.get("features", []):
                report_lines.append(f"  - {feature}")
            report_lines.append("- **Strengths**:")
            for strength in comp.get("strengths", []):
                report_lines.append(f"  - {strength}")
            report_lines.append("- **Weaknesses**:")
            for weakness in comp.get("weaknesses", []):
                report_lines.append(f"  - {weakness}")
            report_lines.append("")
            
    # 3. SWOT Analysis
    report_lines.append("## 3. SWOT Analysis for " + company)
    report_lines.append("### Strengths")
    report_lines.append(swot.get("strengths", "N/A"))
    report_lines.append("")
    report_lines.append("### Weaknesses")
    report_lines.append(swot.get("weaknesses", "N/A"))
    report_lines.append("")
    report_lines.append("### Opportunities")
    report_lines.append(swot.get("opportunities", "N/A"))
    report_lines.append("")
    report_lines.append("### Threats")
    report_lines.append(swot.get("threats", "N/A"))
    report_lines.append("")
    
    # 4. Sources/Methodology
    report_lines.append("## 4. Methodology & Sources")
    report_lines.append(f"The agent executed these automated web searches to compile this intelligence:")
    for query in queries:
        report_lines.append(f"- Query: *{query}*")
    
    report_content = "\n".join(report_lines)
    
    # Save the report using our tool
    try:
        report_path = save_report(company, report_content)
    except Exception as e:
        logger.error(f"Failed to save report: {e}")
        return {
            "report_content": report_content,
            "error": f"Failed to save report to disk: {str(e)}"
        }
        
    return {
        "report_content": report_content,
        "report_path": report_path
    }
