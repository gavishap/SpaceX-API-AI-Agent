"""
SpaceX API Tools Module - Flexible Query-Based Design

This module provides flexible tools for querying the SpaceX API using MongoDB-style queries.
No hardcoded responses - all data comes from the API and is processed by the LLM.

Supports full MongoDB query syntax:
- Comparison: $eq, $ne, $gt, $gte, $lt, $lte, $in, $nin
- Logical: $and, $or, $not, $nor  
- Text: $text with $search
- Regex: $regex with $options
- Pagination: limit, offset, page, sort, select, populate
"""

import httpx
import json
from typing import Any, Optional
from langchain_core.tools import tool


BASE_URL = "https://api.spacexdata.com/v4"

# Available endpoints for reference
ENDPOINTS = {
    "launches": "/launches",
    "rockets": "/rockets", 
    "capsules": "/capsules",
    "cores": "/cores",
    "crew": "/crew",
    "dragons": "/dragons",
    "landpads": "/landpads",
    "launchpads": "/launchpads",
    "payloads": "/payloads",
    "ships": "/ships",
    "starlink": "/starlink",
    "history": "/history",
    "company": "/company",
    "roadster": "/roadster",
}


class SpaceXAPIError(Exception):
    """Custom exception for SpaceX API errors."""
    pass


def _make_request_sync(endpoint: str, method: str = "GET", json_data: Optional[dict] = None) -> Any:
    """Make a synchronous HTTP request to the SpaceX API."""
    url = f"{BASE_URL}{endpoint}"
    
    with httpx.Client(timeout=30.0) as client:
        try:
            if method == "GET":
                response = client.get(url)
            else:
                response = client.post(url, json=json_data)
            
            response.raise_for_status()
            return response.json()
            
        except httpx.TimeoutException:
            raise SpaceXAPIError(f"Request to {endpoint} timed out")
        except httpx.HTTPStatusError as e:
            raise SpaceXAPIError(f"HTTP error {e.response.status_code}: {e.response.text}")
        except Exception as e:
            raise SpaceXAPIError(f"Request failed: {str(e)}")


# =============================================================================
# CORE FLEXIBLE QUERY TOOL - The main tool for all complex queries
# =============================================================================

@tool
def query_spacex_api(
    endpoint: str,
    query: Optional[dict] = None,
    sort: Optional[dict] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
    select: Optional[dict] = None,
    populate: Optional[list] = None
) -> str:
    """
    Flexible query tool for ANY SpaceX API endpoint using MongoDB-style queries.
    
    This is the most powerful tool - use it for complex queries, filtering, sorting, and pagination.
    
    Args:
        endpoint: API endpoint - one of: launches, rockets, capsules, cores, crew, dragons,
                  landpads, launchpads, payloads, ships, starlink, history, company, roadster
        query: MongoDB query object. Examples:
               - {"success": true} - filter by field value
               - {"name": {"$regex": "starlink", "$options": "i"}} - case-insensitive regex search
               - {"date_utc": {"$gte": "2022-01-01T00:00:00.000Z"}} - date comparison
               - {"flight_number": {"$gt": 100}} - numeric comparison
               - {"$text": {"$search": "crew"}} - full text search
               - {"upcoming": false} - boolean filter
        sort: Sort order, e.g., {"date_utc": "desc"} or {"flight_number": "asc"}
        limit: Maximum number of results to return
        offset: Number of results to skip (for pagination or getting nth item)
        select: Fields to include/exclude, e.g., {"name": 1, "date_utc": 1}
        populate: Related fields to expand, e.g., ["rocket", "launchpad", "crew", "payloads"]
    
    Returns:
        JSON string with query results from the API
    
    Examples:
        - 2nd to last launch: endpoint="launches", query={"upcoming": false}, sort={"date_utc": "desc"}, limit=1, offset=1
        - Successful Falcon 9 launches: endpoint="launches", query={"success": true}, populate=["rocket"]
        - Launches from 2022: endpoint="launches", query={"date_utc": {"$gte": "2022-01-01", "$lt": "2023-01-01"}}
        - Search by name: endpoint="launches", query={"name": {"$regex": "starlink", "$options": "i"}}
    """
    try:
        # Validate endpoint
        if endpoint not in ENDPOINTS:
            return json.dumps({
                "success": False, 
                "error": f"Invalid endpoint '{endpoint}'. Valid endpoints: {list(ENDPOINTS.keys())}"
            })
        
        # Build query body
        body = {"query": query or {}, "options": {}}
        
        if sort:
            body["options"]["sort"] = sort
        if limit is not None:
            body["options"]["limit"] = limit
        if offset is not None:
            body["options"]["offset"] = offset
        if select:
            body["options"]["select"] = select
        if populate:
            body["options"]["populate"] = populate
        
        # Make the query request
        result = _make_request_sync(f"{ENDPOINTS[endpoint]}/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "endpoint": endpoint,
            "query_used": body,
            "total_results": result.get("totalDocs", len(result.get("docs", []))),
            "returned_count": len(result.get("docs", [])),
            "data": result.get("docs", result),
            "pagination": {
                "page": result.get("page"),
                "totalPages": result.get("totalPages"),
                "hasNextPage": result.get("hasNextPage"),
                "hasPrevPage": result.get("hasPrevPage"),
            } if "page" in result else None
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})
    except Exception as e:
        return json.dumps({"success": False, "error": f"Query failed: {str(e)}"})


