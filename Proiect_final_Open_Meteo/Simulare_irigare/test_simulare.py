import unittest
from simulare import Config,simuleaza

class TestSol(unittest.TestCase):
    def test_fara_pierderi(self):
        r=simuleaza([("t",0,0)],Config())[0]
        self.assertEqual(r["rezerva_finala_mm"],12)
        self.assertEqual(r["irigare_l"],0)

    def test_pompa(self):
        r=simuleaza([("t",0,5)],Config())[0]
        self.assertEqual(r["rezerva_inainte_pompa_mm"],7)
        self.assertEqual(r["irigare_l"],8)
        self.assertEqual(r["durata_pompa_min"],4)
        self.assertEqual(r["rezerva_finala_mm"],15)

    def test_ploaie_excesiva(self):
        r=simuleaza([("t",15,1)],Config())[0]
        self.assertEqual(r["drenaj_mm"],7)
        self.assertEqual(r["rezerva_finala_mm"],19)
        self.assertEqual(r["irigare_l"],0)

    def test_deficit(self):
        r=simuleaza([("t",0,3)],Config(initial=1))[0]
        self.assertEqual(r["deficit_mm"],2)
        self.assertEqual(r["pierdere_mm"],1)
        self.assertEqual(r["rezerva_finala_mm"],15)

    def test_suprafata(self):
        r=simuleaza([("t",0,5)],Config(suprafata=2))[0]
        self.assertEqual(r["irigare_l"],16)
        self.assertEqual(r["durata_pompa_min"],8)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            simuleaza([("t",-1,3)],Config())

if __name__=="__main__":
    unittest.main()
