# Nine to Nine landing page

Open `index.html` by double-clicking it. Keep the `frames` folder beside it.

## Make it sell your own perfume
1. Open `src/shop.js`: put in your WhatsApp number, sizes, prices and message.
2. Open `src/index.html`: change the words.
3. In a terminal here: `npm install` once, then `npm run build`.

The lettering on the wall and on the glass is part of the 3D scene. To change it, edit `Nine` and `to` in `blender/perfume.py`
(liquid, glass and room colours are at the top of the same file), then render again.

## Rendering again (Blender 5)
    blender -b -P blender/anim.py -- 1920 64 out/final --gpu                    the wide film
    blender -b -P blender/anim.py -- 900 64 out/final --gpu --tall              the phone film, with the 9 to 9 logo
    blender -b -P blender/anim.py -- 1920 64 out/final 0 34 --gpu --plain       wide film for narrow windows, part 1
    blender -b -P blender/anim.py -- 1920 64 out/final 108 134 --gpu --plain    part 2
    python process.py        (needs opencv-python)
    npm run build
Start with an empty `out/final`: finished frames are skipped. If you move the camera or an ingredient, run once with `--spots`
and once with `--spots --tall`, so the labels on the page keep pointing at the right thing.

- `src/main.js` scroll timing (`MAP`), story clock (`HOURS`), spray, wear-time curves (`curve`)

Nine to Nine is invented. Prices and wear times are samples. Fonts: Kalnia and Hanken Grotesk (OFL). Smooth scroll: Lenis.
