"use client";

import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from "react-leaflet";

function FitPoints({ points }) {
  const map = useMap();
  useEffect(() => {
    if (!points.length) return;
    const coords = points.map((p) => [p.latitude, p.longitude]);
    if (coords.length === 1) {
      map.setView(coords[0], 11);
      return;
    }
    map.fitBounds(coords, { padding: [40, 40], maxZoom: 12 });
  }, [map, points]);
  return null;
}

export default function AnalyticsHeatmap({ points = [] }) {
  const maxCount = Math.max(1, ...points.map((p) => p.count));
  const center = points[0] ? [points[0].latitude, points[0].longitude] : [19.076, 72.877];

  return (
    <div className="h-80 w-full overflow-hidden rounded-2xl border border-slate-200">
      <MapContainer center={center} zoom={5} className="h-full w-full" scrollWheelZoom={false}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitPoints points={points} />
        {points.map((p, idx) => {
          const radius = 12 + Math.round((p.count / maxCount) * 20);
          return (
            <CircleMarker
              key={`${p.city}-${idx}`}
              center={[p.latitude, p.longitude]}
              radius={radius}
              pathOptions={{
                color: "#DC2626",
                fillColor: "#DC2626",
                fillOpacity: 0.35,
                weight: 2,
              }}
            >
              <Popup>
                <strong>{p.city}</strong>
                <br />
                {p.count} request(s)
                <br />
                Groups: {p.blood_groups.join(", ")}
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>
    </div>
  );
}
