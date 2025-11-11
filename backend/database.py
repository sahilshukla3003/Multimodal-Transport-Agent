from pymongo import MongoClient
from datetime import datetime
import os

class Database:
    def __init__(self):
        # MongoDB connection
        self.client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017/"))
        self.db = self.client['movi_transport']
        
        # Collections
        self.stops = self.db['stops']
        self.paths = self.db['paths']
        self.routes = self.db['routes']
        self.vehicles = self.db['vehicles']
        self.drivers = self.db['drivers']
        self.daily_trips = self.db['daily_trips']
        self.deployments = self.db['deployments']
    
    def get_all_stops(self):
        return list(self.stops.find({}, {'_id': 0}))
    
    def get_stop_by_id(self, stop_id):
        return self.stops.find_one({'stop_id': stop_id}, {'_id': 0})
    
    def create_stop(self, stop_data):
        return self.stops.insert_one(stop_data)
    
    def get_all_paths(self):
        return list(self.paths.find({}, {'_id': 0}))
    
    def get_path_by_id(self, path_id):
        return self.paths.find_one({'path_id': path_id}, {'_id': 0})
    
    def create_path(self, path_data):
        return self.paths.insert_one(path_data)
    
    def get_all_routes(self):
        return list(self.routes.find({}, {'_id': 0}))
    
    def get_routes_by_path(self, path_id):
        return list(self.routes.find({'path_id': path_id}, {'_id': 0}))
    
    def create_route(self, route_data):
        return self.routes.insert_one(route_data)
    
    def update_route_status(self, route_id, status):
        return self.routes.update_one(
            {'route_id': route_id},
            {'$set': {'status': status}}
        )
    
    def get_all_vehicles(self):
        return list(self.vehicles.find({}, {'_id': 0}))
    
    def get_unassigned_vehicles(self):
        assigned_vehicle_ids = [d['vehicle_id'] for d in self.deployments.find({}, {'vehicle_id': 1})]
        return list(self.vehicles.find({'vehicle_id': {'$nin': assigned_vehicle_ids}}, {'_id': 0}))
    
    def create_vehicle(self, vehicle_data):
        return self.vehicles.insert_one(vehicle_data)
    
    def get_all_drivers(self):
        return list(self.drivers.find({}, {'_id': 0}))
    
    def create_driver(self, driver_data):
        return self.drivers.insert_one(driver_data)
    
    def get_all_trips(self):
        return list(self.daily_trips.find({}, {'_id': 0}))
    
    def get_trip_by_name(self, display_name):
        return self.daily_trips.find_one({'display_name': display_name}, {'_id': 0})
    
    def get_trip_by_id(self, trip_id):
        return self.daily_trips.find_one({'trip_id': trip_id}, {'_id': 0})
    
    def create_trip(self, trip_data):
        return self.daily_trips.insert_one(trip_data)
    
    def update_trip_status(self, trip_id, status):
        return self.daily_trips.update_one(
            {'trip_id': trip_id},
            {'$set': {'live_status': status}}
        )
    
    def get_deployment_by_trip(self, trip_id):
        return self.deployments.find_one({'trip_id': trip_id}, {'_id': 0})
    
    def create_deployment(self, deployment_data):
        return self.deployments.insert_one(deployment_data)
    
    def remove_deployment(self, trip_id):
        return self.deployments.delete_one({'trip_id': trip_id})
    
    def get_all_deployments(self):
        return list(self.deployments.find({}, {'_id': 0}))
