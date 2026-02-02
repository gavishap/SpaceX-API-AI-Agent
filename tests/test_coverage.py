"""
Test that new 13 tools can handle everything the old 31 tools could.

Old Tools (31) -> New Tools (13) Mapping:
- get_latest_launch -> get_launches(filter_type="latest")
- get_next_launch -> get_launches(filter_type="next")
- get_past_launches -> get_launches(filter_type="past")
- get_upcoming_launches -> get_launches(filter_type="upcoming")
- search_launches -> search_by_name(endpoint="launches") or query_spacex_api
- get_launch_by_name -> search_by_name(endpoint="launches")
- count_launches -> count_items(endpoint="launches")
- get_all_rockets -> get_all_items(endpoint="rockets")
- get_rocket_info -> search_by_name(endpoint="rockets") or get_by_id
- compare_rockets -> compare_items(endpoint="rockets")
- get_all_capsules -> get_all_items(endpoint="capsules")
- get_capsule_by_serial -> query_spacex_api or search_by_name
- get_all_cores -> get_all_items(endpoint="cores")
- get_core_by_serial -> query_spacex_api or search_by_name
- get_all_crew -> get_all_items(endpoint="crew")
- get_crew_member -> search_by_name(endpoint="crew")
- get_all_dragons -> get_all_items(endpoint="dragons")
- get_dragon_info -> search_by_name(endpoint="dragons")
- get_all_launchpads -> get_all_items(endpoint="launchpads")
- get_launchpad_info -> search_by_name(endpoint="launchpads")
- get_all_landpads -> get_all_items(endpoint="landpads")
- get_landpad_info -> search_by_name(endpoint="landpads")
- get_all_payloads -> get_all_items(endpoint="payloads")
- search_payloads -> query_spacex_api with filters
- get_all_ships -> get_all_items(endpoint="ships")
- get_ship_info -> search_by_name(endpoint="ships")
- get_starlink_stats -> get_all_items(endpoint="starlink") + count_items
- search_starlink -> query_spacex_api(endpoint="starlink")
- get_spacex_history -> get_all_items(endpoint="history")
- get_roadster_info -> get_roadster_info (kept)
- get_company_info -> get_company_info (kept)
"""

import os
import json
from dotenv import load_dotenv
load_dotenv()

from src.tools.spacex_api import (
    query_spacex_api,
    get_launches,
    get_launches_by_date_range,
    get_launches_by_rocket,
    get_launches_by_launchpad,
    search_by_name,
    full_text_search,
    get_all_items,
    get_by_id,
    count_items,
    compare_items,
    get_company_info,
    get_roadster_info,
)


def test_tool(name, tool_call, expected_check):
    """Run a tool and check if it returns expected data."""
    try:
        result = json.loads(tool_call)
        success = result.get("success", False)
        check_passed = expected_check(result) if success else False
        status = "[PASS]" if check_passed else "[FAIL]"
        print(f"  {status} {name}")
        return check_passed
    except Exception as e:
        print(f"  [ERROR] {name}: {e}")
        return False


