import { afterEach, expect, it, vi } from "vitest";

const publicUrl = "https://www.policyengine.org/us/keep-your-pay-act";
const directVisit = [
  {
    type: "header",
    key: "x-forwarded-host",
    value: "keep-your-pay-act\\.vercel\\.app",
  },
];

afterEach(() => {
  vi.unstubAllEnvs();
});

it.each([
  { mode: "the default base path", basePath: undefined },
  { mode: "an empty base path", basePath: "" },
])("loads the direct-host redirects with $mode", async ({ basePath }) => {
  vi.stubEnv("NEXT_PUBLIC_BASE_PATH", basePath);
  vi.resetModules();
  const { default: config } = await import("../next.config.mjs");

  expect(config.basePath ?? "").toBe(basePath ?? "/us/keep-your-pay-act");
  expect(await config.redirects?.()).toEqual([
    {
      source: "/",
      basePath: false,
      has: directVisit,
      destination: publicUrl,
      permanent: true,
    },
    { source: "/", has: directVisit, destination: publicUrl, permanent: true },
    {
      source: "/:path*",
      has: directVisit,
      destination: `${publicUrl}/:path*`,
      permanent: true,
    },
  ]);
});
