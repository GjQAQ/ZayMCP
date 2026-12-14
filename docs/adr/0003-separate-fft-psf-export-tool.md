# 0003. Export FFT PSF through its own tool

- Status: Accepted
- Date: 2026-12-14

## Context

`export_huygens_psf` exports a Huygens PSF. FFT PSF is a separate OpticStudio analysis with a different settings object. The two share the data grid and the output files, but their inputs differ:

- Huygens uses `PupilSampleSize` and `ImageSampleSize` (`SampleSizes`). FFT uses `SampleSize` and `OutputSize` (`PsfSampling`), and OpticStudio caps `OutputSize` at twice `SampleSize`.
- FFT selects a surface with `UseImageSurface`, `UseObjectiveSurface`, or `SetSurfaceNumber`. Huygens has no surface selector.
- Huygens uses `HuygensPsfTypes`: `Linear`, `Log_Minus_1` through `Log_Minus_5`, `Real`, `Imaginary`, and `Phase`. FFT uses `FftPsfType`: `Linear`, `Log`, `Real`, `Imaginary`, and `Phase`.
- Huygens has `UseCentroid`. FFT does not.

A single tool with an algorithm switch would expose one schema whose parameters change meaning or validity with that switch.

## Decision

Expose FFT PSF export as its own tool, separate from `export_huygens_psf`. Keep separate tool schemas, session methods, and docstrings. Share the internal data layout and the `.npz`, `.mat`, and `.png` writers.

## Considered options

- One `export_psf(algorithm=...)` tool. Rejected because the sampling properties, surface selector, PSF type values, and output-size cap differ. The host would receive a union of settings that are valid only for one algorithm.
- Two tools with duplicated export code. Rejected. The file writers and the `(field, wavelength, y, x)` data layout are the same; only the analysis setup differs.

## Consequences

- Each tool describes only the settings its analysis accepts.
- The shared writer accepts the common data layout and per-combination coordinates.
- A future PSF analysis follows the same pattern: one tool per analysis, with shared output code.
- FFT export is not part of this change; this record fixes the interface decision.
