"""End-to-end checks for the compiled executable. Uses only Python stdlib and Git."""
import tarfile
import zipfile
import csv
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

exe = pathlib.Path(sys.argv.pop(1) if len(sys.argv)>1 else "./bloc").resolve()

class CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        (self.root/"src").mkdir()
        (self.root/"src"/"a.py").write_text('# header\n\nprint("#")\n')
        (self.root/"b.c").write_text('/* header */\nint b;\n')
        (self.root/"bin.c").write_bytes(b"abc\0\n")
        (self.root/"empty.js").touch()

    def cli(self, *args, stdin="", status=0):
        p = subprocess.run([exe,*args],cwd=self.root,input=stdin,capture_output=True,text=True,timeout=20)
        self.assertEqual(p.returncode,status,(args,p.stderr,p.stdout))
        return p.stdout

    def data(self,*args,**kw):
        return json.loads(self.cli("--json",*args,**kw))

    def test_filters(self):
        self.assertEqual(self.data(".")["SUM"],dict(nFiles=2,blank=1,comment=2,code=2))
        self.assertEqual(self.data("--no-recurse")["SUM"]["nFiles"],1)
        self.assertEqual(self.data("--exclude-dir=src")["SUM"]["nFiles"],1)
        self.assertEqual(self.data("--include-ext=py")["SUM"]["nFiles"],1)
        self.assertNotIn("Python",self.data("--exclude-ext=py"))
        self.assertNotIn("Python",self.data("--exclude-lang=python"))
        self.assertNotIn("Python",self.data("--include-lang=C"))
        self.assertEqual(self.data("b.c","src","src/a.py")["SUM"]["nFiles"],2)
        self.assertEqual(self.data("--only-count-files")["SUM"]["code"],0)
        self.assertEqual(self.data("--skip-leading=1,py")["SUM"]["comment"],1)
        self.assertEqual(self.data("--read-binary-files")["SUM"]["nFiles"],3)

    def test_duplicates_and_links(self):
        (self.root/"clone.py").symlink_to("src/a.py")
        (self.root/"src/loop").symlink_to("..")
        self.assertEqual(self.data("--follow-links")["SUM"]["nFiles"],2)
        self.assertEqual(self.data("--follow-links","--skip-uniqueness")["SUM"]["nFiles"],3)

    def test_duplicate_language_uses_last_recognized_path(self):
        (self.root/"src/copy.js").write_bytes((self.root/"b.c").read_bytes())
        (self.root/"z.unknown").write_bytes((self.root/"b.c").read_bytes())
        rows = self.data("--by-file")
        self.assertEqual(rows["./src/copy.js"]["language"],"JavaScript")
        self.assertNotIn("./b.c",rows)
        self.assertEqual(self.data("--skip-uniqueness")["SUM"]["nFiles"],3)

    def test_stdin(self):
        text = '#!/usr/bin/env python3\n"""\nexample\n"""\nprint(1)'
        self.assertEqual(self.data("-",stdin=text)["Python"]["comment"],3)
        self.assertEqual(self.data("--docstring-as-code","-",stdin=text)["Python"]["code"],5)
        self.assertEqual(self.data("--stdin-name=f.txt","--force-lang=Python,txt","-",stdin="# c")["Python"]["comment"],1)
        self.assertEqual(self.data("--stdin-name=f.js","--exclude-ext=js","-",stdin="x")["SUM"]["nFiles"],0)

    def test_lists(self):
        (self.root/"paths").write_text("src/a.py\nb.c\n")
        (self.root/"excluded").write_text("b.c\n")
        self.cli("--list-file=paths","--exclude-list-file=excluded","--counted=ok","--ignored=bad","--found=found","--json","--report-file=result")
        self.assertEqual((self.root/"ok").read_text(),"src/a.py\n")
        self.assertIn("b.c",(self.root/"bad").read_text())
        self.assertEqual(len((self.root/"found").read_text().splitlines()),2)
        self.assertEqual(json.loads((self.root/"result").read_text())["SUM"]["nFiles"],1)

    def test_formats(self):
        name = "x,\"'<&.js"
        (self.root/name).write_text("// abc\n1\n")
        self.assertIn("./"+name,self.data("--by-file-by-lang")["by_file"])
        xml = ET.fromstring(self.cli("--xml","--by-file","--total",name))
        self.assertEqual(xml.find("files/file").attrib["name"],name)
        self.assertEqual(xml.find("files/file").attrib["total"],"2")
        self.assertEqual(list(csv.reader(self.cli("--csv","--by-file",name).splitlines()))[1][1],name)
        self.assertIn("files;language",self.cli("--csv-delimiter=;"))
        self.assertIn("Language|files",self.cli("--md"))
        self.assertIn('"SUM":',self.cli("--yaml"))
        self.assertEqual(self.data("--total")["SUM"]["total"],7)
        self.assertEqual(self.data("--percent")["Python"]["blank_pct"],100)
        self.assertEqual(self.data("--by-percent=cmb")["Python"]["code_pct"],33.33)
        db = sqlite3.connect(":memory:")
        db.executescript(self.cli("--sql=-","--sql-project=Joe's",name))
        self.assertEqual(db.execute("select Project, File, nCode from t").fetchone(),("Joe's",name,1))

    def test_strip(self):
        self.cli("--original-dir","--strip-comments=code","--strip-code=comments","src/a.py")
        self.assertEqual((self.root/"src/a.py.code").read_text(),'print("#")\n')
        self.assertEqual((self.root/"src/a.py.comments").read_text(),'# header\n')
        self.cli("--original-dir","--strip-comments=code","src/a.py",status=1)

    def test_git_and_diff(self):
        def git(*args):
            subprocess.run(["git","-c","user.name=Test","-c","user.email=test@example.invalid",*args],cwd=self.root,check=True,capture_output=True)
        git("init","-q")
        git("add","src/a.py","b.c")
        git("commit","-qm","one")
        (self.root/"b.c").write_text("/* header */\nint B;\nint c;\n")
        git("commit","-qam","two")
        self.assertEqual(self.data("--vcs=git")["SUM"]["nFiles"],2)
        self.assertEqual(self.data("--git","HEAD~1")["SUM"]["code"],2)
        delta = self.data("--git","--diff","HEAD~1","HEAD")["SUM"]
        self.assertEqual(delta["same"]["nFiles"],1)
        self.assertEqual(delta["modified"]["code"],1)
        self.assertEqual(delta["added"]["code"],1)
        (self.root/"other.c").write_text("/* header */\nint b;\nint c;\n")
        self.assertEqual(self.data("--diff","--ignore-case","b.c","other.c")["SUM"]["same"]["nFiles"],1)

    def test_regex(self):
        self.assertEqual(self.data(r"--match-f=\.py$")["SUM"]["nFiles"],1)
        self.assertEqual(self.data("--match-d=src")["SUM"]["nFiles"],1)
        self.assertEqual(self.data("--not-match-d=src")["SUM"]["nFiles"],1)
        self.assertEqual(self.data("--include-content=print")["SUM"]["nFiles"],1)
        self.assertEqual(self.data("--exclude-content=print")["SUM"]["nFiles"],1)
        self.cli("--match-f=[",status=2)
        filtered = self.data("--ignore-regex=Python|^print","--ignore-regex=*|^int")["SUM"]
        self.assertEqual(filtered["code"],0)
        self.assertEqual(filtered["comment"],2)

    def test_archives(self):
        for path,mode in [("files.tar","w"),("files.tar.gz","w:gz")]:
            with tarfile.open(self.root/path,mode) as tf:
                tf.add(self.root/"src",arcname="src")
            self.assertEqual(self.data(path)["SUM"]["code"],1)
        with zipfile.ZipFile(self.root/"files.zip","w",zipfile.ZIP_DEFLATED) as z:
            z.write(self.root/"src/a.py","src/a.py")
            z.writestr("../outside.py","bad")
            z.writestr("data.txt","hello")
        self.assertEqual(self.data("files.zip","--include-ext=py")["SUM"]["nFiles"],1)
        self.assertFalse((self.root/"outside.py").exists())
        self.cli("files.zip","--strip-comments=tmp",status=1)
        (self.root/"bad.zip").write_text("not a zip file")
        self.cli("bad.zip",status=1)

    def test_catalog_and_scale(self):
        self.assertIn("Python",self.cli("--show-ext=py"))
        self.assertIn("Blood",self.cli("--show-lang=Blood"))
        self.assertEqual(self.data("--3","src")["Python"]["scaled"],4.2)
        self.assertIn("Docstrings: true",self.cli("--explain=Python"))
        self.assertEqual(self.data("--stdin-name=a.C","-",stdin="x")["C++"]["code"],1)
        self.assertEqual(self.data("--stdin-name=a.C","--ignore-case-ext","-",stdin="x")["C"]["code"],1)

    def test_errors(self):
        self.cli("--invalid",status=2)
        self.cli("--max-file-size=bogus",status=2)
        self.cli("--force-lang=nonexistent",status=2)
        self.cli("--diff","src",status=2)
        self.cli("missing",status=1)

if __name__ == "__main__":
    unittest.main()
