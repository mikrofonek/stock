import unittest, subprocess, sys, os, shutil, tempfile
from pathlib import Path
class Startup(unittest.TestCase):
 def test_preflight(self):
  p=subprocess.run([sys.executable,'check_startup.py'],capture_output=True,text=True); self.assertEqual(p.returncode,0,p.stdout+p.stderr)
 def test_missing_dependencies(self):
  p=subprocess.run([sys.executable,'-S','check_startup.py','--dependencies'],capture_output=True,text=True); self.assertNotEqual(p.returncode,0); self.assertIn('Kontrola spuštění selhala',p.stderr)
 def test_launcher_syntax(self):
  if not shutil.which('bash'): self.skipTest('bash unavailable')
  subprocess.run(['bash','-n','start-macos.command'],check=True)
