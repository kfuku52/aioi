"""Adversarial archive boundary checks, without real raw files or extraction."""
import io
from pathlib import Path
import sqlite3
import tarfile
import tempfile
import unittest
import zlib

from real_yeast_archive_export import digest,sha,safe_name,stream_selected


class StreamingEvidenceTests(unittest.TestCase):
    def bundle(self,root,files):
        path=root/'source.tar'
        with tarfile.open(path,'w') as t:
            for name,data in files:
                member=tarfile.TarInfo(name);member.size=len(data);t.addfile(member,io.BytesIO(data))
        return dict(archive=dict(archive_path=str(path),archive_bytes=path.stat().st_size,archive_sha256=sha(path)))

    def db(self):
        c=sqlite3.connect(':memory:');c.execute('CREATE TABLE files(kind,path,sha256,size,data_zlib,PRIMARY KEY(kind,path))');return c

    def test_only_database_rows_no_member_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta=self.bundle(root,[('run/a.json',b'{"a":1}'),('run/unneeded.log',b'data')]);c=self.db()
            result=stream_selected(c,'runs',meta,{'run/a.json':digest(b'{"a":1}')})
            self.assertEqual(result['selected_files'],1);self.assertEqual(result['extracted_files'],0)
            self.assertEqual([p.name for p in root.iterdir()],['source.tar'])
            self.assertEqual(zlib.decompress(c.execute('SELECT data_zlib FROM files').fetchone()[0]),b'{"a":1}')

    def test_content_hash_and_missing_members_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta=self.bundle(root,[('a',b'changed')])
            with self.assertRaises(ValueError):stream_selected(self.db(),'runs',meta,{'a':digest(b'original')})
            with self.assertRaises(ValueError):stream_selected(self.db(),'runs',meta,{'missing':None})

    def test_duplicate_and_unsafe_members_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta=self.bundle(root,[('a',b'x'),('a',b'x')])
            with self.assertRaises(ValueError):stream_selected(self.db(),'runs',meta,{'a':digest(b'x')})
        for name in ('../escape','/absolute','a/../../escape'):
            with self.assertRaises(ValueError):safe_name(name)

    def test_whole_archive_hash_checked_even_after_last_selected_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta=self.bundle(root,[('a',b'x')]);meta['archive']['archive_sha256']='0'*64
            with self.assertRaises(AssertionError):stream_selected(self.db(),'runs',meta,{'a':digest(b'x')})


if __name__=='__main__':unittest.main()
