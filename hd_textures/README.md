# HD textures for 4K play in PCSX2

Scripts that let PCSX2 show the game with textures at twice the size and text sharp enough for a 4K screen. No textures are included: the pack is built from your own copy of the game.

The PS2 game cannot load bigger textures itself, so they come from PCSX2's texture replacement. That normally fails for this game, because PCSX2 recognises a texture by its contents and most of this game's textures have leftover memory around them. `patch_iso.py` makes a copy of the ISO that fixes this. Text, story and gameplay stay the same.

## How to use it

You need the English ISO (the original Japanese one works too, but the font is only prepared for English text), PCSX2 2.x, Python 3, about 5 GB of free space and preferably an NVIDIA card.

1. Install [PyTorch](https://pytorch.org/get-started/locally/) for your graphics card, then
   ```
   pip install numpy pillow opencv-python xxhash spandrel
   ```
2. Get a 2x upscaling model. The scripts were made with **AniScale2 Omni** (`2x_AniScale2_Omni_i16_40K.pth`) by Sirosky, from the [Upscale-Hub releases](https://github.com/Sirosky/Upscale-Hub/releases). Other 2x models that [spandrel](https://github.com/chaiNNer-org/spandrel) supports should work as well.
3. Get the font for dialogue, [Zen Old Mincho Bold](https://fonts.google.com/specimen/Zen+Old+Mincho) (free, SIL Open Font License). Of the fonts tried it was the closest to the game's own.
4. Make the HD ISO:
   ```
   python hd_textures/patch_iso.py game_EN.iso game_EN_HD.iso
   ```
   It also saves two small files for PCSX2 next to the new ISO, for step 7.
5. Build the pack (3,133 files, 1.2 GB, about 10 minutes on an RTX 5070 Ti):
   ```
   python hd_textures/build_pack.py game_EN_HD.iso 2x_AniScale2_Omni_i16_40K.pth "<PCSX2 folder>/textures/SLPS-25299/replacements" --font ZenOldMincho-Bold.ttf
   ```
6. If your ISO has the translated images (the `image_text` folder), draw their text again at five times the size. This needs the `image_text/jp` folder that `image_text/build.py` makes, and takes about 7 minutes:
   ```
   python hd_textures/labels.py 2x_AniScale2_Omni_i16_40K.pth "<PCSX2 folder>/textures/SLPS-25299/replacements"
   ```
7. Copy the two files from step 4 into your PCSX2 folder: the `.ini` into `gamesettings` and the `.pnach` into `patches`. They set, for this ISO only:
   - Vulkan, 6x internal resolution (for a 4K screen), Load Textures on, Asynchronous Texture Loading off
   - the "Sharp Picture" patch

   If the game already has its own settings in PCSX2, change them under Properties instead (Graphics and Patches).

Memory card saves carry over. Save states made with another ISO do not.

**Sharp Picture:** the game draws every finished frame three times, one line up, one line down and in place, so that thin lines do not flicker on an old TV. At a high resolution this shows as double edges on everything, and most of all on text. The patch leaves only the copy in place.

**Why Vulkan:** PCSX2 2.8.2 sometimes lost the graphics device when the title screen loaded its new textures. With asynchronous loading on this happened in 3 of 10 starts, with Direct3D 12 and with Vulkan. With it off, Vulkan had no failure in 18 starts. Direct3D 12 still had one.

## What the pack does

- Every picture is enlarged once, by 2x. A second pass would invent detail that is not in the art.
- The original colours are kept: whatever the model shifts over larger areas is put back.
- Transparency is enlarged separately and stays on the PS2 scale (128 is opaque).
- Dialogue letters are drawn from a real font at 6x. Each one is fitted to the box of the game's own 1-bit letter, so spacing and line breaks do not change.
- Labels, title cards and the battle display get their text from the same fonts and layout as the translated images, at 5x, on top of an enlarged background without text.
- Repeating ground and wall textures are enlarged with their opposite edge next to them, so no seams appear.

## Files

| File | What it does |
|---|---|
| `patch_iso.py` | Makes the HD ISO, the settings file and the Sharp Picture patch. The changes to the program are explained at the top |
| `build_pack.py` | Reads all textures from the ISO, enlarges them and saves them |
| `names.py` | Works out the file name PCSX2 will look for |
| `labels.py` | Draws the text of the translated images again at 5x |
| `font.py` | The font image with large letters |
| `hgpt.py` | Reads the game's texture formats |

## Known limits

- The opening movie and other videos are not textures and stay as they are.
- Japanese characters outside the prepared set still work, but a font image that contains them falls back to the original letters.
- Without the font from step 3, or on a system without Windows' fonts, letters are only smoothed. `labels.py` needs Windows, like `image_text`.
- Text that is painted into a photo in perspective (some signs and notes) and lettering that was already English in the original game are enlarged like pictures, by 2x.
- Two noise textures of one battle demo use another format and are left alone.
