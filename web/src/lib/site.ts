function vercelUrl(): string | undefined {
  const host =
    process.env.VERCEL_ENV === "production"
      ? process.env.VERCEL_PROJECT_PRODUCTION_URL
      : process.env.VERCEL_URL;
  return host ? `https://${host}` : undefined;
}

export const site = {
  url: process.env.NEXT_PUBLIC_SITE_URL ?? vercelUrl() ?? "http://localhost:3000",
  repoUrl: process.env.NEXT_PUBLIC_REPO_URL ?? "https://github.com/knlathifah/asbuilt-twin",
  author: "Khadijah Nurul Lathifah",
  environment: process.env.VERCEL_ENV ?? "development",
} as const;
