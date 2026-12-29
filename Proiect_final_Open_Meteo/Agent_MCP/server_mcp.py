"""Server MCP numai pentru citire: datele proiectului de irigare."""
from contextlib import closing
from pathlib import Path
import math
import sqlite3
import sys
import json
from mcp.server.fastmcp import FastMCP

DOSAR=Path(__file__).resolve().parent
PROIECT=DOSAR.parent
sys.path.insert(0,str(PROIECT/"Simulare_irigare"))
from simulare import Config, citeste_meteo, simuleaza

mcp=FastMCP("Irigare inteligentă")

def deschide(cale):
    if not cale.is_file():
        raise FileNotFoundError("Nu există baza. Rulează demo_ai.py în Integrare_AI.")
    return sqlite3.connect(f"{cale.resolve().as_uri()}?mode=ro",uri=True)

def baza():
    root=PROIECT/"Integrare_AI"
    baza_rel=(root/"rulari"/"ultima.txt")
    if not baza_rel.is_file():
        raise FileNotFoundError("Rulează demo_ai.py în Integrare_AI.")
    db=(root/baza_rel.read_text(encoding="utf-8").strip()).resolve()
    if not db.is_relative_to((root/"rulari").resolve()):
        raise ValueError("Cale invalidă.")
    return db

def stare():
    db=baza()
    with closing(deschide(db)) as con:
        con.row_factory=sqlite3.Row
        p=dict(con.execute("SELECT * FROM predictii").fetchone())
        n=con.execute("SELECT COUNT(*) FROM citiri").fetchone()[0]
        z=con.execute("SELECT COUNT(*) FROM istoric_zilnic").fetchone()[0]
    cfg=Config()
    rows=simuleaza(citeste_meteo(db),cfg)
    return p,n,z,cfg,rows

@mcp.tool()
def rezumat_irigare() -> dict:
    """Returnează data reluată, starea solului, ploaia, ET0, activările pompei și predicția AI salvată în SQLite."""
    p,n,z,cfg,rows=stare()
    return {
        "data_simulata":p["data_cunoscuta"], "sursa":"Open-Meteo / SQLite",
        "citiri_sqlite":n,"zile_istoric_edge":z,"model_edge":p["model"],
        "suprafata_m2":cfg.suprafata,"prag_mm":cfg.prag,"tinta_mm":cfg.tinta,
        "ploaie_mm":round(sum(r["ploaie_mm"] for r in rows),3),
        "et0_azi_mm":round(sum(r["et0_mm"] for r in rows),3),
        "apa_administrata_l":round(sum(r["irigare_l"] for r in rows),3),
        "rezerva_finala_mm":round(rows[-1]["rezerva_finala_mm"],3),
        "porniri_pompa":[{"ora":r["timestamp"][11:16],"litri":round(r["irigare_l"],3),
                           "durata_min":round(r["durata_pompa_min"],3)} for r in rows if r["irigare_l"]>0],
        "data_tinta_ai":p["data_tinta"],"et0_ai_mm_zi":round(p["et0_ai"],3),
        "et0_regula_mm_zi":round(p["et0_regula"],3),
        "limitare":"Date istorice reluate; solul și pompa sunt simulate, nu există o pompă fizică."
    }

@mcp.tool()
def scenariu_maine(ploaie_mm: float=0.0) -> dict:
    """Calculează scenariul orientativ pentru ziua următoare folosind ET0 prezis de AI. ploaie_mm este o ipoteză introdusă de utilizator, nu prognoză de ploaie."""
    if not math.isfinite(ploaie_mm) or not 0<=ploaie_mm<=300:
        raise ValueError("Precipitațiile ipotetice trebuie să fie între 0 și 300 mm.")
    p,n,z,cfg,rows=stare(); final=rows[-1]["rezerva_finala_mm"]
    et=float(p["et0_ai"])*cfg.kc
    disponibil=min(cfg.capacitate,final+ploaie_mm)
    rez=max(0.0,disponibil-et)
    doza=cfg.tinta-rez if rez<=cfg.prag else 0
    return {"data_tinta":p["data_tinta"],"rezerva_initiala_mm":round(final,3),
            "et0_prezis_mm":round(et,3),"ploaie_ipotetica_mm":ploaie_mm,
            "prag_mm":cfg.prag,"rezerva_estimata_mm":round(rez,3),
            "recomandare":"Verifică necesitatea udării" if doza else "Nu este necesară udarea anticipată în acest scenariu; monitorizarea continuă.",
            "apa_orientativa_l":round(doza*cfg.suprafata,3),
            "limitare":"Bilanț zilnic simplificat, nu știm când plouă. Nu este prognoză de precipitații; nu comandă echipamente."}

@mcp.tool()
def citire_orara(ora: str) -> dict:
    """Citește valorile temperaturii, ploii și ET0 din SQLite pentru o oră (format HH:00, de ex. 13:00)."""
    if len(ora)!=5 or ora[2:]!=":00" or not ora[:2].isdigit() or int(ora[:2])>23:
        raise ValueError("Ora trebuie să fie între 00:00 și 23:00.")
    with closing(deschide(baza())) as con:
        con.row_factory=sqlite3.Row
        rs=[dict(r) for r in con.execute("SELECT timestamp,senzor,valoare,unitate,stare,sursa FROM citiri WHERE substr(timestamp,12,5)=? ORDER BY senzor",(ora,))]
    if not rs:
        raise ValueError("Nu există citiri pentru ora cerută.")
    return {"ora":ora,"citiri":rs}

@mcp.tool()
def comparatie_lunara() -> dict:
    """Returnează comparația retrospectivă pe luna iulie între programul fix și adaptiv, inclusiv apă, drenaj, deficit ET și zile sub prag."""
    sys.path.insert(0,str(PROIECT/"Comparatie_irigare"))
    from comparatie import evalueaza
    r=evalueaza()
    rez={}
    for k in ("fix","adaptiv"):
        rez[k]={a:round(v,3) if isinstance(v,float) else v for a,v in r[k].items()}
    return {"perioada":"2026-07-01—2026-07-31","doza_fixa_mm_zi":r["doza_mm"],
            **rez,"economie_pct":round(r["economie_pct"],2),
            "diferenta_deficit_pp":round(r["diferenta_deficit_pp"],2),"ipoteza_sustinuta":bool(r["ipoteza"]),
            "limitare":"Simulare retrospective, independentă de modelul AI; nu măsurători ale unui sol real."}

@mcp.tool()
def evaluare_ai() -> dict:
    """Citește rezultatele antrenării și evaluării Random Forest exportate din Colab, inclusiv MAE și RMSE."""
    m=json.loads((PROIECT/"AI_ET0"/"metrici.json").read_text(encoding="utf-8"))
    return {"model":m["model"],"antrenare":m["n_train"],"validare":m["n_validation"],"test":m["n_test"],
            "mae_ai_mm_zi":round(m["test_ai"]["mae"],4),
            "mae_regula_mm_zi":round(m["test_baseline"]["mae"],4),
            "rmse_ai_mm_zi":round(m["test_ai"]["rmse"],4),
            "rmse_regula_mm_zi":round(m["test_baseline"]["rmse"],4),
            "imbunatatire_mae_pct":round(m["imbunatatire_mae_pct"],2),
            "limitare":"Ținta este ET0 Open-Meteo zilnică. Modelul nu câștigă în fiecare zi."}

if __name__=="__main__":
    mcp.run(transport="stdio")
