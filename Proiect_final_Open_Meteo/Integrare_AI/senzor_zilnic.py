"""Al patrulea senzor virtual trimite numai istoricul cunoscut de șapte zile."""
import json
import socket
from date import IP,PORT_SENZORI,SURSA
from contract_ai import AI_DIR, ZI_CUNOSCUTA, citeste_zile, CAMPURI

zile = citeste_zile(AI_DIR/"meteo_zilnice.json")
istoric=[r for r in zile if r["data"]<=ZI_CUNOSCUTA][-7:]
if len(istoric)!=7 or istoric[-1]["data"]!=ZI_CUNOSCUTA:
    raise SystemExit("Arhivă incompletă.")
with socket.create_connection((IP,PORT_SENZORI),timeout=10) as conexiune:
    for r in istoric:
        p={"tip":"meteo_zilnic","data":r["data"].isoformat(),"sursa":SURSA,**{k:r[k] for k in CAMPURI}}
        conexiune.sendall((json.dumps(p)+"\n").encode())
        print(f"[SENZOR-ZILNIC] {p['data']} | ET0 = {r[CAMPURI[-1]]:.2f} mm/zi",flush=True)
