/// <reference lib="webworker" />

// PWA shell cache + Firebase background messaging (compat).
const CACHE_NAME = "prime-job-shell-v2";
const SHELL = ["/", "/manifest.webmanifest", "/icon-192.png", "/icon-512.png", "/logo.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(SHELL))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return;

  event.respondWith(
    caches.match(req).then((cached) => {
      const fetchPromise = fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
          return res;
        })
        .catch(() => cached || caches.match("/"));
      return cached || fetchPromise;
    })
  );
});

// Firebase Cloud Messaging (compat) for background notifications.
try {
  importScripts("https://www.gstatic.com/firebasejs/10.12.2/firebase-app-compat.js");
  importScripts("https://www.gstatic.com/firebasejs/10.12.2/firebase-messaging-compat.js");
  firebase.initializeApp({
    apiKey: "AIzaSyDYjIP7rd9Q8-Cr5X6hzKGKgpiVjJRdrmQ",
    authDomain: "prime-job.firebaseapp.com",
    projectId: "prime-job",
    storageBucket: "prime-job.firebasestorage.app",
    messagingSenderId: "806097611477",
    appId: "1:806097611477:web:295cd0cce7fafd553e905c",
  });
  const messaging = firebase.messaging();
  messaging.onBackgroundMessage((payload) => {
    const title = (payload.notification && payload.notification.title) || "Prime Job";
    const body = (payload.notification && payload.notification.body) || "Nouvelle notification";
    const link = (payload.data && payload.data.link) || (payload.fcmOptions && payload.fcmOptions.link) || "/";
    self.registration.showNotification(title, {
      body,
      icon: "/icon-192.png",
      badge: "/icon-192.png",
      data: { link },
    });
  });
} catch (_) {
  // no-op: foreground messaging still handled by page.
}

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const link = (event.notification && event.notification.data && event.notification.data.link) || "/";
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientsArr) => {
      for (const client of clientsArr) {
        if ("focus" in client) {
          try { client.navigate(link); } catch (_) {}
          return client.focus();
        }
      }
      return self.clients.openWindow(link);
    })
  );
});
