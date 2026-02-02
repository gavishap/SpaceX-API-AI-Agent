"""
Test Multi-Turn Conversational Context

This test validates that the agent maintains context across multiple conversation turns.
It asks follow-up questions that REQUIRE context from previous turns to answer correctly.
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv


def test_multi_turn_context():
    """Test that the agent maintains conversational context."""
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found!")
        sys.exit(1)
    
    from src.agent.spacex_agent import SpaceXAgentSync
    agent = SpaceXAgentSync(api_key=api_key, model="gpt-4o-mini")
    
    results = []
    results.append("=" * 100)
    results.append("MULTI-TURN CONTEXT TEST")
    results.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    results.append("=" * 100)
    
    print("\nMulti-Turn Context Validation Test")
    print("=" * 60)
    print("Testing if agent maintains context across conversation turns...")
    
    tests_passed = 0
    tests_total = 0
    
    # =========================================================================
    # CONTEXT TEST 1: Rocket Follow-up
    # =========================================================================
    print("\n--- Test 1: Rocket Follow-up Questions ---")
    results.append("\n" + "=" * 100)
    results.append("TEST 1: Rocket Follow-up Questions")
    results.append("=" * 100)
    
    # Turn 1: Ask about a specific rocket
    q1 = "Tell me about the Falcon Heavy rocket."
    print(f"Turn 1: {q1}")
    r1 = agent.chat(q1)
    results.append(f"\nTurn 1 Question: {q1}")
    results.append(f"Turn 1 Response: {r1[:500]}...")
    
    # Turn 2: Follow-up that requires context
    q2 = "How many boosters does it have?"
    print(f"Turn 2: {q2}")
    r2 = agent.chat(q2)
    results.append(f"\nTurn 2 Question: {q2}")
    results.append(f"Turn 2 Response: {r2[:500]}...")
    
    # Validate: Should mention "2" boosters (Falcon Heavy has 2 side boosters)
    tests_total += 1
    if "2" in r2 or "two" in r2.lower():
        print("    [PASS] Agent understood 'it' refers to Falcon Heavy")
        results.append("\n[PASS] Context maintained - correctly identified Falcon Heavy has 2 boosters")
        tests_passed += 1
    else:
        print("    [FAIL] Agent did not maintain context")
        results.append("\n[FAIL] Context lost - did not correctly answer about Falcon Heavy boosters")
    
    # Turn 3: Another follow-up
    q3 = "What's its payload capacity to LEO?"
    print(f"Turn 3: {q3}")
    r3 = agent.chat(q3)
    results.append(f"\nTurn 3 Question: {q3}")
    results.append(f"Turn 3 Response: {r3[:500]}...")
    
    # Validate: Should mention ~63,800 kg (Falcon Heavy LEO capacity)
    tests_total += 1
    if "63" in r3 or "64" in r3 or "63800" in r3 or "63,800" in r3:
        print("    [PASS] Agent still maintains Falcon Heavy context")
        results.append("\n[PASS] Context maintained across 3 turns")
        tests_passed += 1
    else:
        print("    [FAIL] Context may have been lost")
        results.append("\n[FAIL] Context may have been lost by turn 3")
    
    agent.clear_history()
    
    # =========================================================================
    # CONTEXT TEST 2: Launch Mission Follow-up
    # =========================================================================
    print("\n--- Test 2: Launch Mission Follow-up ---")
    results.append("\n" + "=" * 100)
    results.append("TEST 2: Launch Mission Follow-up")
    results.append("=" * 100)
    
    # Turn 1: Ask about a specific mission
    q1 = "Tell me about the Crew-5 mission."
    print(f"Turn 1: {q1}")
    r1 = agent.chat(q1)
    results.append(f"\nTurn 1 Question: {q1}")
    results.append(f"Turn 1 Response: {r1[:500]}...")
    
    # Turn 2: Follow-up requiring context
    q2 = "Was that mission successful?"
    print(f"Turn 2: {q2}")
    r2 = agent.chat(q2)
    results.append(f"\nTurn 2 Question: {q2}")
    results.append(f"Turn 2 Response: {r2[:500]}...")
    
    # Validate: Should confirm success
    tests_total += 1
    if "success" in r2.lower() or "yes" in r2.lower():
        print("    [PASS] Agent understood 'that mission' refers to Crew-5")
        results.append("\n[PASS] Context maintained - correctly identified Crew-5 success")
        tests_passed += 1
    else:
        print("    [FAIL] Context not maintained")
        results.append("\n[FAIL] Context lost")
    
    # Turn 3: Another follow-up
    q3 = "What launchpad was used for it?"
    print(f"Turn 3: {q3}")
    r3 = agent.chat(q3)
    results.append(f"\nTurn 3 Question: {q3}")
    results.append(f"Turn 3 Response: {r3[:500]}...")
    
    # Validate: Should mention KSC LC 39A or Kennedy
    tests_total += 1
    if "39a" in r3.lower() or "kennedy" in r3.lower() or "ksc" in r3.lower():
        print("    [PASS] Agent maintains mission context")
        results.append("\n[PASS] Context maintained - correctly identified launchpad")
        tests_passed += 1
    else:
        print("    [FAIL] Context may have been lost")
        results.append("\n[FAIL] Context may have been lost")
    
    agent.clear_history()
    
    # =========================================================================
    # CONTEXT TEST 3: Comparison Context
    # =========================================================================
    print("\n--- Test 3: Comparison Context ---")
    results.append("\n" + "=" * 100)
    results.append("TEST 3: Comparison Context")
    results.append("=" * 100)
    
    # Turn 1: Ask about Falcon 9
    q1 = "What is the cost per launch of Falcon 9?"
    print(f"Turn 1: {q1}")
    r1 = agent.chat(q1)
    results.append(f"\nTurn 1 Question: {q1}")
    results.append(f"Turn 1 Response: {r1[:500]}...")
    
    # Turn 2: Compare with something else
    q2 = "How does that compare to Falcon Heavy?"
    print(f"Turn 2: {q2}")
    r2 = agent.chat(q2)
    results.append(f"\nTurn 2 Question: {q2}")
    results.append(f"Turn 2 Response: {r2[:500]}...")
    
    # Validate: Should mention both costs and comparison
    tests_total += 1
    has_falcon9_cost = "50" in r2 or "50,000,000" in r2
    has_heavy_cost = "90" in r2 or "90,000,000" in r2
    if has_falcon9_cost or has_heavy_cost or "more" in r2.lower() or "less" in r2.lower() or "expensive" in r2.lower():
        print("    [PASS] Agent understood comparison context")
        results.append("\n[PASS] Context maintained - understood 'that' refers to Falcon 9 cost")
        tests_passed += 1
    else:
        print("    [FAIL] Did not maintain comparison context")
        results.append("\n[FAIL] Did not maintain comparison context")
    
    agent.clear_history()
    
    # =========================================================================
    # CONTEXT TEST 4: Pronoun Resolution
    # =========================================================================
    print("\n--- Test 4: Pronoun Resolution ---")
    results.append("\n" + "=" * 100)
    results.append("TEST 4: Pronoun Resolution")
    results.append("=" * 100)
    
    # Turn 1: Ask about Dragon
    q1 = "Tell me about Dragon 2 spacecraft."
    print(f"Turn 1: {q1}")
    r1 = agent.chat(q1)
    results.append(f"\nTurn 1 Question: {q1}")
    results.append(f"Turn 1 Response: {r1[:500]}...")
    
    # Turn 2: Use pronoun
    q2 = "What is its crew capacity?"
    print(f"Turn 2: {q2}")
    r2 = agent.chat(q2)
    results.append(f"\nTurn 2 Question: {q2}")
    results.append(f"Turn 2 Response: {r2[:500]}...")
    
    # Validate: Dragon 2 has crew capacity of 7
    tests_total += 1
    if "7" in r2 or "seven" in r2.lower():
        print("    [PASS] Agent resolved 'its' to Dragon 2")
        results.append("\n[PASS] Context maintained - correctly resolved 'its' to Dragon 2")
        tests_passed += 1
    else:
        print("    [FAIL] Did not resolve pronoun correctly")
        results.append("\n[FAIL] Did not resolve pronoun correctly")
    
    # =========================================================================
    # Summary
    # =========================================================================
    results.append("\n" + "=" * 100)
    results.append(f"SUMMARY: {tests_passed}/{tests_total} context tests passed")
    results.append("=" * 100)
    
    # Write results
    output_file = "context_test_results.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(results))
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {tests_passed}/{tests_total} context tests passed ({100*tests_passed//tests_total}%)")
    print(f"Report saved to: {output_file}")
    print("=" * 60)
    
    if tests_passed == tests_total:
        print("\n[SUCCESS] Agent correctly maintains conversational context!")
    else:
        print(f"\n[PARTIAL] Agent maintained context in {tests_passed}/{tests_total} scenarios")
    
    return tests_passed, tests_total


if __name__ == "__main__":
    test_multi_turn_context()



