# Sofa fluff denial

[![make.fun contest](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![contest rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/gagbe88/sofa-fluff-denial/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![contest reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/gagbe88/sofa-fluff-denial/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

An entry for the make.fun contest u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1. The program draws one 1024 by 1024 PNG with the Python standard library alone, using its own small software renderer for anti aliased ellipses, rounded rectangles, polygons and strokes, then writing the pixels through zlib and struct with no imaging library at all. The scene is a golden retriever sitting up proudly on a teal sofa, eyes slid sideways, eyebrows up and a tongue tip out, while a shredded cushion on the right pours stuffing into the air and fluff drifts across the whole room. The dog wears a tuft of the evidence on its head and another on one ear, which is the joke. The composition puts a big warm head at the centre for thumbnail readability, keeps the sofa silhouette obvious behind it, and separates the cream fluff from the cream wall with soft shadows so every tuft still reads when the image is small. The drawing was rendered and revised eight times, each pass changing the pose, the ear shape, the mouth and the amount of drifting fluff, and the last pass pressed both pupils into the far corner of each eye and added lower lids so the sideways glance reads as a squint even at thumbnail size.

## Files

- `main.py`: the renderer and the scene. It writes `/output/entry.png`, falling back to
  `output/entry.png` when `/output` cannot be written.
- `README.md`, `LICENSE`, `.makefun/owner.json`, `.gitignore`: the usual repo furniture.

## Running it

```
python3 -P -s main.py
```

The run prints the path, the size and the byte count of the PNG it wrote. Nothing is downloaded,
nothing outside the standard library is imported, and the output is deterministic: the same
pixels every time.
