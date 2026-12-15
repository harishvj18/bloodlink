"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";

const LocationShareContext = createContext(null);

function consentStorageKey(userId, requestId) {
  return `bloodlink_loc_consent_${userId}_${requestId}`;
}

export function clientDistanceMeters(lat1, lng1, lat2, lng2) {
  if (lat1 == null || lng1 == null || lat2 == null || lng2 == null) return null;
  const r = 6371000;
  const p1 = (lat1 * Math.PI) / 180;
  const p2 = (lat2 * Math.PI) / 180;
  const dp = ((lat2 - lat1) * Math.PI) / 180;
  const dl = ((lng2 - lng1) * Math.PI) / 180;
  const a =
    Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return r * (2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
}

export function LocationShareProvider({ children }) {
  const { user } = useAuth();
  const { push } = useToast();

  const [session, setSession] = useState(null); // { requestId, hospitalName }
  const [liveCoords, setLiveCoords] = useState(null);
  const [lastSentAt, setLastSentAt] = useState(null);
  const [secondsTick, setSecondsTick] = useState(0);
  const [locationError, setLocationError] = useState("");
  const [accuracyWarning, setAccuracyWarning] = useState("");
  const [reconnecting, setReconnecting] = useState(false);
  const [tabHidden, setTabHidden] = useState(false);

  const watchIdRef = useRef(null);
  const intervalRef = useRef(null);
  const activeReqRef = useRef(null);
  const latestCoordsRef = useRef(null);
  const lastSentCoordsRef = useRef(null);
  const lastSentTimeRef = useRef(0);
  const userIdRef = useRef(null);

  useEffect(() => {
    userIdRef.current = user?.id || null;
  }, [user]);

  const setDeviceConsent = useCallback((requestId, enabled) => {
    if (typeof window === "undefined" || !userIdRef.current || !requestId) return;
    const key = consentStorageKey(userIdRef.current, requestId);
    if (enabled) {
      localStorage.setItem(key, "1");
    } else {
      localStorage.removeItem(key);
    }
  }, []);

  const hasDeviceConsent = useCallback((requestId) => {
    if (typeof window === "undefined" || !userIdRef.current || !requestId) return false;
    return localStorage.getItem(consentStorageKey(userIdRef.current, requestId)) === "1";
  }, []);

  const clearWatcher = useCallback(() => {
    if (watchIdRef.current !== null && typeof navigator !== "undefined" && navigator.geolocation) {
      navigator.geolocation.clearWatch(watchIdRef.current);
      watchIdRef.current = null;
    }
    if (intervalRef.current !== null) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const stopLocally = useCallback(
    (requestId = null) => {
      clearWatcher();
      const targetId = requestId || activeReqRef.current;
      if (targetId) {
        setDeviceConsent(targetId, false);
      }
      activeReqRef.current = null;
      latestCoordsRef.current = null;
      lastSentCoordsRef.current = null;
      lastSentTimeRef.current = 0;
      setSession(null);
      setLiveCoords(null);
      setLastSentAt(null);
      setReconnecting(false);
      setAccuracyWarning("");
    },
    [clearWatcher, setDeviceConsent]
  );

  // Stop sharing when user logs out or switches away from donor role
  useEffect(() => {
    if (!user || user.role !== "donor") {
      clearWatcher();
      activeReqRef.current = null;
      setSession(null);
      setLiveCoords(null);
      setLastSentAt(null);
      setLocationError("");
      setAccuracyWarning("");
      setReconnecting(false);
    }
  }, [user, clearWatcher]);

  // Tick timer so "last sent X seconds ago" updates smoothly
  useEffect(() => {
    if (!session) return;
    const t = setInterval(() => setSecondsTick((n) => n + 1), 1000);
    return () => clearInterval(t);
  }, [session]);

  // Track Page Visibility API
  useEffect(() => {
    if (typeof document === "undefined") return;
    const onVis = () => setTabHidden(document.hidden);
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  const sendLocationFix = useCallback(
    async (requestId, coords, { force = false } = {}) => {
      if (!requestId || !coords) return null;
      if (typeof navigator !== "undefined" && navigator.onLine === false) {
        setReconnecting(true);
        return null;
      }

      const now = Date.now();
      const movedMeters = lastSentCoordsRef.current
        ? clientDistanceMeters(
            lastSentCoordsRef.current.latitude,
            lastSentCoordsRef.current.longitude,
            coords.latitude,
            coords.longitude
          )
        : null;
      const elapsed = now - lastSentTimeRef.current;

      if (!force && lastSentTimeRef.current > 0 && elapsed < 10000 && (movedMeters === null || movedMeters <= 20)) {
        return null;
      }

      try {
        const res = await api(`/donor/requests/${requestId}/location`, {
          method: "POST",
          body: {
            latitude: coords.latitude,
            longitude: coords.longitude,
            accuracy: coords.accuracy ?? null,
          },
        });
        lastSentCoordsRef.current = { latitude: coords.latitude, longitude: coords.longitude };
        lastSentTimeRef.current = Date.now();
        setLastSentAt(Date.now());
        setReconnecting(false);
        setLocationError("");
        return res;
      } catch (error) {
        if (error?.status === 400 || error?.status === 403 || error?.status === 404) {
          stopLocally(requestId);
          push("Live location sharing ended because the request is no longer active.", "info");
          return null;
        }
        setReconnecting(true);
        return null;
      }
    },
    [push, stopLocally]
  );

  // Retry quietly when browser regains connectivity
  useEffect(() => {
    if (typeof window === "undefined") return;
    const onOffline = () => {
      if (activeReqRef.current) setReconnecting(true);
    };
    const onOnline = () => {
      if (activeReqRef.current && latestCoordsRef.current) {
        sendLocationFix(activeReqRef.current, latestCoordsRef.current, { force: true });
      }
    };
    window.addEventListener("offline", onOffline);
    window.addEventListener("online", onOnline);
    return () => {
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("online", onOnline);
    };
  }, [sendLocationFix]);

  const stopSharing = useCallback(
    async (requestId = null, { notifyUser = true } = {}) => {
      const targetId = requestId || activeReqRef.current;
      stopLocally(targetId);
      if (!targetId) return;
      try {
        await api(`/donor/requests/${targetId}/location/stop`, { method: "POST" });
        if (notifyUser) push("Location sharing stopped", "info");
      } catch (error) {
        if (notifyUser) push(error.message, "error");
      }
    },
    [push, stopLocally]
  );

  const startSharing = useCallback(
    (requestId, hospitalName, { silentToast = false } = {}) => {
      if (!requestId) return;
      setLocationError("");
      setAccuracyWarning("");
      if (typeof navigator === "undefined" || !navigator.geolocation) {
        setLocationError("Geolocation is not supported in this browser.");
        return;
      }

      if (activeReqRef.current === requestId && watchIdRef.current !== null) {
        return;
      }

      clearWatcher();
      activeReqRef.current = requestId;
      setDeviceConsent(requestId, true);
      setSession({ requestId, hospitalName: hospitalName || "Hospital" });
      if (!silentToast) {
        push(`Sharing live location with ${hospitalName || "hospital"}`, "success");
      }

      watchIdRef.current = navigator.geolocation.watchPosition(
        (position) => {
          const coords = {
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
            accuracy: position.coords.accuracy,
          };
          latestCoordsRef.current = coords;
          setLiveCoords(coords);

          if (coords.accuracy != null && coords.accuracy > 100) {
            setAccuracyWarning(
              `Low GPS accuracy (~${Math.round(coords.accuracy)} m). Location updates may be approximate.`
            );
          } else {
            setAccuracyWarning("");
          }

          sendLocationFix(requestId, coords);
        },
        (err) => {
          if (err.code === 1) {
            clearWatcher();
            setDeviceConsent(requestId, false);
            activeReqRef.current = null;
            setSession(null);
            setLocationError(
              "Location permission was denied. Your acceptance is still recorded. To share location, open browser site settings (address bar lock/tune icon -> Location -> Allow) and click Share live location."
            );
            api(`/donor/requests/${requestId}/location/stop`, { method: "POST" }).catch(() => {});
          } else if (err.code === 2) {
            setLocationError("GPS signal is currently unavailable. Check device location services.");
          } else {
            setLocationError("Location fix timed out; waiting for GPS update...");
          }
        },
        { enableHighAccuracy: true, maximumAge: 5000, timeout: 15000 }
      );

      intervalRef.current = setInterval(() => {
        if (activeReqRef.current === requestId && latestCoordsRef.current) {
          sendLocationFix(requestId, latestCoordsRef.current, { force: true });
        }
      }, 10000);
    },
    [clearWatcher, push, sendLocationFix, setDeviceConsent]
  );

  const syncWithRequests = useCallback(
    (requests) => {
      if (!Array.isArray(requests) || !userIdRef.current) return;
      for (const req of requests) {
        const eligible =
          req.sharing_active === true &&
          !["fulfilled", "cancelled"].includes(req.status) &&
          (req.my_response === "accepted" || req.my_response === "contacted");

        if (eligible && hasDeviceConsent(req.id)) {
          if (activeReqRef.current !== req.id || watchIdRef.current === null) {
            startSharing(req.id, req.hospital_name, { silentToast: true });
          }
          return;
        }
        if (!eligible && hasDeviceConsent(req.id)) {
          setDeviceConsent(req.id, false);
          if (activeReqRef.current === req.id) {
            stopLocally(req.id);
          }
        }
      }
      if (activeReqRef.current !== null) {
        const current = requests.find((r) => r.id === activeReqRef.current);
        if (
          current &&
          (!current.sharing_active ||
            ["fulfilled", "cancelled"].includes(current.status) ||
            !["accepted", "contacted"].includes(current.my_response))
        ) {
          stopLocally(current.id);
        }
      }
    },
    [hasDeviceConsent, setDeviceConsent, startSharing, stopLocally]
  );

  useEffect(() => {
    return () => clearWatcher();
  }, [clearWatcher]);

  const secondsSinceSent =
    lastSentAt != null ? Math.max(0, Math.floor((Date.now() - lastSentAt) / 1000)) : null;

  return (
    <LocationShareContext.Provider
      value={{
        session,
        liveCoords,
        setLiveCoords,
        lastSentAt,
        secondsSinceSent,
        secondsTick,
        locationError,
        setLocationError,
        accuracyWarning,
        reconnecting,
        tabHidden,
        startSharing,
        stopSharing,
        stopLocally,
        syncWithRequests,
        sendLocationFix,
      }}
    >
      {children}
    </LocationShareContext.Provider>
  );
}

export function useDonorLocation() {
  const ctx = useContext(LocationShareContext);
  if (!ctx) throw new Error("useDonorLocation must be used inside LocationShareProvider");
  return ctx;
}
