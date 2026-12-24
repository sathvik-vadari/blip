# Blip's website

`/` introduces Blip. `/remote` is his private remote: it asks for a key, and then it has two buttons, On and
Off, that work from anywhere. No build step and no database.

## Put it on Vercel

1. In Vercel, choose **Add New > Project** and import this repository. Set **Root Directory** to `site` and leave the
   framework on **Other**.
2. Under **Environment Variables**, add `BLIP_KEY` with a key of your choice, at least 8 characters. Use one you
   don't use anywhere else. Then deploy.
3. Plug the board into the computer and run `python setup_remote.py` in the main folder. It asks for the site's
   `vercel.app` address and the key.

Then open `/remote` on your phone, type the key once, and add the page to your home screen.

## How it works

The board asks `/api/blip` which button was pressed: every 15 seconds or so while he is on, and every 5 while he
is off. A button counts for 15 minutes.
After 10 wrong keys, an address has to wait 15 minutes.

The pictures in `scenes/` come from `python blip/web.py`. The font is Parkinsans, under the Open Font License
(`fonts/OFL.txt`).