def run_tests():
    print("=" * 70)
    print("COVERAGE TEST: Can 13 new tools handle what 31 old tools did?")
    print("=" * 70)
    
    passed = 0
    total = 0
    
    # =========================================================================
    # LAUNCH TOOLS (Old: 7 tools)
    # =========================================================================
    print("\n[LAUNCHES] Testing launch functionality...")
    
    # Old: get_latest_launch
    total += 1
    if test_tool(
        "get_latest_launch -> get_launches(filter_type='latest')",
        get_launches.invoke({"filter_type": "latest", "limit": 1}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_next_launch
    total += 1
    if test_tool(
        "get_next_launch -> get_launches(filter_type='next')",
        get_launches.invoke({"filter_type": "next", "limit": 1}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_past_launches
    total += 1
    if test_tool(
        "get_past_launches -> get_launches(filter_type='past')",
        get_launches.invoke({"filter_type": "past", "limit": 5}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_upcoming_launches
    total += 1
    if test_tool(
        "get_upcoming_launches -> get_launches(filter_type='upcoming')",
        get_launches.invoke({"filter_type": "upcoming", "limit": 5}),
        lambda r: r.get("success", False)  # May be empty if no upcoming
    ): passed += 1
    
    # Old: search_launches
    total += 1
    if test_tool(
        "search_launches -> search_by_name(endpoint='launches')",
        search_by_name.invoke({"endpoint": "launches", "search_term": "starlink"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_launch_by_name
    total += 1
    if test_tool(
        "get_launch_by_name -> search_by_name(endpoint='launches')",
        search_by_name.invoke({"endpoint": "launches", "search_term": "Crew-5"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: count_launches
    total += 1
    if test_tool(
        "count_launches -> count_items(endpoint='launches')",
        count_items.invoke({"endpoint": "launches"}),
        lambda r: r.get("count", 0) > 100
    ): passed += 1
    
    # =========================================================================
    # ROCKET TOOLS (Old: 3 tools)
    # =========================================================================
    print("\n[ROCKETS] Testing rocket functionality...")
    
    # Old: get_all_rockets
    total += 1
    if test_tool(
        "get_all_rockets -> get_all_items(endpoint='rockets')",
        get_all_items.invoke({"endpoint": "rockets"}),
        lambda r: len(r.get("data", [])) >= 4  # Falcon 1, 9, Heavy, Starship
    ): passed += 1
    
    # Old: get_rocket_info
    total += 1
    if test_tool(
        "get_rocket_info -> search_by_name(endpoint='rockets')",
        search_by_name.invoke({"endpoint": "rockets", "search_term": "falcon 9"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: compare_rockets
    total += 1
    if test_tool(
        "compare_rockets -> compare_items(endpoint='rockets')",
        compare_items.invoke({"endpoint": "rockets", "names": ["Falcon 9", "Falcon Heavy"]}),
        lambda r: len(r.get("comparison_data", [])) == 2
    ): passed += 1
    
    # =========================================================================
    # CAPSULE TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[CAPSULES] Testing capsule functionality...")
    
    # Old: get_all_capsules
    total += 1
    if test_tool(
        "get_all_capsules -> get_all_items(endpoint='capsules')",
        get_all_items.invoke({"endpoint": "capsules"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_capsule_by_serial
    total += 1
    if test_tool(
        "get_capsule_by_serial -> query_spacex_api",
        query_spacex_api.invoke({"endpoint": "capsules", "query": {"serial": {"$regex": "C1", "$options": "i"}}, "limit": 5}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # CORE TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[CORES] Testing core/booster functionality...")
    
    # Old: get_all_cores
    total += 1
    if test_tool(
        "get_all_cores -> get_all_items(endpoint='cores')",
        get_all_items.invoke({"endpoint": "cores"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_core_by_serial
    total += 1
    if test_tool(
        "get_core_by_serial -> query_spacex_api",
        query_spacex_api.invoke({"endpoint": "cores", "query": {"serial": {"$regex": "B1", "$options": "i"}}, "limit": 5}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # CREW TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[CREW] Testing crew functionality...")
    
    # Old: get_all_crew
    total += 1
    if test_tool(
        "get_all_crew -> get_all_items(endpoint='crew')",
        get_all_items.invoke({"endpoint": "crew"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_crew_member
    total += 1
    if test_tool(
        "get_crew_member -> search_by_name(endpoint='crew')",
        search_by_name.invoke({"endpoint": "crew", "search_term": "hurley"}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # DRAGON TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[DRAGONS] Testing Dragon spacecraft functionality...")
    
    # Old: get_all_dragons
    total += 1
    if test_tool(
        "get_all_dragons -> get_all_items(endpoint='dragons')",
        get_all_items.invoke({"endpoint": "dragons"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_dragon_info
    total += 1
    if test_tool(
        "get_dragon_info -> search_by_name(endpoint='dragons')",
        search_by_name.invoke({"endpoint": "dragons", "search_term": "dragon"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # =========================================================================
    # LAUNCHPAD TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[LAUNCHPADS] Testing launchpad functionality...")
    
    # Old: get_all_launchpads
    total += 1
    if test_tool(
        "get_all_launchpads -> get_all_items(endpoint='launchpads')",
        get_all_items.invoke({"endpoint": "launchpads"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_launchpad_info
    total += 1
    if test_tool(
        "get_launchpad_info -> search_by_name(endpoint='launchpads')",
        search_by_name.invoke({"endpoint": "launchpads", "search_term": "kennedy"}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # LANDPAD TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[LANDPADS] Testing landing pad functionality...")
    
    # Old: get_all_landpads
    total += 1
    if test_tool(
        "get_all_landpads -> get_all_items(endpoint='landpads')",
        get_all_items.invoke({"endpoint": "landpads"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_landpad_info
    total += 1
    if test_tool(
        "get_landpad_info -> search_by_name(endpoint='landpads')",
        search_by_name.invoke({"endpoint": "landpads", "search_term": "OCISLY"}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # PAYLOAD TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[PAYLOADS] Testing payload functionality...")
    
    # Old: get_all_payloads
    total += 1
    if test_tool(
        "get_all_payloads -> get_all_items(endpoint='payloads')",
        get_all_items.invoke({"endpoint": "payloads", "limit": 20}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: search_payloads
    total += 1
    if test_tool(
        "search_payloads -> query_spacex_api",
        query_spacex_api.invoke({"endpoint": "payloads", "query": {"customers": {"$in": ["NASA"]}}, "limit": 10}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # SHIP TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[SHIPS] Testing ship functionality...")
    
    # Old: get_all_ships
    total += 1
    if test_tool(
        "get_all_ships -> get_all_items(endpoint='ships')",
        get_all_items.invoke({"endpoint": "ships"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Old: get_ship_info
    total += 1
    if test_tool(
        "get_ship_info -> search_by_name(endpoint='ships')",
        search_by_name.invoke({"endpoint": "ships", "search_term": "recovery"}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # =========================================================================
    # STARLINK TOOLS (Old: 2 tools)
    # =========================================================================
    print("\n[STARLINK] Testing Starlink functionality...")
    
    # Old: get_starlink_stats
    total += 1
    if test_tool(
        "get_starlink_stats -> count_items(endpoint='starlink')",
        count_items.invoke({"endpoint": "starlink"}),
        lambda r: r.get("count", 0) > 1000  # Thousands of Starlink sats
    ): passed += 1
    
    # Old: search_starlink
    total += 1
    if test_tool(
        "search_starlink -> query_spacex_api",
        query_spacex_api.invoke({"endpoint": "starlink", "limit": 5}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # =========================================================================
    # HISTORY TOOLS (Old: 1 tool)
    # =========================================================================
    print("\n[HISTORY] Testing history functionality...")
    
    # Old: get_spacex_history
    total += 1
    if test_tool(
        "get_spacex_history -> get_all_items(endpoint='history')",
        get_all_items.invoke({"endpoint": "history"}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # =========================================================================
    # ROADSTER & COMPANY (Old: 2 tools - kept as-is)
    # =========================================================================
    print("\n[ROADSTER & COMPANY] Testing specific endpoints...")
    
    # Old: get_roadster_info (kept)
    total += 1
    if test_tool(
        "get_roadster_info (kept as-is)",
        get_roadster_info.invoke({}),
        lambda r: "data" in r
    ): passed += 1
    
    # Old: get_company_info (kept)
    total += 1
    if test_tool(
        "get_company_info (kept as-is)",
        get_company_info.invoke({}),
        lambda r: "data" in r
    ): passed += 1
    
    # =========================================================================
    # BONUS: New capabilities the old tools didn't have
    # =========================================================================
    print("\n[BONUS] Testing NEW capabilities...")
    
    # Date range queries
    total += 1
    if test_tool(
        "NEW: get_launches_by_date_range",
        get_launches_by_date_range.invoke({"start_date": "2022-01-01", "end_date": "2022-12-31", "limit": 10}),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # Rocket-specific launches
    total += 1
    if test_tool(
        "NEW: get_launches_by_rocket",
        get_launches_by_rocket.invoke({"rocket_name": "Falcon Heavy", "limit": 5}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # Launchpad-specific launches
    total += 1
    if test_tool(
        "NEW: get_launches_by_launchpad",
        get_launches_by_launchpad.invoke({"launchpad_name": "Vandenberg", "limit": 5}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # Full text search
    total += 1
    if test_tool(
        "NEW: full_text_search",
        full_text_search.invoke({"endpoint": "launches", "search_text": "crew dragon", "limit": 5}),
        lambda r: r.get("success", False)
    ): passed += 1
    
    # Complex MongoDB query
    total += 1
    if test_tool(
        "NEW: Complex query (successful launches 2020+)",
        query_spacex_api.invoke({
            "endpoint": "launches",
            "query": {"success": True, "date_utc": {"$gte": "2020-01-01T00:00:00.000Z"}},
            "sort": {"date_utc": "desc"},
            "limit": 5
        }),
        lambda r: len(r.get("data", [])) >= 1
    ): passed += 1
    
    # =========================================================================
    # SUMMARY
    # =========================================================================
    print("\n" + "=" * 70)
    print(f"RESULTS: {passed}/{total} tests passed ({100*passed//total}%)")
    print("=" * 70)
    
    if passed == total:
        print("\n[SUCCESS] All old tool functionality is covered by new tools!")
        print("Plus we have NEW capabilities (date range, rocket filter, etc.)")
    else:
        print(f"\n[WARNING] {total - passed} tests failed - review needed")
    
    return passed, total


if __name__ == "__main__":
    run_tests()



