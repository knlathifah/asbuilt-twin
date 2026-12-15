import type { Metadata, Viewport } from "next";
import "@fontsource-variable/archivo";
import "@fontsource-variable/dm-sans";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./globals.css";
import { site } from "@/lib/site";

// Rendered per request so each response gets its own CSP nonce (see middleware.ts).
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  metadataBase: new URL(site.url),
  title: "AsBuilt Twin: CAD as-builts to a validated GIS network",
  description:
    "A config-driven FME, Python and ArcGIS pipeline that turns district cooling as-built drawings into checked GIS layers and publishes only what passes QA.",
  openGraph: {
    title: "AsBuilt Twin",
    description: "CAD as-built drawings in, a validated network twin out.",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#0d0d0d",
  colorScheme: "dark",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="grain">{children}</body>
    </html>
  );
}
