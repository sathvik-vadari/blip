// The private remote. Your phone leaves a wish here, "wake" or "sleep", and the board picks it up the next
// time it checks in. Both show the key from the BLIP_KEY setting. The wish is kept in an Upstash Redis
// database, which Vercel adds under Storage.
import { createHash, timingSafeEqual } from "node:crypto";

const reply = (status, body) => Response.json(body, { status, headers: { "Cache-Control": "no-store" } });
const hash = (text) => createHash("sha256").update(text).digest();

async function redis(...commands) {
  const url = process.env.KV_REST_API_URL ?? process.env.UPSTASH_REDIS_REST_URL;
  const token = process.env.KV_REST_API_TOKEN ?? process.env.UPSTASH_REDIS_REST_TOKEN;
  const answer = await fetch(`${url}/pipeline`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: JSON.stringify(commands) });
  if (!answer.ok) throw new Error(`database: HTTP ${answer.status}`);
  return (await answer.json()).map((one) => one.result);
}

// Returns a refusal, or nothing if the key is right. After 10 wrong keys an address has to wait 15 minutes.
async function refuse(request) {
  const key = process.env.BLIP_KEY ?? "";
  if (key.length < 8) return reply(503, { error: "Set BLIP_KEY to at least 8 characters in Vercel." });
  const from = `blip:wrong:${request.headers.get("x-real-ip") ?? "unknown"}`;
  const [wrong] = await redis(["GET", from]);
  if (Number(wrong) >= 10) return reply(429, { error: "Too many wrong keys. Try again in 15 minutes." });
  const given = (request.headers.get("authorization") ?? "").replace(/^Bearer /, "");
  if (timingSafeEqual(hash(given), hash(key))) return;
  await redis(["INCR", from], ["EXPIRE", from, 900]);
  return reply(401, { error: "That's not the key." });
}

async function answer(request, work) {
  try {
    return (await refuse(request)) ?? (await work());
  } catch (error) {
    console.error(error);
    return reply(503, { error: "The database didn't answer. Is one connected in Vercel?" });
  }
}

// The phone looks: what is Blip doing, and when did the board last check in?
export function GET(request) {
  return answer(request, async () => {
    const [state, wish] = await redis(["GET", "blip:state"], ["GET", "blip:wish"]);
    const { text = "", at = 0 } = JSON.parse(state ?? "{}");
    return reply(200, { state: text, ago: at ? Math.round((Date.now() - at) / 1000) : null, wish });
  });
}

// The phone sends { "wish": "wake" }, the board sends { "state": "asleep until 8:00" } and gets the wish.
export function POST(request) {
  return answer(request, async () => {
    const body = await request.json().catch(() => ({}));
    if (body.wish === "wake" || body.wish === "sleep") {
      await redis(["SET", "blip:wish", body.wish, "EX", 900]);
      return reply(200, { wish: body.wish });
    }
    if (typeof body.state === "string") {
      const [, wish] = await redis(["SET", "blip:state", JSON.stringify({ text: body.state.slice(0, 80), at: Date.now() })], ["GETDEL", "blip:wish"]);
      return reply(200, { wish });
    }
    return reply(400, { error: "Send a wish or a state." });
  });
}
