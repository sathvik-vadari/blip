# Blip's website

`/` introduces Blip. `/remote` is his private remote: it asks for a key, and then you can wake him or send him
to sleep from anywhere. No build step and no packages.

## Put it on Vercel

1. In Vercel, choose **Add New > Project** and import this repository. Set **Root Directory** to `site`, leave the
   framework on **Other**, and deploy.
2. In the project, open **Storage** and add **Upstash for Redis** (the free plan is plenty). Connect it to the
   project. That adds the two `KV_REST_API_...` settings by itself.
3. Under **Settings > Environment Variables**, add `BLIP_KEY` with a key of your choice, at least 8 characters.
   Use one you don't use anywhere else.
4. Under **Deployments**, redeploy the latest one, so that it gets the new settings.
5. Plug the board into the computer and run `python setup_remote.py` in the main folder. It asks for the
   site's `vercel.app` address and the key.

Then open `/remote` on your phone, type the key once, and add the page to your home screen.

## How it works

The phone leaves a wish at `/api/blip`, and the board picks it up when it checks in, every 15 seconds or so. A
wish expires after 15 minutes. After 10 wrong keys, an address has to wait 15 minutes.

The pictures in `scenes/` come from `python blip/web.py`. The font is Parkinsans, under the Open Font License
(`fonts/OFL.txt`).
