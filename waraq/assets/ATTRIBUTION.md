# Art and licences

Every drawing in a Waraq deck comes from a permissively licensed set. This file
records where each one came from and what its licence allows, and it is the
attribution those licences ask for.

## Illustrations — unDraw

- Source: [undraw.co](https://undraw.co), illustrations by Katerina Limpitsouni.
- Vendored from the mirror [`balazser/undraw-svg-collection`](https://github.com/balazser/undraw-svg-collection)
  (`svgs/*.svg`), which republishes the unDraw set.
- Licence: unDraw's own licence. Free for personal and commercial use, no
  attribution required, and the illustrations may not be resold or republished
  as a competing illustration pack. Full text: <https://undraw.co/license>.
- Files: `waraq/assets/illustrations/*.svg` (the source drawings, as vendored).

## Icons — Lucide

- Source: [lucide.dev](https://lucide.dev), [`lucide-icons/lucide`](https://github.com/lucide-icons/lucide).
- Licence: ISC. Copyright (c) for portions of Lucide are held by Cole Bemis
  2013-2022, other portions by the Lucide contributors 2022.
- Files: `waraq/assets/icons/*.svg` (the source icons, stroke colour set to the
  Waraq cream at build time).

## How the palette is applied

The drawings ship in their authors' colours. `waraq/assets/build_assets.py`
rewrites every colour in each SVG once, then rasterises the result:

| original | becomes | why |
| --- | --- | --- |
| `#2f2e41`, `#3f3d56`, near-blacks | `#F4EFE6` cream | figures and line work read on navy |
| `#f2f2f2`, `#e6e6e6`, `#fff`, `#ccc` | `#38425F` / `#465270` navy | the paper, cards and screens inside the drawing recede |
| `#6c63ff`, `#ff6584` | `#E0703F` terracotta | one accent, the brand's |
| `#57b894` | `#86BFA6` sage | keeps green things green |
| skin and hair tones | unchanged | recolouring people is not a design decision |

Shapes that carry no fill inherit cream from the SVG root, because SVG's default
fill is black and a black blob on a navy panel looks like a hole. Any pure black
left in the raster is turned cream as a second guard.

## Rebuilding

```
python3 -m waraq.assets.build_assets     # needs cairosvg and Pillow
```

Writes `waraq/assets/png/*.png` (what the PPTX exporter embeds) and
`static/assets/illustrations/*.svg` plus `static/assets/icons/*.svg` (what the
browser preview loads). Both are committed, so the app itself needs no build
step and no image library beyond Pillow, which python-pptx already requires.
