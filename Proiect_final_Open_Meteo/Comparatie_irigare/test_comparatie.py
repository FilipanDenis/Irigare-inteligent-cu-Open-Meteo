import unittest
from comparatie import *

class TestComparatie(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=evalueaza()

    def test_numar_ore(self):
        self.assertEqual(len(self.r["orar"]),2*744)
        self.assertEqual(len(self.r["zilnic"]),2*31)

    def test_inceput_identic(self):
        for metoda in ("Program fix","Adaptiv"):
            prima=next(r for r in self.r["orar"] if r["metoda"]==metoda)
            self.assertEqual(prima["rezerva_initiala_mm"],CFG.initial)

    def test_calibrare_separata(self):
        self.assertEqual(self.r["doza_mm"],5.2)
        self.assertEqual(self.r["calibrare"]["deficit_zile"],0)
        self.assertGreaterEqual(self.r["calibrare"]["rezerva_finala_mm"],CFG.initial)

    def test_fix(self):
        self.assertAlmostEqual(self.r["fix"]["apa_l"],31*5.2)
        self.assertEqual(self.r["fix"]["porniri"],31)

    def test_adaptiv(self):
        self.assertAlmostEqual(self.r["adaptiv"]["apa_l"],93.60)
        self.assertEqual(self.r["adaptiv"]["porniri"],13)
        self.assertEqual(self.r["adaptiv"]["deficit_zile"],0)
        self.assertAlmostEqual(self.r["economie_pct"],41.93548387)

    def test_drenaj_fix(self):
        rr=simuleaza([("2026-07-01T06:00",0,0)],Config(initial=19),fixa(5))[0]
        self.assertEqual(rr["drenaj_mm"],4)
        self.assertEqual(rr["rezerva_finala_mm"],20)
        self.assertEqual(rr["irigare_l"],5)

if __name__=="__main__":
    unittest.main()
