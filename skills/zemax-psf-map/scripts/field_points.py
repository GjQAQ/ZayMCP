#!/usr/bin/env python3
"""Generate object-height field points from a sensor grid."""

import argparse
import json
import sys


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--object-distance', type=float, required=True)
    parser.add_argument('--focal-length', type=float, required=True)
    parser.add_argument(
        '--image-width', type=int, required=True, help='sensor width in pixels'
    )
    parser.add_argument(
        '--image-height', type=int, required=True, help='sensor height in pixels'
    )
    parser.add_argument(
        '--pixel-size', type=float, required=True, help='pixel size in micrometres'
    )
    parser.add_argument(
        '--columns', type=int, required=True, help='blocks across the sensor'
    )
    parser.add_argument(
        '--rows', type=int, required=True, help='blocks down the sensor'
    )
    parser.add_argument(
        '--quadrant',
        choices=['upper-left', 'upper-right', 'lower-left', 'lower-right', 'full'],
        default='upper-left',
    )
    parser.add_argument('--output', help='write JSON here instead of stdout')

    return parser.parse_args()


def main():
    args = parse()

    if args.object_distance <= 0 or args.focal_length <= 0:
        sys.exit('object distance and focal length must be positive')
    if args.image_width <= 0 or args.image_height <= 0 or args.pixel_size <= 0:
        sys.exit('sensor dimensions and pixel size must be positive')
    if args.columns <= 0 or args.rows <= 0:
        sys.exit('grid columns and rows must be positive')

    pixel = args.pixel_size / 1000.0
    width = args.image_width * pixel
    height = args.image_height * pixel
    block_width = width / args.columns
    block_height = height / args.rows
    ratio = args.object_distance / args.focal_length

    if args.quadrant == 'full':
        columns = range(args.columns)
        rows = range(args.rows)
    else:
        if args.columns % 2 or args.rows % 2:
            sys.exit(
                'columns and rows must be even for a quadrant, or use --quadrant full'
            )

        left = args.quadrant in ('upper-left', 'lower-left')
        top = args.quadrant in ('upper-left', 'upper-right')
        columns = (
            range(args.columns // 2) if left else range(args.columns // 2, args.columns)
        )
        rows = range(args.rows // 2) if top else range(args.rows // 2, args.rows)

    column_list = list(columns)
    row_list = list(rows)
    output_rows = []

    for local_row, sensor_row in enumerate(row_list):
        y = (height / 2 - (sensor_row + 0.5) * block_height) * ratio
        points = []

        for local_column, sensor_column in enumerate(column_list):
            x = (-width / 2 + (sensor_column + 0.5) * block_width) * ratio
            points.append(
                {
                    'column': local_column,
                    'sensor_column': sensor_column,
                    'x': x,
                    'y': y,
                }
            )

        output_rows.append(
            {'row': local_row, 'sensor_row': sensor_row, 'y': y, 'points': points}
        )

    document = {
        'geometry': {
            'object_distance': args.object_distance,
            'focal_length': args.focal_length,
            'ratio': ratio,
            'image_width_px': args.image_width,
            'image_height_px': args.image_height,
            'pixel_size_um': args.pixel_size,
            'image_width_mm': width,
            'image_height_mm': height,
            'block_width_mm': block_width,
            'block_height_mm': block_height,
            'quadrant': args.quadrant,
        },
        'grid': {
            'columns': len(column_list),
            'rows': len(row_list),
            'source_columns': args.columns,
            'source_rows': args.rows,
        },
        'rows': output_rows,
    }

    text = json.dumps(document, ensure_ascii=False, indent=2)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as file:
            file.write(text)
        print(
            f'{len(row_list)}x{len(column_list)} points, '
            f'ratio {ratio:.6g}, block {block_width:.6g}x{block_height:.6g} mm -> {args.output}'
        )
    else:
        print(text)


if __name__ == '__main__':
    main()
