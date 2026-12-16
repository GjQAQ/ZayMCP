#!/usr/bin/env python3
"""Build the manifest that fixes export batches and file names for a PSF field map."""

import argparse
import json
from pathlib import Path


def batches_for(document, batch_size):
    rows = document['rows']

    if batch_size is None:
        return [(row['row'], row['points']) for row in rows]

    flat = [point for row in rows for point in row['points']]

    return [
        (None, flat[index : index + batch_size])
        for index in range(0, len(flat), batch_size)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding='utf-8'))
    fields_document = json.loads(
        Path(config['fields_file']).read_text(encoding='utf-8')
    )
    channels = config['channels']
    psf = config.get('psf', {})
    analysis = psf.get('analysis', 'Huygens')

    if analysis not in ('Huygens', 'FFT'):
        raise SystemExit(f'psf.analysis must be Huygens or FFT, not {analysis!r}')

    kinds = {}

    for name, spec in channels.items():
        if isinstance(spec, list):
            kinds[name] = 'weights'
        elif isinstance(spec, dict) and 'wavelength' in spec:
            kinds[name] = 'wavelength'
        else:
            raise SystemExit(
                f'channel {name!r} must be a weight list or {{"wavelength": value}}'
            )

    if len(set(kinds.values())) != 1:
        raise SystemExit(
            'all channels must use the same form: weight lists or single wavelengths'
        )

    lengths = {
        name: len(spec) for name, spec in channels.items() if isinstance(spec, list)
    }

    if lengths and len(set(lengths.values())) != 1:
        raise SystemExit(f'channel weight lists differ in length: {lengths}')

    output_dir = Path(config['output_dir'])
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = f'{analysis}PSF'
    batches = batches_for(fields_document, config.get('field_batch'))
    manifest = {
        'fields_file': str(Path(config['fields_file']).resolve()),
        'grid': fields_document['grid'],
        'analysis': analysis,
        'psf': psf,
        'channels': channels,
        'batches': [
            {
                'index': index,
                'row': row,
                'points': points,
                'files': {
                    name: str(output_dir / f'{prefix}_{name}_b{index:02d}.npz')
                    for name in channels
                },
            }
            for index, (row, points) in enumerate(batches)
        ],
    }

    path = output_dir / 'manifest.json'
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    print(f'{len(batches)} batches, {len(channels)} channels -> {path}')


if __name__ == '__main__':
    main()
