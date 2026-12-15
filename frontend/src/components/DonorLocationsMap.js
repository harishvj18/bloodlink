"use client";

import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import { formatSecondsAgo } from "@/utils/constants";

function makePinIcon(colorHex) {
  const svg = encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="28" height="36" viewBox="0 0 28 36">` +
      `<path d="M14 0C6.3 0 0 6.3 0 14c0 10.5 14 22 14 22s14-11.5 14-22C28 6.3 21.7 0 14 0z" fill="${colorHex}"/>` +
      `<circle cx="14" cy="14" r="6" fill="#FFFFFF"/></svg>`
  );
  return L.icon({
    iconUrl: `data:image/svg+xml,${svg}`,
    iconSize: [28, 36],
    iconAnchor: [14, 36],
    popupAnchor: [0, -32],
  });
}

const hospitalIcon = makePinIcon("#DC2626");
const donorIcon = makePinIcon("#16A34A");

function FitBounds({ points }) {
  const map = useMap();
  useEffect(() => {
    if (!points.length) return;
    if (points.length === 1) {
      map.setView(points[0], 13);
      return;
    }
    map.fitBounds(points, { padding: [40, 40], maxZoom: 15 });
  }, [map, points]);
  return null;
}

export default function DonorLocationsMap({ hospital, donors }) {
  const points = [];
  if (hospital?.latitude != null && hospital?.longitude != null) {
    points.push([hospital.latitude, hospital.longitude]);
  }
  donors.forEach((d) => {
    points.push([d.latitude, d.longitude]);
  });

  const center = points[0] || [19.076, 72.877];

  return (
    <div className="h-80 w-full overflow-hidden rounded-2xl border border-slate-200">
      <MapContainer center={center} zoom={12} className="h-full w-full" scrollWheelZoom={false}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitBounds points={points} />
        {hospital?.latitude != null && hospital?.longitude != null ? (
          <Marker position={[hospital.latitude, hospital.longitude]} icon={hospitalIcon}>
            <Popup>
              <strong>{hospital.hospital_name}</strong>
              <br />
              Hospital location
            </Popup>
          </Marker>
        ) : null}
        {donors.map((d) => (
          <Marker key={d.donor_id} position={[d.latitude, d.longitude]} icon={donorIcon}>
            <Popup>
              <strong>{d.display_name}</strong> ({d.blood_group})
              {d.arrived_nearby ? (
                <>
                  <br />
                  <span style={{ color: "#16A34A", fontWeight: 600 }}>Arrived nearby</span>
                </>
              ) : d.distance_km != null ? (
                <>
                  <br />
                  {d.distance_km} km · ~{d.eta_minutes} min ETA
                </>
              ) : null}
              <br />
              {formatSecondsAgo(d.updated_at)}
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
