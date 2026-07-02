from database import stops_collection, routes_collection

stops = [
    {"stopId": "S001", "name": "Central Bus Stand", "lat": 12.9716, "lng": 77.5946, "demand": 1200},
    {"stopId": "S002", "name": "City Market", "lat": 12.9750, "lng": 77.6000, "demand": 650},
    {"stopId": "S003", "name": "General Hospital", "lat": 12.9820, "lng": 77.6100, "demand": 850},
    {"stopId": "S004", "name": "Engineering College", "lat": 12.9880, "lng": 77.6200, "demand": 500},
    {"stopId": "S005", "name": "Metro Station", "lat": 12.9910, "lng": 77.6250, "demand": 900},
    {"stopId": "S006", "name": "Tech Park", "lat": 12.9950, "lng": 77.6300, "demand": 1100},
]

routes = [
    {
        "routeId": "R001",
        "name": "Central to Tech Park",
        "stops": ["S001", "S002", "S003", "S004", "S005", "S006"],
        "distanceKm": 14.8,
        "estimatedTimeMin": 42,
    }
]

stops_collection.delete_many({})
routes_collection.delete_many({})

stops_collection.insert_many(stops)
routes_collection.insert_many(routes)

print("Sample bus route data inserted into MongoDB Atlas")