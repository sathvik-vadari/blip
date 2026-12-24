// The private remote's On and Off. The phone presses a button (PUT), and the board picks it up when it checks in
// (POST). Both show the key from the BLIP_KEY setting. Vercel's runtime cache remembers the button until then.
import { createHash, timingSafeEqual } from "node:crypto";
import { getCache } from "@vercel/functions";

const hash = (text) => createHash("sha256").update(text).digest();
const say = (text, status = 200) => new Response(text, { status, headers: { "Cache-Control": "no-store" } });

const guarded = (work) => async (request) => {
  const key = process.env.BLIP_KEY ?? "", given = (request.headers.get("authorization") ?? "").slice(7);
  if (key.length < 8) return say("Set BLIP_KEY to at least 8 characters in Vercel.", 503);
  const cache = getCache(), wrong = `wrong ${request.headers.get("x-real-ip")}`;
  const tries = (await cache.get(wrong)) ?? 0; // 10 wrong keys, then 15 minutes of waiting
  if (tries >= 10) return say("Too many wrong keys. Try again in 15 minutes.", 429);
  if (timingSafeEqual(hash(given), hash(key))) return work(cache, await request.text());
  await cache.set(wrong, tries + 1, { ttl: 900 });
  return say("That's not the key.", 401);
};

// The phone looks: "on" or "off" as the board said last, unless it hasn't called for 2 minutes.
export const GET = guarded(async (cache) => say((await cache.get("state")) ?? "away"));

// The phone presses a button. It counts for 15 minutes.
export const PUT = guarded(async (cache, button) => {
  if (button !== "on" && button !== "off") return say("on or off?", 400);
  await cache.set("button", button, { ttl: 900 });
  return say(button);
});

// The board says how he is, and gets the button that was pressed, if any. He does what it says at once, so the
// phone sees it now, and not after his next call.
export const POST = guarded(async (cache, state) => {
  const button = await cache.get("button");
  if (button) await cache.delete("button");
  await cache.set("state", button ?? (state === "off" ? "off" : "on"), { ttl: 120 });
  return say(button ?? "");
});
