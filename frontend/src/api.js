export function apiOrigin(value, base) {
  let url;
  try {
    url = new URL(value, base);
  } catch {
    throw new Error("Set a valid HTTPS API URL or a local development address.");
  }
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if (url.username || url.password || (url.protocol !== "https:" && !(url.protocol === "http:" && local))) {
    throw new Error("Set the API URL to HTTPS or a local development address.");
  }
  return url.origin;
}
export async function request(path, token, body, signal = AbortSignal.timeout(32000)) {
  const origin = apiOrigin(import.meta.env?.VITE_API_URL || "http://127.0.0.1:8000", globalThis.location?.origin);
  const response = await fetch(new URL(path, origin), {
    method: body ? "POST" : "GET",
    headers: { Authorization: `Bearer ${token}`, ...(body && { "Content-Type": "application/json" }) },
    body: body && JSON.stringify(body),
    signal,
    redirect: "error",
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw Object.assign(new Error(data?.detail || "ShopAgent is temporarily unavailable."), {
      status: response.status,
    });
  }
  if (!data) throw new Error("ShopAgent returned an unreadable response.");
  return data;
}

