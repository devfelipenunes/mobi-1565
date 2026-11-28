/** Resolve the Vercel-injected service URL at request time, not at build time.
 * A binding URL may include an internal prefix or use HTTP in local development.
 * It is trusted platform configuration, never supplied by the browser.
 */
export function backendBase(): URL | null {
  const value = process.env.MOBILITY_API_URL;
  if (!value) return null;
  const base = new URL(value);
  if (!["http:", "https:"].includes(base.protocol) || base.username || base.password || base.search || base.hash)
    throw new Error("Invalid mobility service binding");
  if (!base.pathname.endsWith("/")) base.pathname += "/";
  return base;
}
