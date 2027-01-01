export const firebaseConfig = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY || "AIzaSyDYjIP7rd9Q8-Cr5X6hzKGKgpiVjJRdrmQ",
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN || "prime-job.firebaseapp.com",
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID || "prime-job",
  storageBucket: process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET || "prime-job.firebasestorage.app",
  messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID || "806097611477",
  appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID || "1:806097611477:web:295cd0cce7fafd553e905c",
  measurementId: process.env.NEXT_PUBLIC_FIREBASE_MEASUREMENT_ID || "G-NTKQHNKFXZ",
};

export const firebaseVapidKey =
  process.env.NEXT_PUBLIC_FIREBASE_VAPID_KEY ||
  "BDDc42xFlPCpmIeWERszmT_ksF1vGd4G-ZcbBcR8p2Acd1JaFdhg1RX6Z3z0uKJCZFFIUfIOA7QYssRUbn41msc";
