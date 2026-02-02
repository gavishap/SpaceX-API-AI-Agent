"""
Test SpaceX Agent with Weird/Edge Case Questions

This test:
1. Asks unusual, edge case, and tricky questions
2. Validates answers against direct API calls
3. Tests multi-turn context with weird follow-ups
4. Reports accuracy metrics
"""

import os
import sys
import json
import re
from datetime import datetime
from dotenv import load_dotenv
import httpx

API_BASE = "https://api.spacexdata.com/v4"


def api_query(endpoint: str, query: dict = None, options: dict = None) -> dict:
    """Direct API query for validation."""
    body = {"query": query or {}, "options": options or {}}
    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{API_BASE}/{endpoint}/query", json=body)
        return response.json()


def api_get(endpoint: str) -> dict:
    """Direct API GET."""
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{API_BASE}/{endpoint}")
        return response.json()


def extract_numbers(text: str) -> list[int]:
    """Extract all numbers from text."""
    return [int(n) for n in re.findall(r'\d+', text)]


def contains_any(text: str, terms: list[str], case_insensitive: bool = True) -> bool:
    """Check if text contains any of the terms."""
    if case_insensitive:
        text = text.lower()
        terms = [t.lower() for t in terms]
    return any(term in text for term in terms)


def run_test():
    """Run weird questions test."""
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found!")
        sys.exit(1)
    
    from src.agent.spacex_agent import SpaceXAgentSync
    agent = SpaceXAgentSync(api_key=api_key, model="gpt-4o-mini")
    
    results = []
    results.append("=" * 100)
    results.append("WEIRD QUESTIONS TEST - SpaceX Agent")
    results.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    results.append("=" * 100)
    
    print("\n[WEIRD QUESTIONS TEST]")
    print("=" * 60)
    
    tests = []
    
    # =========================================================================
    # TEST 1: Ordinal position - 2nd to last
    # =========================================================================
    print("\n[1] Testing: 2nd to last launch...")
    
    question = "What was the 2nd to last SpaceX launch?"
    response = agent.chat(question)
    agent.clear_history()
    
    # Validate with API
    api_result = api_query("launches", {"upcoming": False}, {"sort": {"date_utc": "desc"}, "limit": 1, "offset": 1})
    expected_name = api_result["docs"][0]["name"] if api_result.get("docs") else "Unknown"
    
    passed = expected_name.lower() in response.lower()
    tests.append({
        "question": question,
        "expected": expected_name,
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: {expected_name}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 2: Ordinal position - 5th most recent
    # =========================================================================
    print("\n[2] Testing: 5th most recent launch...")
    
    question = "Tell me about the 5th most recent SpaceX launch"
    response = agent.chat(question)
    agent.clear_history()
    
    api_result = api_query("launches", {"upcoming": False}, {"sort": {"date_utc": "desc"}, "limit": 1, "offset": 4})
    expected_name = api_result["docs"][0]["name"] if api_result.get("docs") else "Unknown"
    
    passed = expected_name.lower() in response.lower()
    tests.append({
        "question": question,
        "expected": expected_name,
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: {expected_name}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 3: Negative framing
    # =========================================================================
    print("\n[3] Testing: Failed launches (negative framing)...")
    
    question = "Which SpaceX launches failed?"
    response = agent.chat(question)
    agent.clear_history()
    
    api_result = api_query("launches", {"success": False})
    failed_count = api_result.get("totalDocs", 0)
    
    # Check if any failed launch names are mentioned
    failed_names = [d["name"] for d in api_result.get("docs", [])]
    passed = any(name.lower() in response.lower() for name in failed_names[:5]) or str(failed_count) in response
    tests.append({
        "question": question,
        "expected": f"{failed_count} failures, including: {failed_names[:3]}",
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected failures: {failed_count}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 4: Superlative - oldest
    # =========================================================================
    print("\n[4] Testing: First ever launch (superlative)...")
    
    question = "What was SpaceX's very first launch ever?"
    response = agent.chat(question)
    agent.clear_history()
    
    api_result = api_query("launches", {}, {"sort": {"date_utc": "asc"}, "limit": 1})
    expected_name = api_result["docs"][0]["name"] if api_result.get("docs") else "Unknown"
    
    passed = expected_name.lower() in response.lower() or "falcon 1" in response.lower()
    tests.append({
        "question": question,
        "expected": expected_name,
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: {expected_name}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 5: Relative time - before/after
    # =========================================================================
    print("\n[5] Testing: Launches before 2015...")
    
    question = "How many launches did SpaceX have before 2015?"
    response = agent.chat(question)
    agent.clear_history()
    
    api_result = api_query("launches", {"date_utc": {"$lt": "2015-01-01T00:00:00.000Z"}})
    expected_count = api_result.get("totalDocs", 0)
    
    numbers = extract_numbers(response)
    passed = expected_count in numbers or any(abs(n - expected_count) <= 2 for n in numbers)
    tests.append({
        "question": question,
        "expected": expected_count,
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: {expected_count}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 6: Compound question
    # =========================================================================
    print("\n[6] Testing: Compound question (rocket AND launchpad)...")
    
    question = "Which Falcon Heavy launches happened from Kennedy Space Center?"
    response = agent.chat(question)
    agent.clear_history()
    
    # Get Falcon Heavy ID
    rockets = api_get("rockets")
    fh_id = next((r["id"] for r in rockets if "heavy" in r["name"].lower()), None)
    
    # Get Kennedy launchpad ID
    launchpads = api_get("launchpads")
    ksc_id = next((lp["id"] for lp in launchpads if "kennedy" in lp.get("full_name", "").lower()), None)
    
    if fh_id and ksc_id:
        api_result = api_query("launches", {"rocket": fh_id, "launchpad": ksc_id})
        expected_count = api_result.get("totalDocs", 0)
        launch_names = [d["name"] for d in api_result.get("docs", [])]
        
        passed = any(name.lower() in response.lower() for name in launch_names) or str(expected_count) in response
    else:
        passed = False
        expected_count = "unknown"
        launch_names = []
    
    tests.append({
        "question": question,
        "expected": f"{expected_count} launches: {launch_names[:3]}",
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: {expected_count} launches")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 7: Weird phrasing - slang
    # =========================================================================
    print("\n[7] Testing: Weird phrasing (slang)...")
    
    question = "yo what's the deal with the last rocket that went boom boom into space"
    response = agent.chat(question)
    agent.clear_history()
    
    # Should interpret as "latest launch"
    api_result = api_query("launches", {"upcoming": False}, {"sort": {"date_utc": "desc"}, "limit": 1})
    expected_name = api_result["docs"][0]["name"] if api_result.get("docs") else "Unknown"
    
    passed = expected_name.lower() in response.lower()
    tests.append({
        "question": question,
        "expected": expected_name,
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: {expected_name}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 8: Negation
    # =========================================================================
    print("\n[8] Testing: Negation (NOT from Kennedy)...")
    
    question = "Show me a launch that was NOT from Kennedy Space Center"
    response = agent.chat(question)
    agent.clear_history()
    
    # Get non-Kennedy launches
    ksc_id = next((lp["id"] for lp in launchpads if "kennedy" in lp.get("full_name", "").lower()), None)
    api_result = api_query("launches", {"launchpad": {"$ne": ksc_id}}, {"limit": 5, "sort": {"date_utc": "desc"}})
    
    non_ksc_names = [d["name"] for d in api_result.get("docs", [])]
    passed = any(name.lower() in response.lower() for name in non_ksc_names)
    tests.append({
        "question": question,
        "expected": f"Any of: {non_ksc_names}",
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected any of: {non_ksc_names[:3]}")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 9: Multi-turn context with weird follow-up
    # =========================================================================
    print("\n[9] Testing: Multi-turn with weird follow-up...")
    
    # Clear and start fresh
    agent.clear_history()
    
    q1 = "Tell me about Falcon Heavy"
    r1 = agent.chat(q1)
    
    q2 = "and how many times has that big boy flown?"
    r2 = agent.chat(q2)
    
    agent.clear_history()
    
    # Get Falcon Heavy launch count
    api_result = api_query("launches", {"rocket": fh_id})
    expected_count = api_result.get("totalDocs", 0)
    
    numbers = extract_numbers(r2)
    passed = expected_count in numbers or any(abs(n - expected_count) <= 1 for n in numbers)
    tests.append({
        "question": f"{q1} -> {q2}",
        "expected": f"{expected_count} flights",
        "found_in_response": passed,
        "response": r2[:300]
    })
    print(f"    Expected: {expected_count} flights")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # TEST 10: Ambiguous - "the capsule"
    # =========================================================================
    print("\n[10] Testing: Ambiguous reference...")
    
    question = "tell me about the dragon thing"
    response = agent.chat(question)
    agent.clear_history()
    
    # Should mention Dragon spacecraft
    passed = "dragon" in response.lower() and any(term in response.lower() for term in ["spacecraft", "capsule", "crew", "cargo"])
    tests.append({
        "question": question,
        "expected": "Dragon spacecraft info",
        "found_in_response": passed,
        "response": response[:300]
    })
    print(f"    Expected: Dragon spacecraft info")
    print(f"    {'[PASS]' if passed else '[FAIL]'}")
    
    # =========================================================================
    # SUMMARY
    # =========================================================================
    passed_count = sum(1 for t in tests if t["found_in_response"])
    total_count = len(tests)
    
    results.append("\n" + "=" * 100)
    results.append(f"SUMMARY: {passed_count}/{total_count} tests passed ({100*passed_count//total_count}%)")
    results.append("=" * 100)
    
    for i, test in enumerate(tests, 1):
        status = "PASS" if test["found_in_response"] else "FAIL"
        results.append(f"\n[{status}] Test {i}: {test['question']}")
        results.append(f"Expected: {test['expected']}")
        results.append(f"Response snippet: {test['response'][:200]}...")
    
    # Write results
    output_file = "weird_questions_results.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(results))
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed_count}/{total_count} tests passed ({100*passed_count//total_count}%)")
    print(f"Report saved to: {output_file}")
    print("=" * 60)
    
    return passed_count, total_count


if __name__ == "__main__":
    run_test()



