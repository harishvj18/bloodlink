"use client";

import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import L from "leaflet";
import { MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from "react-leaflet";

if (typeof window !== "undefined") {
  delete L.Icon.Default.prototype._getIconUrl;
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
    iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
    shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  });
}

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

function FitBothMarkers({ hospitalLat, hospitalLng, donorLat, donorLng }) {
  const map = useMap();
  useEffect(() => {
    const pts = [];
    if (hospitalLat != null && hospitalLng != null) pts.push([hospitalLat, hospitalLng]);
    if (donorLat != null && donorLng != null) pts.push([donorLat, donorLng]);
    if (!pts.length) return;
    if (pts.length === 1) {
      map.setView(pts[0], 13, { animate: true });
      return;
    }
    map.fitBounds(pts, { padding: [45, 45], maxZoom: 15, animate: true });
  }, [map, hospitalLat, hospitalLng, donorLat, donorLng]);
  return null;
}

export default function DonorRouteMap({ hospital, donor }) {
  const hasHosp = hospital?.lat != null && hospital?.lng != null;
  const hasDonor = donor?.lat != null && donor?.lng != null;

  if (!hasHosp && !hasDonor) return null;

  const center = hasHosp ? [hospital.lat, hospital.lng] : [donor.lat, donor.lng];

  return (
    <div className="h-72 w-full overflow-hidden rounded-2xl border border-slate-200">
      <MapContainer center={center} zoom={13} className="h-full w-full" scrollWheelZoom={false}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitBothMarkers
          hospitalLat={hospital?.lat}
          hospitalLng={hospital?.lng}
          donorLat={donor?.lat}
          donorLng={donor?.lng}
        />
        {hasHosp ? (
          <Marker position={[hospital.lat, hospital.lng]} icon={hospitalIcon}>
            <Popup>
              <strong>{hospital.name}</strong>
              {hospital.address ? (
                <>
                  <br />
                  {hospital.address}
                </>
              ) : null}
            </Popup>
          </Marker>
        ) : null}
        {hasDonor ? (
          <Marker position={[donor.lat, donor.lng]} icon={donorIcon}>
            <Popup>
              <strong>Your live location</strong>
            </Popup>
          </Marker>
        ) : null}
        {hasHosp && hasDonor ? (
          <Polyline
            positions={[
              [donor.lat, donor.lng],
              [hospital.lat, hospital.lng],
            ]}
            pathOptions={{ color: "#16A34A", weight: 3, dashArray: "6 6" }}
          />
        ) : null}
      </MapContainer>
    </div>
  );
}
