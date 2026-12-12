import unittest, tempfile
from pathlib import Path
import app, extensions
class InventoryRules(unittest.TestCase):
 def test_backdating(self):
  old=app.DB
  try:
   with tempfile.TemporaryDirectory() as t:
    app.DB=Path(t)/'db'; app.init()
    with app.connect() as c:
     c.execute("INSERT INTO inventories(day) VALUES('2026-01-02')")
     with self.assertRaises(ValueError): extensions.check_day(c,'2026-01-01')
     self.assertEqual(extensions.check_day(c,'2026-01-02'),'2026-01-02')
  finally: app.DB=old
