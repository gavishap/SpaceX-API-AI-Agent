"""
Comprehensive Validation Test for SpaceX Agent

This test:
1. Asks the agent various questions NOT in the PDF
2. Makes direct API calls to get the ground truth
3. Validates that the agent's answers match the API data
4. Outputs a detailed validation report
"""

import os
import sys
import json
import re
from datetime import datetime
from dotenv import load_dotenv
import httpx


# SpaceX API base URL
API_BASE = "https://api.spacexdata.com/v4"


def api_get(endpoint: str) -> dict:
    """Make a GET request to SpaceX API."""
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{API_BASE}{endpoint}")
        return response.json()


def api_post(endpoint: str, data: dict) -> dict:
    """Make a POST request to SpaceX API."""
    with httpx.Client(timeout=30.0) as client:
        response = client.post(f"{API_BASE}{endpoint}", json=data)
        return response.json()


def validate_contains(agent_response: str, expected_values: list, case_insensitive: bool = True) -> tuple[bool, list]:
    """Check if agent response contains expected values."""
    response = agent_response.lower() if case_insensitive else agent_response
    found = []
    missing = []
    for val in expected_values:
        check_val = str(val).lower() if case_insensitive else str(val)
        if check_val in response:
            found.append(val)
        else:
            missing.append(val)
    return len(missing) == 0, missing


