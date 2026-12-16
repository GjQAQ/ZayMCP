# Run plan and manifest

## Run plan

This page documents the files the workflow passes around. `make_manifest.py --config` reads a run plan such as the one below; the same plan is the parameter record the agent follows when calling the zaymcp tools.

```json
{
  "output_dir": "D:\\data\\psf-run",
  "fields_file": "D:\\data\\psf-run\\fields.json",
  "field_batch": null,
  "channels": {
    "R": [0.058, 0.105, 0.178, 0.997, 0.841],
    "G": [0.266, 0.679, 0.811, 0.355, 0.196],
    "B": [0.824, 0.502, 0.190, 0.129, 0.115]
  },
  "psf": {
    "analysis": "Huygens",
    "pupil_sampling": 256,
    "image_sampling": 64,
    "image_delta": 1.1,
    "psf_type": "Linear",
    "normalize": true,
    "use_polarization": false,
    "use_centroid": false
  }
}
```

- `output_dir`: where the npz files and `manifest.json` go.
- `fields_file`: output of `field_points.py`.
- `field_batch`: `null` exports one grid row per call and is required for `build_map.py`. An integer chunks all points into fixed-size batches; those batches have no row position, so the map cannot place them.
- `channels`: one or three entries. A value is either a weight list ordered **short wavelength first** (its length must equal the number of active wavelengths) or `{"wavelength": value_um}` for a single wavelength. One entry produces a grayscale map; three produce RGB in this order. A single-wavelength channel that the lens lacks is added for the run and removed afterwards.
- `psf.analysis`: `Huygens` calls `export_huygens_psf`; `FFT` calls `export_fft_psf`. Huygens reads `use_centroid`; FFT reads `surface` instead. FFT's `image_sampling` is capped at twice the pupil sampling, so the npz grid may be smaller.
- `psf`: the remaining keys are passed to the chosen tool. `wavelength` is `0` for a weight channel or the channel's row for a single wavelength.

`make_manifest.py` writes `manifest.json` into `output_dir` before the export, so the agent exports to the file paths it names.

Single-wavelength channels, for example the Fraunhofer lines:

```json
"channels": {
  "R": {"wavelength": 0.6563},
  "G": {"wavelength": 0.5876},
  "B": {"wavelength": 0.4861}
}
```

One channel makes a grayscale map:

```json
"channels": {"L": [0.058, 0.105, 0.178, 0.997, 0.841]}
```

## Fields file

```json
{
  "geometry": {"ratio": 463.4134, "block_width_mm": 0.06696, "block_height_mm": 0.06696, "quadrant": "upper-left"},
  "grid": {"columns": 16, "rows": 9, "source_columns": 32, "source_rows": 18},
  "rows": [
    {
      "row": 0,
      "sensor_row": 0,
      "y": 263.7564,
      "points": [
        {"column": 0, "sensor_column": 0, "x": -480.9676, "y": 263.7564}
      ]
    }
  ]
}
```

`grid.columns` and `grid.rows` are the computed quadrant dimensions. `row` and `column` are local to the quadrant; `sensor_*` record the position in the full grid.

## Manifest

```json
{
  "fields_file": "...\\fields.json",
  "grid": {"columns": 16, "rows": 9, "source_columns": 32, "source_rows": 18},
  "analysis": "Huygens",
  "psf": {"analysis": "Huygens", "pupil_sampling": 256, "image_sampling": 64, "image_delta": 1.116},
  "channels": {"R": ["..."]},
  "batches": [
    {
      "index": 0,
      "row": 0,
      "points": [{"column": 0, "sensor_column": 0, "x": -480.9676, "y": 263.7564}],
      "files": {"R": "...\\HuygensPSF_R_b00.npz", "G": "...", "B": "..."}
    }
  ]
}
```

Each npz holds `data` with shape `(fields in batch, 1, Ny, Nx)`. File names start with `HuygensPSF` or `FFTPSF`, matching the analysis.
