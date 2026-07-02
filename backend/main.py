from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import requests
import json

from database import (
    test_connection,
    stops_collection,
    routes_collection,
    optimization_collection,
)

app = FastAPI(title="Smart Bus Route Optimization API")

LOCAL_HISTORY_FILE = Path(__file__).with_name("local_history.json")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RouteRequest(BaseModel):
    source: str
    destination: str


def clean_place_name(place_name: str):
    return place_name.split(",")[0].strip().lower()


def geocode_score(item, place_name: str):
    target = clean_place_name(place_name)
    address = item.get("address", {})
    item_class = item.get("class", "")
    item_type = item.get("type", "")
    display_name = item.get("display_name", "").lower()

    score = 0

    if address.get("country_code") == "in":
        score += 50

    if item_class == "place":
        score += 60

    if item_type in {"city", "town", "village", "municipality", "suburb", "locality", "hamlet"}:
        score += 80

    if item_class == "boundary" or item_type == "administrative":
        score -= 80

    for key in ("city", "town", "village", "municipality", "suburb", "hamlet", "locality"):
        if address.get(key, "").lower() == target:
            score += 100

    if address.get("county", "").lower() == target or address.get("state_district", "").lower() == target:
        score += 5

    if display_name.startswith(target + ","):
        score += 20

    try:
        score += float(item.get("importance", 0))
    except (TypeError, ValueError):
        pass

    return score


def geocode_place(place_name: str):
    url = "https://nominatim.openstreetmap.org/search"
    search_text = place_name if "india" in place_name.lower() else f"{place_name}, India"
    params = {
        "q": search_text,
        "format": "json",
        "limit": 10,
        "addressdetails": 1,
        "countrycodes": "in",
    }
    headers = {"User-Agent": "SmartBusRouteOptimizationProject/1.0"}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=25)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        raise HTTPException(status_code=503, detail=f"Location service failed: {error}")

    if not data:
        raise HTTPException(status_code=404, detail=f"Location not found: {place_name}")

    best_match = max(data, key=lambda item: geocode_score(item, place_name))

    return {
        "name": best_match["display_name"],
        "lat": float(best_match["lat"]),
        "lng": float(best_match["lon"]),
    }
def get_osrm_route(source, destination):
    coordinates = f"{source['lng']},{source['lat']};{destination['lng']},{destination['lat']}"
    url = f"https://router.project-osrm.org/route/v1/driving/{coordinates}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "alternatives": "true",
        "steps": "true",
    }

    try:
        response = requests.get(url, params=params, timeout=35)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        raise HTTPException(status_code=503, detail=f"Route service failed: {error}")

    if data.get("code") != "Ok" or not data.get("routes"):
        raise HTTPException(status_code=404, detail="Route not found")

    best_route = data["routes"][0]
    route_points = [[point[1], point[0]] for point in best_route["geometry"]["coordinates"]]
    distance_km = round(best_route["distance"] / 1000, 2)
    time_min = round(best_route["duration"] / 60)

    return distance_km, time_min, route_points


def calculate_frequency(distance_km: float):
    if distance_km <= 100:
        return 30
    if distance_km <= 400:
        return 60
    return 120


@app.get("/")
def home():
    return {
        "message": "Smart Bus Route Optimization API is running",
        "availableEndpoints": [
            "/db-status",
            "/stops",
            "/routes",
            "/optimize-route",
            "/optimization-history",
        ],
    }


@app.get("/db-status")
def db_status():
    return {"database": "MongoDB", "connected": test_connection()}


@app.get("/stops")
def get_stops():
    try:
        return list(stops_collection.find({}, {"_id": 0}))
    except Exception as error:
        print("Stops load failed:", error)
        return []


@app.get("/routes")
def get_routes():
    try:
        return list(routes_collection.find({}, {"_id": 0}))
    except Exception as error:
        print("Routes load failed:", error)
        return []


@app.post("/optimize-route")
def optimize_route(route_request: RouteRequest):
    source = geocode_place(route_request.source)
    destination = geocode_place(route_request.destination)
    distance_km, estimated_time_min, route_points = get_osrm_route(source, destination)
    frequency = calculate_frequency(distance_km)

    result = {
        "source": route_request.source,
        "destination": route_request.destination,
        "sourceResolved": source["name"],
        "destinationResolved": destination["name"],
        "sourceLocation": [source["lat"], source["lng"]],
        "destinationLocation": [destination["lat"], destination["lng"]],
        "routePath": route_points,
        "distanceKm": distance_km,
        "estimatedTimeMin": estimated_time_min,
        "passengerDemand": 180,
        "suggestedFrequencyMin": frequency,
        "distanceSavedKm": 0,
        "timeSavedMin": 0,
        "databaseSaved": False,
    }

    try:
        optimization_collection.insert_one(result.copy())
        result["databaseSaved"] = True
    except Exception as error:
        print("MongoDB save skipped:", error)

    return result


@app.get("/optimization-history")
def optimization_history():
    try:
        return list(optimization_collection.find({}, {"_id": 0}).sort("_id", -1).limit(10))
    except Exception as error:
        print("History load skipped:", error)
        return []



