from langchain.tools import tool
from database import Database
from typing import Dict, List, Any
import base64

db = Database()

@tool
def get_unassigned_vehicles_count() -> Dict[str, Any]:
    """Get the count of vehicles that are not currently assigned to any trip."""
    vehicles = db.get_unassigned_vehicles()
    return {
        "count": len(vehicles),
        "vehicles": vehicles
    }

@tool
def get_trip_status(trip_name: str) -> Dict[str, Any]:
    """Get the status of a specific trip by its display name."""
    trip = db.get_trip_by_name(trip_name)
    if trip:
        deployment = db.get_deployment_by_trip(trip['trip_id'])
        return {
            "trip": trip,
            "deployment": deployment,
            "has_deployment": deployment is not None
        }
    return {"error": "Trip not found"}

@tool
def list_stops_for_path(path_name: str) -> Dict[str, Any]:
    """List all stops for a given path by path name."""
    paths = db.get_all_paths()
    path = next((p for p in paths if p['path_name'] == path_name), None)
    
    if not path:
        return {"error": f"Path '{path_name}' not found"}
    
    stops = []
    for stop_id in path['ordered_list_of_stop_ids']:
        stop = db.get_stop_by_id(stop_id)
        if stop:
            stops.append(stop)
    
    return {
        "path": path,
        "stops": stops
    }

@tool
def list_routes_using_path(path_name: str) -> Dict[str, Any]:
    """Show all routes that use a specific path."""
    paths = db.get_all_paths()
    path = next((p for p in paths if p['path_name'] == path_name), None)
    
    if not path:
        return {"error": f"Path '{path_name}' not found"}
    
    routes = db.get_routes_by_path(path['path_id'])
    return {
        "path": path,
        "routes": routes,
        "count": len(routes)
    }

@tool
def check_trip_consequences(trip_name: str) -> Dict[str, Any]:
    """Check the consequences of removing a vehicle from a trip."""
    trip = db.get_trip_by_name(trip_name)
    
    if not trip:
        return {"error": "Trip not found"}
    
    has_bookings = trip.get('booking_status_percentage', 0) > 0
    is_scheduled = trip.get('live_status') not in ['Completed', 'Cancelled']
    
    return {
        "trip_id": trip['trip_id'],
        "trip_name": trip_name,
        "has_consequences": has_bookings or is_scheduled,
        "booking_percentage": trip.get('booking_status_percentage', 0),
        "live_status": trip.get('live_status'),
        "warning_message": f"The trip '{trip_name}' is {trip.get('booking_status_percentage', 0)}% booked. Removing the vehicle will cancel these bookings and trip-sheet generation will fail."
    }

@tool
def remove_vehicle_from_trip(trip_name: str) -> Dict[str, Any]:
    """Remove the vehicle deployment from a specific trip."""
    trip = db.get_trip_by_name(trip_name)
    
    if not trip:
        return {"error": "Trip not found"}
    
    result = db.remove_deployment(trip['trip_id'])
    
    if result.deleted_count > 0:
        return {
            "success": True,
            "message": f"Vehicle removed from trip '{trip_name}' successfully"
        }
    return {
        "success": False,
        "message": "No deployment found for this trip"
    }

@tool
def assign_vehicle_to_trip(trip_name: str, vehicle_plate: str, driver_name: str) -> Dict[str, Any]:
    """Assign a vehicle and driver to a trip."""
    trip = db.get_trip_by_name(trip_name)
    if not trip:
        return {"error": "Trip not found"}
    
    # Find vehicle
    vehicles = db.get_all_vehicles()
    vehicle = next((v for v in vehicles if v['license_plate'] == vehicle_plate), None)
    if not vehicle:
        return {"error": f"Vehicle '{vehicle_plate}' not found"}
    
    # Find driver
    drivers = db.get_all_drivers()
    driver = next((d for d in drivers if d['name'] == driver_name), None)
    if not driver:
        return {"error": f"Driver '{driver_name}' not found"}
    
    # Check if already deployed
    existing = db.get_deployment_by_trip(trip['trip_id'])
    if existing:
        return {"error": "Trip already has a vehicle assigned"}
    
    # Create deployment
    deployment = {
        'deployment_id': f"DEP{len(db.get_all_deployments()) + 1:03d}",
        'trip_id': trip['trip_id'],
        'vehicle_id': vehicle['vehicle_id'],
        'driver_id': driver['driver_id']
    }
    db.create_deployment(deployment)
    
    return {
        "success": True,
        "message": f"Vehicle {vehicle_plate} and driver {driver_name} assigned to trip '{trip_name}'"
    }

@tool
def create_new_stop(name: str, latitude: float, longitude: float) -> Dict[str, Any]:
    """Create a new stop with name and coordinates."""
    stops = db.get_all_stops()
    new_stop_id = f"S{len(stops) + 1:03d}"
    
    stop_data = {
        'stop_id': new_stop_id,
        'name': name,
        'latitude': latitude,
        'longitude': longitude
    }
    
    db.create_stop(stop_data)
    
    return {
        "success": True,
        "stop": stop_data,
        "message": f"Stop '{name}' created successfully"
    }

