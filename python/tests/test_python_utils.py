# Copyright © 2024 Apple Inc.

import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from mlx.data.datasets.common import FileProgressBar, file_digest, unzip
from mlx.data.features.audio import FrequencyScale, mfsc, tri_filterbank
from mlx.data.tokenizer_helpers import _iterate_spm_tokens


class TestPythonUtils(unittest.TestCase):
    def test_progress_bar_zero_total_size_no_division_by_zero(self):
        out = io.StringIO()
        pb = FileProgressBar(0, "Empty", quiet=False, outfile=out)
        pb.update(0)
        pb.finalize()
        self.assertIn("Empty", out.getvalue())

        with tempfile.TemporaryDirectory() as tmpdir:
            empty = Path(tmpdir) / "empty.bin"
            empty.write_bytes(b"")
            digest = file_digest(empty, hashlib.sha256(), quiet=False).hexdigest()
            self.assertEqual(digest, hashlib.sha256(b"").hexdigest())

    def test_unzip_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            archive = Path(tmpdir) / "evil.zip"
            dst = Path(tmpdir) / "extract"
            dst.mkdir()
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../escape.txt", "boom")

            with self.assertRaises(ValueError):
                unzip(archive, dst, quiet=True)
            self.assertFalse((Path(tmpdir) / "escape.txt").exists())

    def test_tri_filterbank_validates_log10_and_frequency_bounds(self):
        with self.assertRaises(ValueError):
            tri_filterbank(40, 257, 16000, lowfreq=0, freqscale=FrequencyScale.LOG10)
        with self.assertRaises(ValueError):
            mfsc(40, 16000, low_freq=0, freq_scale=FrequencyScale.LOG10)
        with self.assertRaises(ValueError):
            tri_filterbank(40, 257, 16000, lowfreq=4000, highfreq=2000)

    def test_iterate_spm_tokens_preserves_tab_and_whitespace_tokens(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            vocab = Path(tmpdir) / "test.vocab"
            vocab.write_bytes(b"\t\t-1.5\n \t-2.0\nhello\t-0.5\n")
            tokens = list(_iterate_spm_tokens(str(vocab)))
            self.assertEqual(tokens, [(b"\t", -1.5), (b" ", -2.0), (b"hello", -0.5)])


if __name__ == "__main__":
    unittest.main()
