from database import Database

def seed_database():
    db = Database()
    
    # Clear existing data
    db.stops.delete_many({})
    db.paths.delete_many({})
    db.routes.delete_many({})
    db.vehicles.delete_many({})
    db.drivers.delete_many({})
    db.daily_trips.delete_many({})
    db.deployments.delete_many({})
    
    # Seed Stops
    stops = [
        {'stop_id': 'S001', 'name': 'Gavipuram', 'latitude': 12.9352, 'longitude': 77.5869},
        {'stop_id': 'S002', 'name': 'Temple', 'latitude': 12.9416, 'longitude': 77.5952},
        {'stop_id': 'S003', 'name': 'Peenya', 'latitude': 13.0358, 'longitude': 77.5205},
        {'stop_id': 'S004', 'name': 'Whitefield', 'latitude': 12.9698, 'longitude': 77.7500},
        {'stop_id': 'S005', 'name': 'Electronic City', 'latitude': 12.8456, 'longitude': 77.6603},
        {'stop_id': 'S006', 'name': 'Koramangala', 'latitude': 12.9279, 'longitude': 77.6271},
    ]
    db.stops.insert_many(stops)
    
    # Seed Paths
    paths = [
        {'path_id': 'P001', 'path_name': 'Path-1', 'ordered_list_of_stop_ids': ['S001', 'S002', 'S003']},
        {'path_id': 'P002', 'path_name': 'Path-2', 'ordered_list_of_stop_ids': ['S004', 'S005', 'S006']},
        {'path_id': 'P003', 'path_name': 'Path-3', 'ordered_list_of_stop_ids': ['S001', 'S004', 'S003']},
    ]
    db.paths.insert_many(paths)
    
    # Seed Routes
    routes = [
        {
            'route_id': 'R001',
            'path_id': 'P001',
            'route_display_name': 'Path-1 - 07:00',
            'shift_time': '07:00',
            'direction': 'Pickup',
            'start_point': 'Gavipuram',
            'end_point': 'Peenya',
            'status': 'active'
        },
        {
            'route_id': 'R002',
            'path_id': 'P002',
            'route_display_name': 'Path-2 - 19:45',
            'shift_time': '19:45',
            'direction': 'Drop',
            'start_point': 'Whitefield',
            'end_point': 'Koramangala',
            'status': 'active'
        },
        {
            'route_id': 'R003',
            'path_id': 'P001',
            'route_display_name': 'Path-1 - 08:30',
            'shift_time': '08:30',
            'direction': 'Pickup',
            'start_point': 'Gavipuram',
            'end_point': 'Peenya',
            'status': 'deactivated'
        },
    ]
    db.routes.insert_many(routes)
    
    # Seed Vehicles
    vehicles = [
        {'vehicle_id': 'V001', 'license_plate': 'KA-01-1234', 'type': 'Bus', 'capacity': 40},
        {'vehicle_id': 'V002', 'license_plate': 'KA-02-5678', 'type': 'Bus', 'capacity': 40},
        {'vehicle_id': 'V003', 'license_plate': 'MH-12-3456', 'type': 'Cab', 'capacity': 7},
        {'vehicle_id': 'V004', 'license_plate': 'KA-05-9876', 'type': 'Bus', 'capacity': 45},
        {'vehicle_id': 'V005', 'license_plate': 'KA-03-1111', 'type': 'Cab', 'capacity': 4},
    ]
    db.vehicles.insert_many(vehicles)
    
    # Seed Drivers
    drivers = [
        {'driver_id': 'D001', 'name': 'Amit Kumar', 'phone_number': '+91-9876543210'},
        {'driver_id': 'D002', 'name': 'Rajesh Singh', 'phone_number': '+91-9876543211'},
        {'driver_id': 'D003', 'name': 'Suresh Patel', 'phone_number': '+91-9876543212'},
        {'driver_id': 'D004', 'name': 'Vijay Sharma', 'phone_number': '+91-9876543213'},
    ]
    db.drivers.insert_many(drivers)
    
    # Seed Daily Trips
    trips = [
        {
            'trip_id': 'T001',
            'route_id': 'R001',
            'display_name': 'Bulk - 00:01',
            'booking_status_percentage': 25,
            'live_status': '00:01 IN'
        },
        {
            'trip_id': 'T002',
            'route_id': 'R002',
            'display_name': 'Path Path - 00:02',
            'booking_status_percentage': 60,
            'live_status': 'Scheduled'
        },
        {
            'trip_id': 'T003',
            'route_id': 'R001',
            'display_name': 'Morning Shift - 07:00',
            'booking_status_percentage': 80,
            'live_status': 'Completed'
        },
    ]
    db.daily_trips.insert_many(trips)
    
    # Seed Deployments
    deployments = [
        {'deployment_id': 'DEP001', 'trip_id': 'T001', 'vehicle_id': 'V001', 'driver_id': 'D001'},
        {'deployment_id': 'DEP002', 'trip_id': 'T003', 'vehicle_id': 'V002', 'driver_id': 'D002'},
    ]
    db.deployments.insert_many(deployments)
    
    print("Database seeded successfully!")

if __name__ == "__main__":
    seed_database()