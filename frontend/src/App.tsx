import { useEffect, useState } from 'react'
import axios from 'axios'
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import L, { type LatLngTuple } from 'leaflet'
import './App.css'

const markerIcon = new L.Icon({
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
})

type RouteResult = {
  source: string
  destination: string
  sourceResolved: string
  destinationResolved: string
  sourceLocation: LatLngTuple
  destinationLocation: LatLngTuple
  routePath: LatLngTuple[]
  distanceKm: number
  estimatedTimeMin: number
  passengerDemand: number
  suggestedFrequencyMin: number
  distanceSavedKm: number
  timeSavedMin: number
}

function FitRoute({ points }: { points: LatLngTuple[] }) {
  const map = useMap()

  useEffect(() => {
    if (points.length > 1) {
      map.fitBounds(points, { padding: [35, 35] })
    }
  }, [points, map])

  return null
}

function App() {
  const [source, setSource] = useState('Dehradun')
  const [destination, setDestination] = useState('New Delhi')
  const [result, setResult] = useState<RouteResult | null>(null)
  const [history, setHistory] = useState<RouteResult[]>([])
  const [loading, setLoading] = useState(false)

  const loadHistory = async () => {
    try {
      const response = await axios.get('http://127.0.0.1:8000/optimization-history')
      setHistory(response.data)
    } catch (error) {
      console.error('Failed to load history:', error)
    }
  }

  useEffect(() => {
    loadHistory()
  }, [])

  const handleOptimize = async () => {
    setLoading(true)

    try {
      const response = await axios.post('http://127.0.0.1:8000/optimize-route', {
        source: source.trim(),
        destination: destination.trim(),
      })

      console.log('Route response:', response.data)
      setResult(response.data)

      try {
        await loadHistory()
      } catch (historyError) {
        console.error('History loading failed:', historyError)
      }
    } catch (error: any) {
      console.error('Route search failed:', error)

      const message =
        error.response?.data?.detail ||
        error.message ||
        'Route search failed. Check backend terminal.'

      alert(message)
    } finally {
      setLoading(false)
    }
  }

  const routePoints = result?.routePath || []
  const mapCenter: LatLngTuple = result?.sourceLocation || [22.9734, 78.6569]

  return (
    <main className="app">
      <header className="topbar">
        <div>
          <h1>Smart Bus Route Optimization</h1>
          <p>Find optimized bus routes across India using real map data</p>
        </div>
        <button>India Route Planner</button>
      </header>

      <section className="metrics">
        <div className="card">
          <span>Route Mode</span>
          <strong>India</strong>
          <p>City to city routing</p>
        </div>
        <div className="card">
          <span>Distance</span>
          <strong>{result ? `${result.distanceKm} km` : '--'}</strong>
          <p>Real road distance</p>
        </div>
        <div className="card">
          <span>Travel Time</span>
          <strong>{result ? `${result.estimatedTimeMin} min` : '--'}</strong>
          <p>Estimated by route API</p>
        </div>
        <div className="card">
          <span>Frequency</span>
          <strong>{result ? `${result.suggestedFrequencyMin} min` : '--'}</strong>
          <p>Suggested bus interval</p>
        </div>
      </section>

      <section className="workspace">
        <div className="map-card">
          <div className="section-title">
            <div>
              <h2>India Route Map</h2>
              <p>Enter any Indian source and destination to find the best road route</p>
            </div>
            <div className="legend">
              <span><i className="dot green"></i> Best Route</span>
              <span><i className="dot blue"></i> Source / Destination</span>
            </div>
          </div>

          <div className="map real-map">
            <MapContainer center={mapCenter} zoom={5} scrollWheelZoom className="leaflet-map">
              <TileLayer
                attribution="&copy; OpenStreetMap contributors"
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              {routePoints.length > 0 && (
                <>
                  <FitRoute points={routePoints} />
                  <Polyline positions={routePoints} color="#16a34a" weight={6} />
                </>
              )}

              {result && (
                <>
                  <Marker position={result.sourceLocation} icon={markerIcon}>
                    <Popup>{result.sourceResolved}</Popup>
                  </Marker>
                  <Marker position={result.destinationLocation} icon={markerIcon}>
                    <Popup>{result.destinationResolved}</Popup>
                  </Marker>
                </>
              )}
            </MapContainer>
          </div>
        </div>

        <aside className="panel">
          <h2>Route Optimization</h2>

          <label>
            Source
            <input value={source} onChange={(event) => setSource(event.target.value)} />
          </label>

          <label>
            Destination
            <input value={destination} onChange={(event) => setDestination(event.target.value)} />
          </label>

          <label>
            Bus Capacity
            <input value="50 passengers" readOnly />
          </label>

          <button className="optimize" onClick={handleOptimize}>
            {loading ? 'Finding Route...' : 'Find Best Route'}
          </button>
        </aside>
      </section>

      <section className="bottom-grid">
        <div className="result-card">
          <h2>Optimization Result</h2>
          <div className="result-list">
            <p><span>Source</span><strong>{result?.source || source}</strong></p>
            <p><span>Destination</span><strong>{result?.destination || destination}</strong></p>
            <p><span>Distance</span><strong>{result ? `${result.distanceKm} km` : '--'}</strong></p>
            <p><span>Travel Time</span><strong>{result ? `${result.estimatedTimeMin} min` : '--'}</strong></p>
            <p><span>Frequency</span><strong>{result ? `Every ${result.suggestedFrequencyMin} min` : '--'}</strong></p>
          </div>
        </div>

        <div className="history-card">
          <h2>Recent Searches</h2>
          <div className="history-list">
            {history.slice(-5).reverse().map((item, index) => (
              <div className="history-item" key={index}>
                <strong>{item.source} to {item.destination}</strong>
                <span>{item.distanceKm} km</span>
                <span>{item.estimatedTimeMin} min</span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  )
}

export default App