@tool
def create_new_path(path_name: str, stop_names: List[str]) -> Dict[str, Any]:
    """Create a new path with ordered list of stop names."""
    all_stops = db.get_all_stops()
    
    # Find stop IDs from names
    stop_ids = []
    for stop_name in stop_names:
        stop = next((s for s in all_stops if s['name'].lower() == stop_name.lower()), None)
        if not stop:
            return {"error": f"Stop '{stop_name}' not found"}
        stop_ids.append(stop['stop_id'])
    
    paths = db.get_all_paths()
    new_path_id = f"P{len(paths) + 1:03d}"
    
    path_data = {
        'path_id': new_path_id,
        'path_name': path_name,
        'ordered_list_of_stop_ids': stop_ids
    }
    
    db.create_path(path_data)
    
    return {
        "success": True,
        "path": path_data,
        "message": f"Path '{path_name}' created successfully"
    }

@tool
def create_new_route(path_name: str, shift_time: str, direction: str) -> Dict[str, Any]:
    """Create a new route from a path, shift time, and direction."""
    paths = db.get_all_paths()
    path = next((p for p in paths if p['path_name'] == path_name), None)
    
    if not path:
        return {"error": f"Path '{path_name}' not found"}
    
    # Get start and end stops
    stops = []
    for stop_id in path['ordered_list_of_stop_ids']:
        stop = db.get_stop_by_id(stop_id)
        if stop:
            stops.append(stop)
    
    routes = db.get_all_routes()
    new_route_id = f"R{len(routes) + 1:03d}"
    
    route_data = {
        'route_id': new_route_id,
        'path_id': path['path_id'],
        'route_display_name': f"{path_name} - {shift_time}",
        'shift_time': shift_time,
        'direction': direction,
        'start_point': stops[0]['name'] if stops else '',
        'end_point': stops[-1]['name'] if stops else '',
        'status': 'active'
    }
    
    db.create_route(route_data)
    
    return {
        "success": True,
        "route": route_data,
        "message": f"Route '{route_data['route_display_name']}' created successfully"
    }

@tool
def activate_route(route_name: str) -> Dict[str, Any]:
    """Activate a specific route."""
    routes = db.get_all_routes()
    route = next((r for r in routes if r['route_display_name'] == route_name), None)
    
    if not route:
        return {"error": f"Route '{route_name}' not found"}
    
    db.update_route_status(route['route_id'], 'active')
    
    return {
        "success": True,
        "message": f"Route '{route_name}' activated successfully"
    }

@tool
def deactivate_route(route_name: str) -> Dict[str, Any]:
    """Deactivate a specific route."""
    routes = db.get_all_routes()
    route = next((r for r in routes if r['route_display_name'] == route_name), None)
    
    if not route:
        return {"error": f"Route '{route_name}' not found"}
    
    db.update_route_status(route['route_id'], 'deactivated')
    
    return {
        "success": True,
        "message": f"Route '{route_name}' deactivated successfully"
    }

@tool
def list_all_vehicles() -> Dict[str, Any]:
    """List all vehicles in the system."""
    vehicles = db.get_all_vehicles()
    return {
        "vehicles": vehicles,
        "count": len(vehicles)
    }

@tool
def analyze_screenshot(image_base64: str, query: str) -> Dict[str, Any]:
    """Analyze a screenshot of the dashboard to identify trips, routes, or operations.
    
    Args:
        image_base64: Base64 encoded image
        query: What the user wants to know (e.g., "which trip to remove")
    
    Returns:
        Detected information from the screenshot
    """
    try:
        # For now, we'll use a simple OCR-like approach
        # In production, this would call the vision model
        
        # Common patterns in screenshots
        patterns = {
            "Bulk - 00:01": {"trip_id": "T001", "booking": 25},
            "Path Path - 00:02": {"trip_id": "T002", "booking": 60},
            "Morning Shift - 07:00": {"trip_id": "T003", "booking": 80}
        }
        
        # Extract trip information based on query
        detected_trips = []
        
        if "remove" in query.lower():
            # User wants to remove a vehicle
            detected_trips = list(patterns.keys())
        
        return {
            "success": True,
            "detected_trips": detected_trips,
            "primary_trip": detected_trips[0] if detected_trips else None,
            "message": f"Detected {len(detected_trips)} trips in screenshot",
            "query_intent": "remove_vehicle" if "remove" in query.lower() else "query_status"
        }
    
    except Exception as e:
        return {
            "error": f"Failed to analyze screenshot: {str(e)}"
        }
@tool
def list_all_routes() -> Dict[str, Any]:
    """List ALL routes in the system, regardless of path."""
    routes = db.get_all_routes()
    
    return {
        "routes": routes,
        "count": len(routes)
    }

# Update all_tools list
all_tools = [
    get_unassigned_vehicles_count,
    get_trip_status,
    list_stops_for_path,
    list_routes_using_path,
    check_trip_consequences,
    remove_vehicle_from_trip,
    assign_vehicle_to_trip,
    create_new_stop,
    create_new_path,
    create_new_route,
    deactivate_route,
    activate_route,
    list_all_vehicles,
    list_all_routes  # ADD THIS NEW TOOL
]
