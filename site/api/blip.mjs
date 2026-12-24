// The private remote's On and Off. The phone presses a button (PUT), and the board picks it up when it checks in
// (POST). Both show the key from the BLIP_KEY setting. Needs an Upstash Redis database, under Storage in Vercel.
import { createHash, timingSafeEqual } from "node:crypto";

const hash = (text) => createHash("sha256").update(text).digest();
const say = (text, status = 200) => new Response(text, { status, headers: { "Cache-Control": "no-store" } });

async function redis(...commands) {
  const { KV_REST_API_URL: url, KV_REST_API_TOKEN: token } = process.env;
  const answer = await fetch(`${url}/pipeline`, { method: "POST", headers: { Authorization: `Bearer ${token}` }, body: JSON.stringify(commands) });
  return (await answer.json()).map((one) => one.result);
}

const guarded = (work) => async (request) => {
  const key = process.env.BLIP_KEY ?? "", given = (request.headers.get("authorization") ?? "").slice(7);
  if (key.length < 8) return say("Set BLIP_KEY to at least 8 characters in Vercel.", 503);
  try {
    const wrong = `blip:wrong:${request.headers.get("x-real-ip")}`; // 10 wrong keys, then 15 minutes of waiting
    if ((await redis(["GET", wrong]))[0] >= 10) return say("Too many wrong keys. Try again in 15 minutes.", 429);
    if (timingSafeEqual(hash(given), hash(key))) return await work(await request.text());
    await redis(["INCR", wrong], ["EXPIRE", wrong, 900]);
    return say("That's not the key.", 401);
  } catch {
    return say("The database didn't answer. Is it connected in Vercel?", 503);
  }
};

// The phone looks: "on" or "off" as the board said last, unless it hasn't called for 2 minutes.
export const GET = guarded(async () => say((await redis(["GET", "blip:state"]))[0] ?? "away"));

// The phone presses a button. It counts for 15 minutes.
export const PUT = guarded(async (button) => {
  if (button !== "on" && button !== "off") return say("on or off?", 400);
  await redis(["SET", "blip:button", button, "EX", 900]);
  return say(button);
});

// The board says how he is, and gets the button that was pressed, if any.
export const POST = guarded(async (state) => {
  const [, button] = await redis(["SET", "blip:state", state === "off" ? "off" : "on", "EX", 120], ["GETDEL", "blip:button"]);
  return say(button ?? "");
});
