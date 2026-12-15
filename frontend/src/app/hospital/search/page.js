"use client";

import { useEffect, useState } from "react";
import { api, withQuery } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { BLOOD_GROUPS, blockedMessage, formatDate } from "@/utils/constants";
import { Button, Card, EmptyState, Field, Modal, PageSkeletons, inputClass } from "@/components/ui";

export default function DonorSearchPage() {
  const { push } = useToast();
  const [profile, setProfile] = useState(null);
  const [filters, setFilters] = useState({
    blood_group: "",
    city: "",
    area: "",
    available: "",
    lat: "",
    lng: "",
    max_distance_km: "",
    hide_recent: false,
  });
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [selectedDonor, setSelectedDonor] = useState(null);

  useEffect(() => {
    api("/hospital/profile")
      .then((next) => {
        setProfile(next);
        if (next.lat != null && next.lng != null) {
          setFilters((c) => ({ ...c, lat: String(next.lat), lng: String(next.lng) }));
        }
      })
      .catch((error) => push(error.message, "error"));
  }, [push]);

  function set(key, value) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function useCurrentLocation() {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      push("Browser geolocation is not available", "error");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        set("lat", pos.coords.latitude.toFixed(5));
        set("lng", pos.coords.longitude.toFixed(5));
        push("Search coordinates updated", "success");
      },
      () => push("Unable to read browser location", "error")
    );
  }

  async function onSubmit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const rows = await api(
        withQuery("/hospital/donors/search", {
          blood_group: filters.blood_group,
          city: filters.city.trim(),
          area: filters.area.trim(),
          available: filters.available,
          lat: filters.lat,
          lng: filters.lng,
          max_distance_km: filters.max_distance_km,
          hide_recent: filters.hide_recent ? "true" : "",
        })
      );
      setResults(rows);
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function openDetails(donorId) {
    try {
      const detail = await api(`/hospital/donors/${donorId}`);
      setSelectedDonor(detail);
    } catch (error) {
      push(error.message, "error");
    }
  }

  if (!profile) return <PageSkeletons />;
  const verified = profile.verification_status === "verified";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Donor search</h1>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-600">
          Cards show display name, blood group, area, availability, distance (when coordinates are set) and last donation date. Phone, email and street address stay hidden.
        </p>
      </div>
      {!verified ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-950">
          {blockedMessage(profile.verification_status)}
        </div>
      ) : (
        <>
          <Card className="p-5">
            <form onSubmit={onSubmit} className="grid gap-4 md:grid-cols-4">
              <Field label="Blood group">
                <select className={inputClass} value={filters.blood_group} onChange={(event) => set("blood_group", event.target.value)}>
                  <option value="">Any</option>
                  {BLOOD_GROUPS.map((group) => (
                    <option key={group}>{group}</option>
                  ))}
                </select>
              </Field>
              <Field label="City">
                <input className={inputClass} value={filters.city} onChange={(event) => set("city", event.target.value)} placeholder="Mumbai" />
              </Field>
              <Field label="Area">
                <input className={inputClass} value={filters.area} onChange={(event) => set("area", event.target.value)} placeholder="Andheri" />
              </Field>
              <Field label="Availability">
                <select className={inputClass} value={filters.available} onChange={(event) => set("available", event.target.value)}>
                  <option value="">Any</option>
                  <option value="true">Available</option>
                  <option value="false">Unavailable</option>
                </select>
              </Field>
              <Field label="Latitude (optional)">
                <input className={inputClass} type="number" step="any" value={filters.lat} onChange={(e) => set("lat", e.target.value)} placeholder="19.076" />
              </Field>
              <Field label="Longitude (optional)">
                <input className={inputClass} type="number" step="any" value={filters.lng} onChange={(e) => set("lng", e.target.value)} placeholder="72.877" />
              </Field>
              <Field label="Max distance (km)">
                <input className={inputClass} type="number" min={1} step="any" value={filters.max_distance_km} onChange={(e) => set("max_distance_km", e.target.value)} placeholder="25" />
              </Field>
              <div className="flex items-end gap-2">
                <Button type="button" variant="secondary" onClick={useCurrentLocation}>Use my location</Button>
                <Button type="submit" disabled={busy}>{busy ? "Searching..." : "Search"}</Button>
              </div>
              <label className="md:col-span-4 flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={filters.hide_recent}
                  onChange={(e) => set("hide_recent", e.target.checked)}
                />
                Hide recently donated donors (inside cooldown reminder window)
              </label>
            </form>
          </Card>
          {results === null ? (
            <EmptyState title="Run a search" body="Filter by blood group, city, area, availability or distance. Leave any field blank to skip that filter." />
          ) : results.length === 0 ? (
            <EmptyState title="No donors match" body="Try a broader city, increase max distance or clear the area filter." />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {results.map((donor) => (
                <Card key={donor.donor_id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="font-semibold text-[#0F172A]">{donor.display_name}</h2>
                        {donor.reliability_badge ? (
                          <span className="rounded-full bg-green-50 px-2.5 py-0.5 text-xs font-semibold text-[#16A34A]">
                            {donor.reliability_badge}
                          </span>
                        ) : null}
                      </div>
                      <p className="text-sm text-slate-500">
                        {donor.area}, {donor.city}
                        {donor.distance_km != null ? ` · ${donor.distance_km} km away` : ""}
                      </p>
                    </div>
                    <span className="rounded-full bg-red-50 px-3 py-1 text-sm font-semibold text-[#DC2626]">{donor.blood_group}</span>
                  </div>
                  {donor.recently_donated && donor.eligibility_reminder ? (
                    <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900">
                      {donor.eligibility_reminder} ({donor.days_since_last_verified_donation} day(s) ago)
                    </div>
                  ) : null}
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm">
                    <span className={donor.available ? "font-medium text-[#16A34A]" : "text-slate-500"}>
                      {donor.available ? "Available" : "Unavailable"}
                    </span>
                    <span className="text-slate-500">Last donation {formatDate(donor.last_donation_date)}</span>
                  </div>
                  <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-500">
                    <span>{donor.verified_donations_count} verified donation(s)</span>
                    <button type="button" onClick={() => openDetails(donor.donor_id)} className="font-semibold text-[#DC2626] hover:underline">
                      View summary
                    </button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </>
      )}

      <Modal open={Boolean(selectedDonor)} title={selectedDonor?.display_name || "Donor summary"} onClose={() => setSelectedDonor(null)}>
        {selectedDonor ? (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-4">
              <div>
                <p className="text-slate-500">Blood group</p>
                <p className="mt-1 font-semibold text-[#DC2626]">{selectedDonor.blood_group}</p>
              </div>
              <div>
                <p className="text-slate-500">Availability</p>
                <p className="mt-1 font-semibold text-[#0F172A]">{selectedDonor.available ? "Available" : "Unavailable"}</p>
              </div>
              <div>
                <p className="text-slate-500">Approximate location</p>
                <p className="mt-1 font-semibold text-[#0F172A]">{selectedDonor.area}, {selectedDonor.city}</p>
              </div>
              <div>
                <p className="text-slate-500">Verified donations</p>
                <p className="mt-1 font-semibold text-[#0F172A]">{selectedDonor.verified_donations_count}</p>
              </div>
              <div>
                <p className="text-slate-500">Last donation</p>
                <p className="mt-1 font-semibold text-[#0F172A]">{formatDate(selectedDonor.last_donation_date)}</p>
              </div>
              {selectedDonor.distance_km != null ? (
                <div>
                  <p className="text-slate-500">Distance from hospital</p>
                  <p className="mt-1 font-semibold text-[#0F172A]">{selectedDonor.distance_km} km</p>
                </div>
              ) : null}
              {selectedDonor.reliability_badge ? (
                <div>
                  <p className="text-slate-500">Reliability</p>
                  <p className="mt-1 font-semibold text-[#16A34A]">{selectedDonor.reliability_badge}</p>
                </div>
              ) : null}
            </div>
            {selectedDonor.recently_donated && selectedDonor.eligibility_reminder ? (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900">
                {selectedDonor.eligibility_reminder} ({selectedDonor.days_since_last_verified_donation} day(s) since last verified donation).
              </div>
            ) : null}
            <p className="text-xs leading-5 text-slate-500">
              Personal contact numbers, emails, and residential addresses are protected. Coordinate through emergency requests so donors can opt in.
            </p>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
