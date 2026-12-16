#!/usr/bin/env python3
"""Assemble exported PSFs into one RGB or grayscale field map."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy

matplotlib.use('Agg')
import matplotlib.pyplot as plt


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument(
        '--crop', type=int, default=51, help='cell size after centre cropping'
    )
    parser.add_argument('--gap', type=int, default=1, help='black pixels between cells')
    parser.add_argument(
        '--scale', type=int, default=4, help='nearest-neighbour upscale factor'
    )
    parser.add_argument(
        '--normalize',
        choices=['energy', 'peak', 'none'],
        default='energy',
        help='energy: each channel to unit pixel sum, then divide by the cross-channel maximum',
    )

    return parser.parse_args()


def main():
    args = parse()
    manifest = json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    channels = list(manifest['channels'])

    if len(channels) not in (1, 3):
        raise SystemExit(
            f'the map needs one channel (grayscale) or three (RGB), not {len(channels)}'
        )

    rows = manifest['grid']['rows']
    columns = manifest['grid']['columns']
    cell = args.crop
    step = cell + args.gap
    shape = (
        rows * cell + (rows - 1) * args.gap,
        columns * cell + (columns - 1) * args.gap,
    )
    field_map = numpy.zeros(shape if len(channels) == 1 else (*shape, 3))

    for batch in manifest['batches']:
        row = batch['row']

        if row is None:
            raise SystemExit(
                'the map needs one export batch per grid row; field_batch must be null'
            )

        data = {
            channel: numpy.load(batch['files'][channel])['data'][:, 0].astype(float)
            for channel in channels
        }

        for field_index, point in enumerate(batch['points']):
            column = point['column']
            cells = {}

            for channel in channels:
                image = data[channel][field_index]
                top = (image.shape[0] - cell) // 2
                left = (image.shape[1] - cell) // 2
                cells[channel] = image[top : top + cell, left : left + cell]

            if args.normalize == 'energy':
                for channel in channels:
                    total = float(cells[channel].sum())

                    if total > 0:
                        cells[channel] = cells[channel] / total

                peak = max(float(value.max()) for value in cells.values())
            elif args.normalize == 'peak':
                peak = max(float(value.max()) for value in cells.values())
            else:
                peak = 1.0

            top = row * step
            left = column * step

            if len(channels) == 1:
                channel = channels[0]
                value = cells[channel] / peak if peak > 0 else cells[channel]
                field_map[top : top + cell, left : left + cell] = value[::-1]
            else:
                for channel_index, channel in enumerate(channels):
                    value = cells[channel] / peak if peak > 0 else cells[channel]
                    field_map[top : top + cell, left : left + cell, channel_index] = (
                        value[::-1]
                    )

    field_map = numpy.repeat(
        numpy.repeat(field_map, args.scale, axis=0), args.scale, axis=1
    )

    if len(channels) == 1:
        plt.imsave(args.output, field_map, cmap='gray', vmin=0, vmax=1)
    else:
        plt.imsave(args.output, field_map)

    print(f'{field_map.shape[1]}x{field_map.shape[0]} -> {args.output}')


if __name__ == '__main__':
    main()
