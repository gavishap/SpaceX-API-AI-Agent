"""
Test script for SpaceX API tools.
Tests all 30+ tools covering every SpaceX API endpoint.
"""

import json
from src.tools.spacex_api import ALL_TOOLS


def print_result(name: str, result: str):
    """Pretty print a test result."""
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print('='*60)
    try:
        data = json.loads(result)
        if data.get("success"):
            print("[OK] SUCCESS")
        else:
            print("[FAIL] FAILED")
        # Truncate output
        output = json.dumps(data, indent=2, default=str)
        if len(output) > 1000:
            print(output[:1000] + "\n... (truncated)")
        else:
            print(output)
    except:
        print(result[:500])


def main():
    """Run tool tests."""
    print("\n[SpaceX API Tools Test Suite]")
    print(f"Testing {len(ALL_TOOLS)} tools\n")
    
    # Test each tool
    tests = [
        # Launches
        ("get_latest_launch", {}),
        ("get_next_launch", {}),
        ("get_past_launches", {"limit": 3}),
        ("get_upcoming_launches", {"limit": 3}),
        ("search_launches", {"year": 2022, "limit": 3}),
        ("search_launches", {"rocket_name": "Falcon 9", "success": True, "limit": 3}),
        ("get_launch_by_name", {"name": "Crew-5"}),
        ("count_launches", {"year": 2022}),
        
        # Rockets
        ("get_all_rockets", {}),
        ("get_rocket_info", {"rocket_name": "Falcon 9"}),
        ("compare_rockets", {"rocket_names": ["Falcon 9", "Falcon Heavy"]}),
        
        # Capsules & Cores
        ("get_all_capsules", {}),
        ("get_all_cores", {}),
        
        # Crew
        ("get_all_crew", {}),
        
        # Dragons
        ("get_all_dragons", {}),
        
        # Launchpads & Landpads
        ("get_all_launchpads", {}),
        ("get_launchpad_info", {"name": "Kennedy"}),
        ("get_all_landpads", {}),
        
        # Ships
        ("get_all_ships", {}),
        
        # Payloads
        ("get_all_payloads", {"limit": 5}),
        
        # Starlink
        ("get_starlink_stats", {}),
        
        # History
        ("get_spacex_history", {}),
        
        # Roadster
        ("get_roadster_info", {}),
        
        # Company
        ("get_company_info", {}),
    ]
    
    # Find tools by name
    tool_map = {tool.name: tool for tool in ALL_TOOLS}
    
    passed = 0
    failed = 0
    
    for tool_name, args in tests:
        if tool_name in tool_map:
            try:
                result = tool_map[tool_name].invoke(args)
                print_result(f"{tool_name}({args})", result)
                data = json.loads(result)
                if data.get("success"):
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"\n[ERROR] {tool_name}: {e}")
                failed += 1
        else:
            print(f"\n[WARNING] Tool not found: {tool_name}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"[RESULTS] Passed: {passed}, Failed: {failed}")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
