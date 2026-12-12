import unittest
from html.parser import HTMLParser
import ui
class Links(HTMLParser):
 def __init__(self): super().__init__(); self.links=[]; self.icons=0
 def handle_starttag(self,tag,attrs):
  if tag=='a': self.links.append(dict(attrs)['href'])
  if tag=='svg': self.icons+=1
class UI(unittest.TestCase):
 def test_tiles(self):
  p=Links(); p.feed(ui.tiles()); self.assertEqual(p.links,['/receipt','/issue','/stock','/stock?day=','/transfer','/inventory','/items','/analytics']); self.assertEqual(p.icons,8)
 def test_brand(self):
  self.assertIn('SKLAD 1.0',ui.brand()); self.assertIn('<svg',ui.brand())