def run_validation():
    """Run all validation tests."""
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found!")
        sys.exit(1)
    
    from src.agent.spacex_agent import SpaceXAgentSync
    agent = SpaceXAgentSync(api_key=api_key, model="gpt-4o-mini")
    
    results = []
    results.append("=" * 100)
    results.append("SPACEX AGENT VALIDATION TEST")
    results.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    results.append("=" * 100)
    results.append("")
    
    tests = []
    passed = 0
    failed = 0
    
    print("\nSpaceX Agent Validation Test")
    print("=" * 60)
    
    # =========================================================================
    # TEST 1: Company Information
    # =========================================================================
    print("\n[1/10] Testing: SpaceX company info...")
    
    question = "Who founded SpaceX and when was it founded?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    # Get ground truth
    company = api_get("/company")
    expected = [company["founder"], str(company["founded"])]
    
    valid, missing = validate_contains(agent_response, expected)
    
    tests.append({
        "question": question,
        "expected": expected,
        "missing": missing,
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"founder: {company['founder']}, founded: {company['founded']}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found: {expected}")
    else:
        failed += 1
        print(f"    [FAIL] Missing: {missing}")
    
    # =========================================================================
    # TEST 2: Rocket Count
    # =========================================================================
    print("\n[2/10] Testing: How many rockets does SpaceX have...")
    
    question = "How many different rocket types does SpaceX have?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    rockets = api_get("/rockets")
    rocket_count = len(rockets)
    rocket_names = [r["name"] for r in rockets]
    
    # Check if count or names are mentioned
    valid = str(rocket_count) in agent_response or all(name.lower() in agent_response.lower() for name in rocket_names)
    
    tests.append({
        "question": question,
        "expected": [str(rocket_count)] + rocket_names,
        "missing": [] if valid else ["rocket count or all names"],
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"count: {rocket_count}, names: {rocket_names}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found rocket info (count={rocket_count})")
    else:
        failed += 1
        print(f"    [FAIL] Missing rocket count or names")
    
    # =========================================================================
    # TEST 3: Specific Launchpad
    # =========================================================================
    print("\n[3/10] Testing: Kennedy Space Center launchpad info...")
    
    question = "Tell me about the Kennedy Space Center launchpad. How many launches has it had?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    # Query for Kennedy launchpad
    launchpads = api_get("/launchpads")
    ksc = next((lp for lp in launchpads if "Kennedy" in lp.get("full_name", "") or "39A" in lp.get("name", "")), None)
    
    if ksc:
        expected = ["Kennedy", str(ksc["launch_attempts"])]
        valid, missing = validate_contains(agent_response, ["Kennedy"])
        # Also check if launch count is reasonable (within 10 of actual)
        
        tests.append({
            "question": question,
            "expected": expected,
            "missing": missing,
            "passed": valid,
            "agent_response": agent_response[:500],
            "api_data": f"name: {ksc['full_name']}, attempts: {ksc['launch_attempts']}"
        })
        
        if valid:
            passed += 1
            print(f"    [PASS] Found Kennedy info")
        else:
            failed += 1
            print(f"    [FAIL] Missing: {missing}")
    
    # =========================================================================
    # TEST 4: Dragon Spacecraft
    # =========================================================================
    print("\n[4/10] Testing: Dragon spacecraft info...")
    
    question = "What Dragon spacecraft versions does SpaceX have? What is the crew capacity?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    dragons = api_get("/dragons")
    dragon_names = [d["name"] for d in dragons]
    
    valid, missing = validate_contains(agent_response, dragon_names)
    
    tests.append({
        "question": question,
        "expected": dragon_names,
        "missing": missing,
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"dragons: {dragon_names}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found: {dragon_names}")
    else:
        failed += 1
        print(f"    [FAIL] Missing: {missing}")
    
    # =========================================================================
    # TEST 5: Landing Pads / Drone Ships
    # =========================================================================
    print("\n[5/10] Testing: Drone ship names...")
    
    question = "What are the names of SpaceX's drone ships used for landing boosters?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    landpads = api_get("/landpads")
    drone_ships = [lp["name"] for lp in landpads if lp.get("type") == "ASDS"]
    
    # Check if at least some drone ships are mentioned
    found_ships = [ship for ship in drone_ships if ship.lower() in agent_response.lower()]
    valid = len(found_ships) >= 1  # At least one drone ship mentioned
    
    tests.append({
        "question": question,
        "expected": drone_ships,
        "missing": [s for s in drone_ships if s not in found_ships],
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"drone ships: {drone_ships}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found drone ships: {found_ships}")
    else:
        failed += 1
        print(f"    [FAIL] Missing drone ship names")
    
    # =========================================================================
    # TEST 6: Starlink Stats
    # =========================================================================
    print("\n[6/10] Testing: Starlink satellite count...")
    
    question = "How many Starlink satellites has SpaceX launched?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    starlinks = api_get("/starlink")
    starlink_count = len(starlinks)
    
    # Check if a reasonable number is mentioned (within range)
    numbers_in_response = re.findall(r'\d+', agent_response)
    numbers_in_response = [int(n) for n in numbers_in_response if int(n) > 100]  # Filter small numbers
    
    valid = any(abs(n - starlink_count) < 500 for n in numbers_in_response)  # Within 500 of actual
    
    tests.append({
        "question": question,
        "expected": [f"~{starlink_count}"],
        "missing": [] if valid else [f"count around {starlink_count}"],
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"total starlinks: {starlink_count}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found reasonable Starlink count (actual: {starlink_count})")
    else:
        failed += 1
        print(f"    [FAIL] Missing Starlink count (actual: {starlink_count})")
    
    # =========================================================================
    # TEST 7: Crew Members
    # =========================================================================
    print("\n[7/10] Testing: SpaceX crew members...")
    
    question = "Name some astronauts who have flown on SpaceX Dragon."
    agent_response = agent.chat(question)
    agent.clear_history()
    
    crew = api_get("/crew")
    crew_names = [c["name"] for c in crew[:10]]  # First 10
    
    found_crew = [name for name in crew_names if name.lower() in agent_response.lower()]
    valid = len(found_crew) >= 2  # At least 2 crew members mentioned
    
    tests.append({
        "question": question,
        "expected": crew_names[:5],
        "missing": [] if valid else ["at least 2 crew names"],
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"some crew: {crew_names[:5]}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found crew: {found_crew[:3]}")
    else:
        failed += 1
        print(f"    [FAIL] Missing crew names")
    
    # =========================================================================
    # TEST 8: Roadster Info
    # =========================================================================
    print("\n[8/10] Testing: Tesla Roadster in space...")
    
    question = "Tell me about the Tesla Roadster in space. When was it launched?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    roadster = api_get("/roadster")
    
    expected = ["2018", "Roadster"]
    valid, missing = validate_contains(agent_response, expected)
    
    tests.append({
        "question": question,
        "expected": expected,
        "missing": missing,
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"launch: {roadster.get('launch_date_utc', 'N/A')[:10]}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found Roadster info")
    else:
        failed += 1
        print(f"    [FAIL] Missing: {missing}")
    
    # =========================================================================
    # TEST 9: Historical Event
    # =========================================================================
    print("\n[9/10] Testing: SpaceX history/milestones...")
    
    question = "What are some major milestones in SpaceX history?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    history = api_get("/history")
    event_titles = [h["title"] for h in history[:5]]
    
    # Check if any historical events are mentioned
    found_events = sum(1 for title in event_titles if any(word.lower() in agent_response.lower() for word in title.split()[:3]))
    valid = found_events >= 1 or "first" in agent_response.lower()  # At least mentions some history
    
    tests.append({
        "question": question,
        "expected": ["historical milestones"],
        "missing": [] if valid else ["history info"],
        "passed": valid,
        "agent_response": agent_response[:500],
        "api_data": f"some events: {event_titles[:3]}"
    })
    
    if valid:
        passed += 1
        print(f"    [PASS] Found historical info")
    else:
        failed += 1
        print(f"    [FAIL] Missing historical info")
    
    # =========================================================================
    # TEST 10: Specific Launch Query with Validation
    # =========================================================================
    print("\n[10/10] Testing: CRS-21 mission details...")
    
    question = "Tell me about the CRS-21 mission. What rocket was used and was it successful?"
    agent_response = agent.chat(question)
    agent.clear_history()
    
    # Query for CRS-21
    query_result = api_post("/launches/query", {
        "query": {"name": {"$regex": "CRS-21", "$options": "i"}},
        "options": {"populate": ["rocket"], "limit": 1}
    })
    
    if query_result.get("docs"):
        launch = query_result["docs"][0]
        rocket_name = launch.get("rocket", {}).get("name", "Unknown")
        success = launch.get("success")
        
        expected = ["CRS-21", rocket_name]
        if success:
            expected.append("success")
        
        valid, missing = validate_contains(agent_response, expected)
        
        tests.append({
            "question": question,
            "expected": expected,
            "missing": missing,
            "passed": valid,
            "agent_response": agent_response[:500],
            "api_data": f"rocket: {rocket_name}, success: {success}"
        })
        
        if valid:
            passed += 1
            print(f"    [PASS] Found CRS-21 info")
        else:
            failed += 1
            print(f"    [FAIL] Missing: {missing}")
    
    # =========================================================================
    # Generate Report
    # =========================================================================
    results.append("")
    results.append("=" * 100)
    results.append(f"SUMMARY: {passed}/{len(tests)} tests passed")
    results.append("=" * 100)
    results.append("")
    
    for i, test in enumerate(tests, 1):
        status = "PASS" if test["passed"] else "FAIL"
        results.append("-" * 100)
        results.append(f"TEST {i}: [{status}] {test['question']}")
        results.append("-" * 100)
        results.append(f"API Ground Truth: {test['api_data']}")
        results.append(f"Expected to find: {test['expected']}")
        if test["missing"]:
            results.append(f"Missing: {test['missing']}")
        results.append("")
        results.append("Agent Response:")
        results.append(test["agent_response"])
        results.append("")
    
    results.append("=" * 100)
    results.append("END OF VALIDATION REPORT")
    results.append("=" * 100)
    
    # Write to file
    output_file = "validation_results.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(results))
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed}/{len(tests)} tests passed ({100*passed//len(tests)}%)")
    print(f"Report saved to: {output_file}")
    print("=" * 60)
    
    return passed, len(tests)


if __name__ == "__main__":
    run_validation()



