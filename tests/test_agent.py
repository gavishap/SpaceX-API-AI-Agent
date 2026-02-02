"""
Test the SpaceX Agent with example queries from the PDF requirements.
Results are saved to test_results.txt for review.

PDF Example queries:
1. "When was the last SpaceX launch?"
2. "What's the next SpaceX launch and where is it happening?"
3. "How many launches did SpaceX complete in 2024?"
4. "Which rocket was used for the Starlink 9-1 mission?"
5. "Show me all successful Falcon 9 launches."
6. "What was the outcome of the first Falcon Heavy launch?"
7. "Tell me about the most recent launch from Vandenberg."
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv


def test_agent():
    """Test the agent with example queries and save results to file."""
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found!")
        sys.exit(1)
    
    # Use the sync agent for simpler testing
    from src.agent.spacex_agent import SpaceXAgentSync
    agent = SpaceXAgentSync(api_key=api_key, model="gpt-4o-mini")
    
    # All test queries from the PDF
    test_queries = [
        # Original PDF queries
        "When was the last SpaceX launch?",
        "What's the next SpaceX launch and where is it happening?",
        "How many launches did SpaceX complete in 2024?",
        "Which rocket was used for the Starlink 9-1 mission?",
        "Show me all successful Falcon 9 launches.",
        "What was the outcome of the first Falcon Heavy launch?",
        "Tell me about the most recent launch from Vandenberg.",
    ]
    
    # Output file
    output_file = "test_results.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    results = []
    results.append("=" * 80)
    results.append(f"SPACEX AGENT TEST RESULTS")
    results.append(f"Generated: {timestamp}")
    results.append("=" * 80)
    results.append("")
    
    print(f"\nSpaceX Agent Test Suite")
    print(f"Testing {len(test_queries)} queries from PDF...")
    print(f"Results will be saved to: {output_file}\n")
    
    for i, query in enumerate(test_queries, 1):
        print(f"[{i}/{len(test_queries)}] Testing: {query[:50]}...")
        
        results.append("-" * 80)
        results.append(f"QUERY {i}: {query}")
        results.append("-" * 80)
        
        try:
            response = agent.chat(query)
            results.append("")
            results.append("RESPONSE:")
            results.append(response)
            results.append("")
            print(f"    [OK] Got response ({len(response)} chars)")
            
        except Exception as e:
            results.append("")
            results.append(f"ERROR: {str(e)}")
            results.append("")
            print(f"    [FAILED] {e}")
        
        # Clear history between tests for independent evaluation
        agent.clear_history()
        results.append("")
    
    results.append("=" * 80)
    results.append("END OF TEST RESULTS")
    results.append("=" * 80)
    
    # Write results to file
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(results))
    
    print(f"\nTest completed! Results saved to: {output_file}")
    print(f"Open the file to review all responses.")


if __name__ == "__main__":
    test_agent()
