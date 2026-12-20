#!/usr/bin/env python3
"""Convert Tectonic's indexed tar bundle into a local ZIP bundle."""

import argparse
import gzip
import zipfile


def package_bundle(archive_path, index_path, output_path):
    with gzip.open(index_path, "rt", encoding="utf-8") as index, \
            open(archive_path, "rb") as archive, \
            zipfile.ZipFile(
                output_path,
                "w",
                compression=zipfile.ZIP_DEFLATED,
                compresslevel=6,
            ) as output:
        seen = set()
        for line_number, line in enumerate(index, start=1):
            fields = line.rstrip("\n").split(maxsplit=2)
            if len(fields) != 3:
                raise ValueError(f"Malformed bundle index line {line_number}")

            name, offset_text, length_text = fields
            if not name or name.startswith("/") or any(
                part in ("", ".", "..") for part in name.split("/")
            ):
                raise ValueError(f"Unsafe bundle path on index line {line_number}: {name!r}")
            if name in seen:
                raise ValueError(f"Duplicate bundle path on index line {line_number}: {name!r}")
            seen.add(name)

            offset = int(offset_text)
            length = int(length_text)
            if offset < 0 or length < 0:
                raise ValueError(f"Invalid offset or length on index line {line_number}")

            archive.seek(offset)
            compressed = archive.read(length)
            if len(compressed) != length:
                raise ValueError(f"Truncated bundle file on index line {line_number}")
            output.writestr(name, gzip.decompress(compressed))

        required = {"FILELIST", "SEARCH", "SHA256SUM"}
        missing = required - seen
        if missing:
            raise ValueError(f"Bundle index is missing required files: {', '.join(sorted(missing))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("index")
    parser.add_argument("output")
    args = parser.parse_args()
    package_bundle(args.archive, args.index, args.output)


if __name__ == "__main__":
    main()
