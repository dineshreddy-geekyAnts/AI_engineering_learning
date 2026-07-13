#!/usr/bin/env python3
"""
CLI entry point for the Competitor Analysis Agent.
Allows running the LangGraph agent workflow from the command line.

Usage:
    python main.py --company "Tesla" --industry "Automotive"
"""

import sys
import argparse
import logging
from competitor_analysis_agent.config import Config
from competitor_analysis_agent.graph import build_competitor_analysis_graph

# Setup clean visual printing format for the CLI
def print_separator():
    print("=" * 65)


def main():
    parser = argparse.ArgumentParser(
        description="Run the Autonomous Market Research & Competitor Analysis Agent."
    )
    parser.add_argument(
        "--company", 
        required=True, 
        help="The target company or product idea to analyze (e.g., 'Tesla', 'Zoom', 'Linear')."
    )
    parser.add_argument(
        "--industry", 
        required=True, 
        help="The industry sector (e.g., 'Automotive', 'SaaS', 'FinTech')."
    )
    parser.add_argument(
        "--verbose", 
        action="store_true", 
        help="Show detailed internal agent logger statements."
    )

    args = parser.parse_args()

    # Configure logging level
    log_level = logging.INFO if args.verbose else logging.WARNING
    logging.basicConfig(level=log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    # 1. Validate environment configuration
    try:
        Config.validate()
    except ValueError as e:
        print(f"\n❌ Configuration Error: {e}", file=sys.stderr)
        sys.exit(1)

    print_separator()
    print(f"🚀 Initializing Competitor Analysis Agent...")
    print(f"   Target Company: {args.company}")
    print(f"   Industry:       {args.industry}")
    print_separator()

    # 2. Build the LangGraph application
    try:
        app = build_competitor_analysis_graph()
    except Exception as e:
        print(f"❌ Failed to build LangGraph workflow: {e}", file=sys.stderr)
        sys.exit(1)

    # 3. Define initial input state
    initial_state = {
        "company": args.company,
        "industry": args.industry,
        "queries": [],
        "raw_search_data": "",
        "benchmarks": {},
        "competitors": [],
        "swot": {},
        "report_content": "",
        "report_path": "",
        "error": None
    }

    # 4. Stream and execute graph nodes sequentially
    print("🤖 Execution started. Streaming state transitions:")
    
    final_output = {}
    try:
        for event in app.stream(initial_state):
            for node_name, state_update in event.items():
                print(f"\n▶️ Running Node: [{node_name}]")
                final_output.update(state_update)
                
                # Print specific logs for each step to show the user what happened
                if node_name == "research":
                    queries = state_update.get("queries", [])
                    print(f"   🔍 Formulated search queries:")
                    for q in queries:
                        print(f"      - {q}")
                    print(f"   🌐 Executed web searches and gathered raw snippets.")
                    
                elif node_name == "synthesis":
                    comps = state_update.get("competitors", [])
                    benchmarks = state_update.get("benchmarks", {})
                    print(f"   📊 Retrieved standard benchmarks for industry: '{args.industry}'.")
                    print(f"   👥 Extracted {len(comps)} key competitors:")
                    for c in comps:
                        print(f"      - {c['name']} (Pricing: {c.get('pricing', 'Unknown')})")
                        
                elif node_name == "swot":
                    print(f"   📈 Formulated strategic SWOT matrix.")
                    
                elif node_name == "compiler":
                    report_path = state_update.get("report_path")
                    print(f"   ✍️ Compiled Markdown report successfully.")
                    
    except Exception as e:
        print(f"\n❌ Agent execution encountered an unexpected error: {e}", file=sys.stderr)
        sys.exit(1)

    # 5. Output Summary Results
    print_separator()
    if final_output.get("error"):
        print(f"❌ Run Completed with Errors: {final_output['error']}")
    else:
        print(f"🎉 Competitor Analysis Successfully Completed!")
        print(f"📂 Report Saved To: {final_output.get('report_path')}")
        print_separator()
        
        # Display a quick preview of the SWOT analysis
        swot = final_output.get("swot", {})
        if swot:
            print("📊 SWOT Analysis Preview:")
            print(f"\n   [Strengths]\n   {swot.get('strengths', 'N/A')[:220]}...")
            print(f"\n   [Weaknesses]\n   {swot.get('weaknesses', 'N/A')[:220]}...")
            print(f"\n   [Opportunities]\n   {swot.get('opportunities', 'N/A')[:220]}...")
            print(f"\n   [Threats]\n   {swot.get('threats', 'N/A')[:220]}...")
            print_separator()
            print("Tip: Open the report file above to see full pricing, competitor profiles, and search references.")
            print_separator()

if __name__ == "__main__":
    main()
