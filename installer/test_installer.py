"""Run with python3 installer/test_installer.py. No network, apt writes or real builds."""
import csv
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import dependencies
import install
import prepare


class Tests(unittest.TestCase):
    def test_locks(self):
        with (prepare.REPO/'private-debs.csv').open() as f:
            self.assertEqual(set(dependencies.DEBS),{r['archive'].split('_')[0] for r in csv.DictReader(f)})
        hashes={}
        for r in prepare.SOURCES:
            self.assertEqual(hashes.setdefault(r['name'],r['sha256']),r['sha256'])
            self.assertTrue(r['url'].startswith('https://'))
            self.assertRegex(r['sha256'],r'^[0-9a-f]{64}$')

    def test_refuse_existing_prefix(self):
        with tempfile.TemporaryDirectory() as temp:
            marker=Path(temp)/'keep'
            marker.write_text('untouched')
            r=subprocess.run([prepare.REPO/'install.sh','--prefix',temp,'--offline'],capture_output=True)
            self.assertNotEqual(0,r.returncode)
            self.assertEqual('untouched',marker.read_text())

    def test_corrupt_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/prepare.SOURCES[0]['name']).write_bytes(b'bad')
            with self.assertRaises(RuntimeError):
                prepare.fetch(root,True)

    def test_protect_host(self):
        for plan in ['Remv libfoo','Inst libfoo [1.0] (2.0 Ubuntu)','Inst ros-humble-example (1.0 Ubuntu)']:
            with patch('dependencies.subprocess.check_output',side_effect=['libfoo installed',plan]), \
                 patch('dependencies.subprocess.run') as apply:
                with self.assertRaises(RuntimeError):
                    dependencies.host_dependencies(True)
                apply.assert_not_called()

    def test_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch('install.subprocess.run',side_effect=[subprocess.CompletedProcess([],0),
                                                            subprocess.CompletedProcess([],1)]):
                with self.assertRaises(RuntimeError):
                    install.build(root,2)
            self.assertTrue((root/'.build-logs/base.ok').exists())
            self.assertFalse((root/'.build-logs/gui.ok').exists())
            with patch('install.subprocess.run',return_value=subprocess.CompletedProcess([],0)) as calls:
                install.build(root,1)
                self.assertIn('gui/build.sh',calls.call_args_list[0].args[0])
                self.assertIn('-j1 ',calls.call_args_list[0].args[0][2])
                self.assertIn('bootstrap',calls.call_args_list[5].args[0])
                self.assertTrue((root/'.build-logs/tutorials.ok').exists())


if __name__=='__main__':
    unittest.main()
