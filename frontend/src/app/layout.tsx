import type { Metadata, Viewport } from "next";
import "./globals.css";
import "./animations.css";
import { AuthProvider } from "@/context/AuthContext";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { PrimeAssistantWidget } from "@/components/PrimeAssistantWidget";
import { AmbientLayer } from "@/components/AmbientLayer";
import { IntroSplash } from "@/components/IntroSplash";

export const metadata: Metadata = {
  title: "Prime Job — Emploi, Stages & Services Professionnels",
  description:
    "Plateforme web intelligente dédiée à l'emploi, aux stages et aux services professionnels au Cameroun et en Afrique.",
  manifest: "/manifest.webmanifest",
  icons: {
    icon: "/icon-192.png",
    apple: "/apple-icon.png",
  },
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Prime Job",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#4f46e5" },
    { media: "(prefers-color-scheme: dark)", color: "#070b14" },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" suppressHydrationWarning>
      <body>
        <IntroSplash />
        <AmbientLayer />
        <AuthProvider>
          <Navbar />
          <main style={{ minHeight: "calc(100vh - 210px)" }}>{children}</main>
          <Footer />
          <PrimeAssistantWidget />
        </AuthProvider>
      </body>
    </html>
  );
}
