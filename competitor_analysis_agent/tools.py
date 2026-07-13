import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from langchain_community.tools import DuckDuckGoSearchRun
from competitor_analysis_agent.config import Config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CompetitorAgent.Tools")

# Initialize DuckDuckGo search tool
# This tool queries DuckDuckGo for search terms and returns raw text snippets.
try:
    search_tool = DuckDuckGoSearchRun()
except Exception as e:
    logger.warning(f"Failed to initialize DuckDuckGoSearchRun: {e}. Search queries will fallback to mock replies.")
    search_tool = None


def web_search(query: str) -> str:
    """
    Search the web for information using DuckDuckGo.
    Useful for finding competitor pricing, product updates, and news.
    """
    logger.info(f"Executing web search for: '{query}'")
    if not search_tool:
        return f"Mock Search Results: Information about '{query}' in {Config.GOOGLE_LLM_MODEL} environment."
    
    try:
        results = search_tool.run(query)
        # Check if rate limited or empty
        if not results or "Ratelimit" in results or "Too Many Requests" in results:
            logger.warning("DuckDuckGo search rate limit encountered. Returning informative fallback message.")
            return f"[Search Limit] Could not retrieve fresh results for '{query}' due to search rate limiting. Proceed with LLM knowledge fallback."
        return results
    except Exception as e:
        logger.error(f"Search tool failed: {e}")
        return f"[Search Error] Failed to retrieve search results for '{query}': {str(e)}"


def retrieve_benchmarks(industry: str) -> Dict[str, Any]:
    """
    Retrieves standard business/financial benchmarks for a specific industry sector
    from the local mock database.
    """
    logger.info(f"Retrieving industry benchmarks for: '{industry}'")
    benchmarks_file = Config.DATA_DIR / "industry_benchmarks.json"
    
    if not benchmarks_file.exists():
        logger.error(f"Benchmarks file not found at {benchmarks_file}")
        return {"error": "Industry benchmarks database not found."}
    
    try:
        with open(benchmarks_file, "r") as f:
            data = json.load(f)
        
        # Match case-insensitively or via prefix
        for key in data:
            if key.lower() in industry.lower() or industry.lower() in key.lower():
                return data[key]
        
        # Fallback to SaaS or generic if no match
        logger.warning(f"No direct match for industry '{industry}'. Defaulting to general business benchmarks.")
        return {
            "gross_margin": "40% - 60%",
            "cac_payback_months": "12 - 24 months",
            "key_growth_driver": "Customer retention and expanding lifetime value (LTV)"
        }
    except Exception as e:
        logger.error(f"Error reading benchmarks: {e}")
        return {"error": f"Failed to load benchmarks: {str(e)}"}


def save_report(company: str, content: str) -> str:
    """
    Saves the final generated competitor analysis report to a markdown file
    in the reports directory. Returns the absolute path to the saved file.
    """
    # Create web-safe filename
    safe_company_name = "".join([c if c.isalnum() else "_" for c in company.lower()])
    filename = f"{safe_company_name}_competitor_analysis.md"
    file_path = Config.REPORTS_DIR / filename
    
    logger.info(f"Saving competitor analysis report to: {file_path}")
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return str(file_path.resolve())
    except Exception as e:
        logger.error(f"Failed to save report: {e}")
        raise IOError(f"Failed to save report to {file_path}: {str(e)}")
