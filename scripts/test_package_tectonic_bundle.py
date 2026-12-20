import gzip
import tempfile
import unittest
import zipfile
from pathlib import Path

from package_tectonic_bundle import package_bundle


class PackageTectonicBundleTests(unittest.TestCase):
    def test_builds_zip_from_indexed_gzip_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            files = {
                "FILELIST": b"file hash\n",
                "SEARCH": b"/\n",
                "SHA256SUM": b"0" * 64,
                "tex/latex/example.sty": b"package contents",
            }
            archive_path = root / "bundle.tar"
            index_path = root / "bundle.tar.index.gz"
            output_path = root / "bundle.zip"
            rows = []
            with archive_path.open("wb") as archive:
                for name, contents in files.items():
                    compressed = gzip.compress(contents)
                    offset = archive.tell()
                    archive.write(compressed)
                    rows.append(f"{name} {offset} {len(compressed)}\n")
            with gzip.open(index_path, "wt", encoding="utf-8") as index:
                index.writelines(rows)

            package_bundle(archive_path, index_path, output_path)

            with zipfile.ZipFile(output_path) as bundle:
                self.assertEqual(bundle.read("tex/latex/example.sty"), b"package contents")
                self.assertEqual(set(bundle.namelist()), set(files))

    def test_rejects_paths_escaping_bundle_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            archive_path = root / "bundle.tar"
            index_path = root / "bundle.tar.index.gz"
            output_path = root / "bundle.zip"
            archive_path.write_bytes(b"")
            with gzip.open(index_path, "wt", encoding="utf-8") as index:
                index.write("../outside 0 0\n")

            with self.assertRaisesRegex(ValueError, "Unsafe bundle path"):
                package_bundle(archive_path, index_path, output_path)


if __name__ == "__main__":
    unittest.main()
