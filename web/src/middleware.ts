import { NextResponse, type NextRequest } from "next/server";

const ARCGIS = "https://js.arcgis.com https://*.arcgis.com https://*.arcgisonline.com";

export function middleware(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const dev = process.env.NODE_ENV !== "production";

  const csp = [
    `default-src 'self'`,
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${dev ? " 'unsafe-eval'" : ""}`,
    // ArcGIS widgets set inline styles at runtime, so styles cannot be nonce-locked.
    `style-src 'self' 'unsafe-inline' https://js.arcgis.com`,
    `img-src 'self' data: blob: ${ARCGIS}`,
    `font-src 'self' data: https://js.arcgis.com https://static.arcgis.com`,
    `connect-src 'self' ${ARCGIS}`,
    `worker-src 'self' blob:`,
    `object-src 'none'`,
    `base-uri 'self'`,
    `form-action 'self'`,
    `frame-ancestors 'none'`,
    `upgrade-insecure-requests`,
  ].join("; ");

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("x-nonce", nonce);
  requestHeaders.set("Content-Security-Policy", csp);

  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set("Content-Security-Policy", csp);
  return response;
}

export const config = {
  matcher: [
    {
      source: "/((?!_next/static|_next/image|data/|favicon.ico).*)",
      missing: [{ type: "header", key: "next-router-prefetch" }],
    },
  ],
};
