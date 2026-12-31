# Translated images

This folder adds English to the pictures of the game: battle HUD, menus, map buttons, title cards, story cards, credits, signs and notes. It works on top of the existing English text translation in this repository. The new textures go back into the game's own archives, so no texture pack or special emulator is needed.

It also fixes some of the menu and item text the beta missed or that read awkwardly. The story dialogue is unchanged, apart from two system lines that had two names swapped.

## Build

```
pip install numpy pillow opencv-python
python image_text/build.py <original_japanese.iso> <english_beta.iso> <output.iso>
python patcher/make_patch.py <original_japanese.iso> <output.iso> EVA2_EN_beta.patch
```

Windows is needed because the lettering uses its fonts (Times New Roman Bold, Arial, Impact, Segoe, and a few others). The build was checked with Python 3.14. Another Python version can compress the same images to slightly different bytes, which changes the checksum but not the pictures.

## Files

| Path | What it is |
|---|---|
| `CHECKLIST.csv` | Every Japanese label found: meaning, approved English, wording as drawn, status, how it was tested, and why it was left if it was |
| `inv.json` | The textures that hold Japanese and where they are on the disc |
| `kept.json` | Textures kept in Japanese on purpose (the logo) |
| `tr/ui.json`, `tr/hgmt.json`, `tr/telop.json` | Wording for the images. The art scripts read it when they run |
| `tr/left.json`, `tr/code.json` | Japanese text the beta missed, and labels that needed more room |
| `tr/revise.json` | More natural item, menu and action wording. Made by `tools/revise.py` |
| `tr/wording/` | Source strings and wording changes read by `tools/revise.py` |
| `tr/GLOSSARY.md`, `tr/PROOF.md` | Shared terms and the first proofreading log. Some choices were changed later; `ui.json` is final |
| `art/` | Scripts that redraw each texture from the original one |
| `lib/` | Texture codec (`hgpt.py`), archives (`arc.py`), lettering (`render.py`), drawing helpers (`art.py`) |
| `build_iso.py` | Puts textures and text into a copy of the English beta |
| `tools/` | Scripts used to find the textures and write the checklist |

## Formats

- **HGAR** archives (`.HAR`): the rebuild keeps every record's offset modulo 16 and rebuilds all untouched archives byte for byte.
- **Compressed records** (`zpt`, `hpt`): 32-bit raw size followed by raw deflate. The game only handles dynamic Huffman blocks, so the compressor is limited to those. A fixed or stored block hangs the game.
- **HGPT** textures: 4 or 8 bits per pixel, swizzled, with a PS2 palette and PS2 alpha (128 is opaque). Some are 24-bit. Sprite rectangles are never changed.
- **HGMT** textures: the second image format, used by the status screens.
- `PROG/*.BIN` overlays load at `0x01F00000`.

All files are changed in place. Nothing on the disc moves, and the image is the same size as the beta.
