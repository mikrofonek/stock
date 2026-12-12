import io
import unittest
from pypdf import PdfReader
import reports


class Reports(unittest.TestCase):
    def test_a4_pagination_and_complete_czech_text(self):
        raw=reports.build('P-2025-00001',['Materiál','Množství','Hodnota'],[(f'Řemen čerpadla žluťoučký kůň {i}',str(i),'100,00 Kč') for i in range(200)])
        reader=PdfReader(io.BytesIO(raw))
        self.assertGreater(len(reader.pages),1)
        text='\n'.join(page.extract_text() for page in reader.pages)
        self.assertIn('kůň 199',' '.join(text.split()))
        self.assertEqual(text.count('Řemen čerpadla'),200)
        for page in reader.pages:
            self.assertAlmostEqual(float(page.mediabox.width),595.276,places=2)
            self.assertAlmostEqual(float(page.mediabox.height),841.89,places=2)
            self.assertIn('SKLAD 1.0',page.extract_text())
            self.assertIn('Materiál',page.extract_text())
