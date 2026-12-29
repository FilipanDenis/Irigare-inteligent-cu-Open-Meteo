import unittest
from datetime import timedelta
from contract_ai import AI_DIR, ZI_CUNOSCUTA, ZI_TINTA, CAMPURI, SURSA, citeste_zile, valideaza_istoric

class TestContract(unittest.TestCase):
    def setUp(self):
        rows=[r for r in citeste_zile(AI_DIR/"meteo_zilnice.json") if r["data"]<=ZI_CUNOSCUTA][-7:]
        self.p=[{"tip":"meteo_zilnic","data":r["data"].isoformat(),"sursa":SURSA,**{k:r[k] for k in CAMPURI}} for r in rows]

    def test_corect(self):
        self.assertEqual(len(valideaza_istoric(self.p)),7)

    def test_viitor(self):
        self.p[-1]["data"]=ZI_TINTA.isoformat()
        with self.assertRaises(ValueError):valideaza_istoric(self.p)

    def test_lipsa(self):
        with self.assertRaises(ValueError):valideaza_istoric(self.p[:-1])

    def test_invalid(self):
        self.p[-1][CAMPURI[-1]]=float("nan")
        with self.assertRaises(ValueError):valideaza_istoric(self.p)

if __name__=="__main__":
    unittest.main()
