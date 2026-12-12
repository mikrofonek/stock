import unittest
from decimal import InvalidOperation
import app
class Numbers(unittest.TestCase):
 def test_decimal(self): self.assertEqual(app.number('1,125'),1125)
 def test_zero(self): self.assertRaises(ValueError,app.number,'0')
 def test_negative(self): self.assertRaises(ValueError,app.number,'-1')
 def test_precision(self): self.assertRaises(ValueError,app.number,'1.0001')
 def test_money(self): self.assertEqual(app.money(1234560000),'1 234,56 Kč')
 def test_escape(self): self.assertEqual(app.esc('<b>'),'&lt;b&gt;')
