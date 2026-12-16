---
name: zemax-psf-map
description: Export, generate, or build a full-field PSF (Huygens or FFT) from Ansys Zemax OpticStudio through the ZayMCP MCP server and assemble the field map. Use when the user asks for a full-field PSF, a PSF field map, or an RGB or grayscale PSF image.
---

# Zemax PSF field map

Three stages: generate field points from the sensor format, export PSFs per channel, assemble the field map. The user decides every parameter; the numbers below are examples from one run, not defaults.

## Prerequisites

The agent must already have a `zaymcp` MCP server configured and connected, exposing tools such as `export_huygens_psf` and `set_system_rows`. If the tools are unavailable, stop and tell the user.

OpticStudio must be running with Programming > ZOS-API.NET Applications > Interactive Extension waiting.

## 1. Collect the parameters first

Confirm each group with the user before running anything.

- **Analysis**: Huygens or FFT. Both run through this workflow; their settings differ (see step 3).
- **Geometry**: object distance and focal length (same unit), sensor width and height in pixels, pixel size in µm, grid columns and rows, quadrant to compute (default upper-left).
- **PSF**: pupil sampling, image sampling, image delta in µm, `psf_type`, `normalize`, `use_centroid` (Huygens) or `surface` (FFT).
- **Channels**: three channel weight lists (for example R, G, B) make an RGB map; one weight list makes a grayscale map. If the user has not given weights, ask. When they have none, consider the Fraunhofer F, d, and C lines as three single-wavelength channels: C - red, d - green, F - blue.
- **Run**: fields per export batch (if the number of fields is too large to be set in one batch, default one grid row).
- **Map**: crop size in pixels, gap in pixels, upscale factor, normalization mode.

Example from one real run: 600 mm object distance, 1.2 mm focal length, 1920×1080 sensor, 1.1 µm pixels, 32×18 blocks, upper-left quadrant → 16×9 points; Huygens PSF, pupil 256, image 64, delta 1.1, no centroid; R/G/B weights; 16 fields per batch.

## 2. Generate the field points

The scripts live beside this SKILL.md. Field-point generation needs only the standard library; the map builder needs numpy and matplotlib.

```bash
python <skill>/scripts/field_points.py \
  --object-distance 600 --focal-length 1.2 \
  --image-width 1920 --image-height 1080 --pixel-size 1.1 \
  --columns 32 --rows 18 --quadrant upper-left \
  --output fields.json
```

The grid divides the sensor into `columns`×`rows` blocks. For block column `c` and row `r`, with block size `bw = width/columns`, `bh = height/rows`:

- `x = -width/2 + (c + 0.5) * bw`
- `y = +height/2 - (r + 0.5) * bh`

The field coordinate is the block center scaled by `r = (object distance) / (focal length)`. That ratio is the inverse magnification of a distant object: `m ≈ f/s`, so `object height = image height / m = image height * s/f`. The lens uses object-height fields in lens units, so the sensor pixel size must be converted to the same unit (the script converts µm to mm).

A quadrant halves both ranges. With even `columns` and `rows`, upper-left means columns `0..columns/2-1` and rows `0..rows/2-1`; row 0 is the top of the sensor (+Y). If the user wants the full grid, pass `--quadrant full`.

## 3. Export the PSFs

Write the run plan (see `references/config.md`) and build the manifest, which fixes the batches and file names:

```bash
python <skill>/scripts/make_manifest.py --config run.json
```

Then use the zaymcp MCP tools directly. A safe order:

1. Call `get_system_settings` for `units`, `fields`, and `wavelengths`. Require ObjectHeight fields, millimetre lens units, and every wavelength active. Keep every writable field row value (`x`, `y`, `weight`, vignetting, comment, ignore) and each wavelength weight so the lens can be restored exactly.
2. Map each channel:
   - Weight list: sort the wavelengths ascending, then set each row's weight with `set_system_rows(section='wavelengths', action='change', number=row, values={'weight': ...})`. The list is short wavelength first; the editor often stores rows long first.
   - Single wavelength: use an active row within 0.1 nm, or add one with `set_system_rows(section='wavelengths', action='add', values={'wavelength': ..., 'weight': 1.0})` and remember the row.
3. For each batch in the manifest: read the current field count, remove extra rows from the end, add missing rows, set each row's `x`, `y`, and `weight`, then call the export tool.
4. Restore the original rows and weights, then remove any wavelength you added, highest row number first.

Call `export_huygens_psf` or `export_fft_psf` according to the analysis; its MCP schema lists the arguments and their allowed values. From the manifest, `paths` is the batch's file path and `field` is `[1..len(points)]`; `wavelength` is `0` for a weight channel (all active wavelengths, weighted) or the channel's row for a single wavelength.

A channel is either a list of weights ordered short to long over the active wavelengths, or `{"wavelength": value_um}` for one wavelength. One channel produces a grayscale map, three produce an RGB map, and the order of `channels` is the colour order.

### What goes wrong

- **Tools unavailable**: stop and tell the user the zaymcp MCP server is not configured. Do not start it from source.
- **"no Interactive Extension session is waiting"**: the user must open Programming > ZOS-API.NET Applications > Interactive Extension. Only one external program can connect at a time.
- **`section Field required`**: `set_system_rows` takes `section`, not `name`.
- **Wrong colours or brightness**: the weights were mapped in the wrong order. Log the mapping (wavelength row → weight) and check it against the user's short-first list.
- **Huygens PSF at 512 pupil sampling is extremely slow** — one 16-field row took over an hour. Warn the user; 256 is roughly four times faster. Batch by row because OpticStudio may reject a very large field list.
- **Interrupted run**: the agent stops before restoring. Reconnect and restore the fields and weights with the same tools, and ask the user to close the leftover analysis window in OpticStudio; no MCP tool closes analyses.
- Never save the lens. Restoring the values leaves the window marked as modified, which is expected.

## 4. Build the field map

```bash
python <skill>/scripts/build_map.py \
  --manifest manifest.json --output psf_map.png \
  --crop 51 --gap 1 --scale 4
```

For each grid cell and channel: centre-crop to `crop`×`crop`, divide that channel's cell by its pixel sum, then divide all channels by the cross-channel maximum. Equal channel energy makes the colour show which channel is more concentrated rather than which is brighter. Then assemble cells with `gap` black pixels, and upscale with nearest neighbour so every pixel becomes `scale`×`scale` identical pixels. The map is grayscale for one channel and RGB for three.

Centre-cropping preserves the PSF's position within its grid. With `use_centroid=false` the spot often sits off-centre; that offset is real and should not be removed unless the user asks for per-spot centring.

## Verification

- Each npz has shape `(batch fields, 1, Ny, Nx)`, finite values, and `image_delta` equal to the requested value.
- `manifest.json` lists every batch and every channel file.
- The map is `(rows*crop + (rows-1)*gap) * scale` tall and `(columns*crop + (columns-1)*gap) * scale` wide; gap rows and columns are black.
- The lens is back to its original field count and wavelength weights.

## References

- `references/config.md` — run plan and manifest schema.
- `scripts/field_points.py` — sensor grid → object-height field points.
- `scripts/make_manifest.py` — fixes export batches and file names.
- `scripts/build_map.py` — RGB or grayscale field map.