# =============================================================================
# SIMPLE GET TOOLS - For quick, common queries
# =============================================================================

@tool
def get_launches(
    filter_type: Optional[str] = None,
    sort_order: str = "desc",
    limit: int = 10,
    offset: int = 0,
    include_details: bool = True
) -> str:
    """
    Get SpaceX launches with flexible filtering.
    
    Args:
        filter_type: One of: "all", "past", "upcoming", "latest", "next" (default: "all")
        sort_order: "asc" (oldest first) or "desc" (newest first, default)
        limit: Max results to return (default 10)
        offset: Number to skip - use offset=1 for 2nd most recent, offset=2 for 3rd, etc.
        include_details: Whether to include rocket/launchpad details (default True)
    
    Examples:
        - Most recent launch: filter_type="past", limit=1, offset=0
        - 2nd to last launch: filter_type="past", limit=1, offset=1
        - Next 5 upcoming: filter_type="upcoming", limit=5
        - 10 oldest launches: filter_type="past", sort_order="asc", limit=10
    """
    try:
        # Determine which endpoint/query to use
        if filter_type == "latest":
            data = _make_request_sync("/launches/latest")
            return json.dumps({"success": True, "data": [data] if isinstance(data, dict) else data}, default=str)
        
        if filter_type == "next":
            data = _make_request_sync("/launches/next")
            return json.dumps({"success": True, "data": [data] if isinstance(data, dict) else data}, default=str)
        
        # Build query for past/upcoming/all
        query = {}
        if filter_type == "past":
            query["upcoming"] = False
        elif filter_type == "upcoming":
            query["upcoming"] = True
        
        # Build options
        body = {
            "query": query,
            "options": {
                "sort": {"date_utc": sort_order},
                "limit": limit,
                "offset": offset,
            }
        }
        
        if include_details:
            body["options"]["populate"] = ["rocket", "launchpad"]
        
        result = _make_request_sync("/launches/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "filter": filter_type or "all",
            "sort": sort_order,
            "offset": offset,
            "total_available": result.get("totalDocs"),
            "returned_count": len(result.get("docs", [])),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def search_by_name(
    endpoint: str,
    search_term: str,
    limit: int = 10
) -> str:
    """
    Search any SpaceX endpoint by name using regex.
    
    Args:
        endpoint: One of: launches, rockets, capsules, cores, crew, dragons, 
                  landpads, launchpads, payloads, ships
        search_term: Text to search for (case-insensitive)
        limit: Max results (default 10)
    
    Examples:
        - Find Starlink missions: endpoint="launches", search_term="starlink"
        - Find Falcon rockets: endpoint="rockets", search_term="falcon"
        - Find crew member: endpoint="crew", search_term="hurley"
    """
    try:
        if endpoint not in ENDPOINTS:
            return json.dumps({"success": False, "error": f"Invalid endpoint: {endpoint}"})
        
        # Use regex search on name field
        body = {
            "query": {
                "name": {"$regex": search_term, "$options": "i"}
            },
            "options": {
                "limit": limit
            }
        }
        
        # Add populate for launches
        if endpoint == "launches":
            body["options"]["populate"] = ["rocket", "launchpad"]
        
        result = _make_request_sync(f"{ENDPOINTS[endpoint]}/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "endpoint": endpoint,
            "search_term": search_term,
            "total_matches": result.get("totalDocs", 0),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_by_id(endpoint: str, item_id: str) -> str:
    """
    Get a specific item by its ID from any endpoint.
    
    Args:
        endpoint: The API endpoint (launches, rockets, etc.)
        item_id: The unique ID of the item
    """
    try:
        if endpoint not in ENDPOINTS:
            return json.dumps({"success": False, "error": f"Invalid endpoint: {endpoint}"})
        
        data = _make_request_sync(f"{ENDPOINTS[endpoint]}/{item_id}")
        return json.dumps({"success": True, "data": data}, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_all_items(endpoint: str, limit: int = 50) -> str:
    """
    Get all items from an endpoint (rockets, dragons, launchpads, etc.).
    
    Args:
        endpoint: One of: rockets, capsules, cores, crew, dragons, landpads, 
                  launchpads, payloads, ships, starlink, history
        limit: Max items to return (default 50)
    """
    try:
        if endpoint not in ENDPOINTS:
            return json.dumps({"success": False, "error": f"Invalid endpoint: {endpoint}"})
        
        # Some endpoints don't have /query
        if endpoint in ["company", "roadster"]:
            data = _make_request_sync(ENDPOINTS[endpoint])
            return json.dumps({"success": True, "data": data}, default=str)
        
        # Use query endpoint for pagination
        body = {
            "query": {},
            "options": {"limit": limit}
        }
        
        result = _make_request_sync(f"{ENDPOINTS[endpoint]}/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "endpoint": endpoint,
            "total_count": result.get("totalDocs", 0),
            "returned_count": len(result.get("docs", [])),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_company_info() -> str:
    """Get SpaceX company information including founder, CEO, valuation, etc."""
    try:
        data = _make_request_sync("/company")
        return json.dumps({"success": True, "data": data}, default=str)
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_roadster_info() -> str:
    """Get current status of Elon's Tesla Roadster in space."""
    try:
        data = _make_request_sync("/roadster")
        return json.dumps({"success": True, "data": data}, default=str)
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def count_items(
    endpoint: str,
    query: Optional[dict] = None
) -> str:
    """
    Count items matching a query.
    
    Args:
        endpoint: The API endpoint to count from
        query: Optional MongoDB query to filter, e.g., {"success": true}
    
    Examples:
        - Total launches: endpoint="launches"
        - Successful launches: endpoint="launches", query={"success": true}
        - Launches in 2022: endpoint="launches", query={"date_utc": {"$gte": "2022-01-01", "$lt": "2023-01-01"}}
    """
    try:
        if endpoint not in ENDPOINTS:
            return json.dumps({"success": False, "error": f"Invalid endpoint: {endpoint}"})
        
        body = {
            "query": query or {},
            "options": {"pagination": False}  # Get all to count
        }
        
        result = _make_request_sync(f"{ENDPOINTS[endpoint]}/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "endpoint": endpoint,
            "query": query,
            "count": result.get("totalDocs", len(result.get("docs", [])))
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def compare_items(
    endpoint: str,
    names: list[str]
) -> str:
    """
    Compare multiple items by name from an endpoint.
    
    Args:
        endpoint: The API endpoint (rockets, dragons, etc.)
        names: List of names to compare
    
    Examples:
        - Compare rockets: endpoint="rockets", names=["Falcon 9", "Falcon Heavy"]
        - Compare dragons: endpoint="dragons", names=["Dragon 1", "Dragon 2"]
    """
    try:
        if endpoint not in ENDPOINTS:
            return json.dumps({"success": False, "error": f"Invalid endpoint: {endpoint}"})
        
        results = []
        not_found = []
        
        for name in names:
            body = {
                "query": {"name": {"$regex": name, "$options": "i"}},
                "options": {"limit": 1}
            }
            
            result = _make_request_sync(f"{ENDPOINTS[endpoint]}/query", method="POST", json_data=body)
            
            if result.get("docs"):
                results.append(result["docs"][0])
            else:
                not_found.append(name)
        
        return json.dumps({
            "success": True,
            "endpoint": endpoint,
            "comparison_data": results,
            "not_found": not_found if not_found else None
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_launches_by_date_range(
    start_date: str,
    end_date: Optional[str] = None,
    limit: int = 50
) -> str:
    """
    Get launches within a date range.
    
    Args:
        start_date: Start date in ISO format (YYYY-MM-DD or full ISO)
        end_date: End date (optional, defaults to now)
        limit: Max results (default 50)
    
    Examples:
        - Launches in 2022: start_date="2022-01-01", end_date="2023-01-01"
        - Launches since Jan 2023: start_date="2023-01-01"
    """
    try:
        # Build date query
        date_query = {"$gte": f"{start_date}T00:00:00.000Z" if "T" not in start_date else start_date}
        if end_date:
            date_query["$lt"] = f"{end_date}T00:00:00.000Z" if "T" not in end_date else end_date
        
        body = {
            "query": {"date_utc": date_query},
            "options": {
                "sort": {"date_utc": "desc"},
                "limit": limit,
                "populate": ["rocket", "launchpad"]
            }
        }
        
        result = _make_request_sync("/launches/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "date_range": {"start": start_date, "end": end_date},
            "total_count": result.get("totalDocs", 0),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_launches_by_rocket(
    rocket_name: str,
    success_only: Optional[bool] = None,
    limit: int = 20
) -> str:
    """
    Get launches for a specific rocket type.
    
    Args:
        rocket_name: Rocket name (Falcon 9, Falcon Heavy, Falcon 1, Starship)
        success_only: If True, only successful launches; if False, only failures; if None, all
        limit: Max results (default 20)
    """
    try:
        # First get the rocket ID
        rockets = _make_request_sync("/rockets")
        rocket_id = None
        for r in rockets:
            if rocket_name.lower() in r.get("name", "").lower():
                rocket_id = r["id"]
                break
        
        if not rocket_id:
            return json.dumps({
                "success": False, 
                "error": f"Rocket '{rocket_name}' not found",
                "available_rockets": [r["name"] for r in rockets]
            })
        
        # Build launch query
        query = {"rocket": rocket_id}
        if success_only is True:
            query["success"] = True
        elif success_only is False:
            query["success"] = False
        
        body = {
            "query": query,
            "options": {
                "sort": {"date_utc": "desc"},
                "limit": limit,
                "populate": ["rocket", "launchpad"]
            }
        }
        
        result = _make_request_sync("/launches/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "rocket": rocket_name,
            "rocket_id": rocket_id,
            "filter": "successful only" if success_only is True else "failures only" if success_only is False else "all",
            "total_count": result.get("totalDocs", 0),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def get_launches_by_launchpad(
    launchpad_name: str,
    limit: int = 20
) -> str:
    """
    Get launches from a specific launchpad.
    
    Args:
        launchpad_name: Launchpad name or location (Kennedy, Vandenberg, Cape Canaveral, etc.)
        limit: Max results (default 20)
    """
    try:
        # First find the launchpad
        launchpads = _make_request_sync("/launchpads")
        launchpad_id = None
        launchpad_full_name = None
        
        for lp in launchpads:
            search_text = f"{lp.get('name', '')} {lp.get('full_name', '')} {lp.get('locality', '')}".lower()
            if launchpad_name.lower() in search_text:
                launchpad_id = lp["id"]
                launchpad_full_name = lp.get("full_name", lp.get("name"))
                break
        
        if not launchpad_id:
            return json.dumps({
                "success": False,
                "error": f"Launchpad '{launchpad_name}' not found",
                "available_launchpads": [f"{lp['name']} ({lp.get('locality', '')})" for lp in launchpads]
            })
        
        body = {
            "query": {"launchpad": launchpad_id},
            "options": {
                "sort": {"date_utc": "desc"},
                "limit": limit,
                "populate": ["rocket", "launchpad"]
            }
        }
        
        result = _make_request_sync("/launches/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "launchpad": launchpad_full_name,
            "launchpad_id": launchpad_id,
            "total_count": result.get("totalDocs", 0),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


@tool
def full_text_search(
    endpoint: str,
    search_text: str,
    limit: int = 10
) -> str:
    """
    Perform full-text search across all text fields in an endpoint.
    
    Args:
        endpoint: The API endpoint to search
        search_text: Text to search for
        limit: Max results (default 10)
    """
    try:
        if endpoint not in ENDPOINTS:
            return json.dumps({"success": False, "error": f"Invalid endpoint: {endpoint}"})
        
        body = {
            "query": {"$text": {"$search": search_text}},
            "options": {"limit": limit}
        }
        
        if endpoint == "launches":
            body["options"]["populate"] = ["rocket", "launchpad"]
        
        result = _make_request_sync(f"{ENDPOINTS[endpoint]}/query", method="POST", json_data=body)
        
        return json.dumps({
            "success": True,
            "endpoint": endpoint,
            "search_text": search_text,
            "total_matches": result.get("totalDocs", 0),
            "data": result.get("docs", [])
        }, default=str)
        
    except SpaceXAPIError as e:
        return json.dumps({"success": False, "error": str(e)})


# =============================================================================
# ALL TOOLS LIST
# =============================================================================

ALL_TOOLS = [
    # Core flexible query tool
    query_spacex_api,
    
    # Launch tools
    get_launches,
    get_launches_by_date_range,
    get_launches_by_rocket,
    get_launches_by_launchpad,
    
    # Search tools
    search_by_name,
    full_text_search,
    
    # General tools
    get_all_items,
    get_by_id,
    count_items,
    compare_items,
    
    # Specific endpoints
    get_company_info,
    get_roadster_info,
]
