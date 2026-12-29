"""Host LLM: descoperă unelte MCP, apelează Ollama local și execută uneltele."""
import argparse
import asyncio
import json
import re
import sys
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import URLError,HTTPError

from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

DOSAR=Path(__file__).resolve().parent
MODEL="qwen3:4b"
OLLAMA_URL="http://127.0.0.1:11434/api/chat"
SISTEM="""Ești un asistent pentru proiectul de irigare inteligentă din Baia Mare.
Răspunzi în română, clar și scurt. Pentru cifre, stare și recomandări apelează
uneltele MCP; nu inventa valori. «Azi» și «mâine» înseamnă data simulată din
baza proiectului și ziua următoare, nu data calendaristică de azi. Prezintă
rezultatele ca simulare. Dacă utilizatorul nu dă ploaie pentru mâine, folosește
scenariu_maine cu 0 mm și explică că este un scenariu fără ploaie, nu prognoză.
La întrebări despre MAE, folosește evaluare_ai; la economie, comparatie_lunara.
Nu pretinde că acționezi o pompă fizică, nu modifica baza.
Nu confunda deficitul ET cu pragul de pornire. Nu atribui economia modelului AI.
"""

def server_params():
    return StdioServerParameters(command=sys.executable,args=[str(DOSAR/"server_mcp.py")],cwd=str(DOSAR))

def ollama(messages,tools,model):
    payload={"model":model,"messages":messages,"stream":False,"tools":tools,
             "think":False,"keep_alive":"10m","options":{"temperature":0.1,"num_ctx":2048,"num_predict":120 if tools else 200}}
    if not tools:
        # Constrângem ieșirea finală la o singură proprietate JSON, fără raționament liber.
        payload["format"]={"type":"object","properties":{"raspuns":{"type":"string","description":"Răspuns final, strict în limba română, cel mult trei propoziții, cu cifrele exacte din datele MCP."}},"required":["raspuns"],"additionalProperties":False}
        payload["messages"]=[*messages,{"role":"user","content":"Scrie direct răspunsul final în română, maximum 3 propoziții, fără analiză. Completează numai câmpul JSON raspuns. /no_think"}]
        payload["options"]["temperature"]=0
        payload["options"]["num_predict"]=240
    req=Request(OLLAMA_URL,data=json.dumps(payload,ensure_ascii=False).encode(),headers={"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=240) as r:
            raspuns=json.loads(r.read())
            msg=raspuns["message"]
            if not tools:
                try:
                    final=json.loads(msg.get("content",""))["raspuns"]
                except (KeyError,TypeError,json.JSONDecodeError) as e:
                    raise RuntimeError("Modelul nu a produs răspunsul JSON complet. Datele MCP sunt corecte; încearcă din nou.") from e
                if not isinstance(final,str) or not final.strip():
                    raise RuntimeError("Răspunsul final este gol.")
                if re.match(r"(?i)\s*(okay|first,|let'?s|the user|i need|we need|wait,)",final):
                    raise RuntimeError("Modelul a produs analiză în loc de răspuns. Încearcă din nou.")
                msg={"role":"assistant","content":final.strip()}
            return msg
    except HTTPError as e:
        error=e.read().decode(errors="replace")
        raise RuntimeError(f"Ollama HTTP {e.code}: {error[:300]}") from e
    except (URLError,TimeoutError) as e:
        raise RuntimeError("Nu răspunde Ollama. Verifică ollama serve și ollama pull qwen3:4b.") from e

def tool_data(r):
    if r.isError:
        raise RuntimeError("Unealta MCP a returnat eroare: "+str(r.content))
    structured=getattr(r,"structuredContent",None)
    if structured is not None:
        return structured
    raw="\n".join(c.text for c in r.content if getattr(c,"type",None)=="text")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw

def fallback(q):
    q=q.lower()
    if any(w in q for w in ("mae","rmse","eroare","antrenat","antrenare","validare","random forest")):
        return "evaluare_ai",{}
    if any(w in q for w in ("econom","program fix","compar","drenaj","lună","luna")):
        return "comparatie_lunara",{}
    h=re.search(r"\b([01]\d|2[0-3]):00\b",q)
    if h:
        return "citire_orara",{"ora":h.group(0)}
    if "mâine" in q or "maine" in q:
        m=re.search(r"(\d+(?:[,.]\d+)?)\s*mm",q)
        return "scenariu_maine",{"ploaie_mm":float(m.group(1).replace(",",".")) if m else 0.0}
    return "rezumat_irigare",{}

async def intreaba(intrebare,model=MODEL,llm=ollama,rapid=True):
    """Modelul decide apelurile. Verificăm schema și trecem rezultatele MCP în context."""
    trace=[]
    async with stdio_client(server_params()) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            lst=await session.list_tools()
            disponibile={t.name:t for t in lst.tools}
            schemas=[{"type":"function","function":{"name":t.name,"description":t.description or "",
                       "parameters":t.inputSchema}} for t in lst.tools]
            messages=[{"role":"system","content":SISTEM},{"role":"user","content":intrebare}]
            if rapid:
                # Rutare host: datele vin dintr-un apel MCP real, apoi un singur apel LLM.
                name,args=fallback(intrebare)
                result=tool_data(await session.call_tool(name,args))
                trace.append({"unealta":name,"argumente":args,"rezultat":result,"apel":"selectat de host (mod rapid)"})
                ctx=[{"role":"system","content":"Răspunde în română în maximum 4 propoziții, strict din datele MCP. Este o simulare, nu o prognoză de ploaie și nu o pompă fizică. Dacă nu ai date suficiente, spune asta."},
                     {"role":"user","content":"Întrebare: "+intrebare+"\nDate reale prin MCP: "+json.dumps(result,ensure_ascii=False,separators=(",",":"))}]
                reply=await asyncio.to_thread(llm,ctx,[],model)
                if reply.get("content","").strip():
                    return reply["content"],trace
                raise RuntimeError("LLM nu a generat răspuns.")
            for _ in range(1):
                reply=await asyncio.to_thread(llm,messages,schemas,model)
                messages.append(reply)
                calls=reply.get("tool_calls",[])
                if calls:
                    for call in calls:
                        fn=call.get("function",{})
                        name=fn.get("name")
                        args=fn.get("arguments") or {}
                        if isinstance(args,str): args=json.loads(args)
                        if name not in disponibile or not isinstance(args,dict):
                            raise RuntimeError("Modelul a cerut o unealtă MCP necunoscută.")
                        result=tool_data(await session.call_tool(name,args))
                        trace.append({"unealta":name,"argumente":args,"rezultat":result,"apel":"decis de LLM"})
                        messages.append({"role":"tool","tool_name":name,"content":json.dumps(result,ensure_ascii=False)})
                    # Un singur tur de tool calling; fără apeluri repetate ale aceleiași unelte.
                    messages.append({"role":"user","content":"Acum formulează răspunsul final în română în maximum patru propoziții, doar pe baza rezultatului MCP."})
                    final=await asyncio.to_thread(llm,messages,[],model)
                    if final.get("content","").strip():
                        return final["content"],trace
                    raise RuntimeError("LLM nu a generat răspuns final.")
                if trace and reply.get("content","").strip():
                    return reply["content"],trace
                # Dacă modelul mic răspunde fără tool, cerem date prin host, clar marcat.
                name,args=fallback(intrebare)
                result=tool_data(await session.call_tool(name,args))
                trace.append({"unealta":name,"argumente":args,"rezultat":result,"apel":"fallback host"})
                messages.append({"role":"user","content":"Date obținute prin MCP de host: "+json.dumps(result,ensure_ascii=False)+"\nRăspunde în română la întrebarea inițială folosind aceste date."})
                final=await asyncio.to_thread(llm,messages,[],model)
                if final.get("content","").strip():
                    return final["content"],trace
                raise RuntimeError("LLM nu a generat răspuns.")
    raise RuntimeError("Limita de apeluri MCP a fost depășită.")

async def test_mcp():
    async with stdio_client(server_params()) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            lst=await session.list_tools()
            print("SERVER MCP CONECTAT. Unelte:",[t.name for t in lst.tools])
            rez={}
            for name,args in [("rezumat_irigare",{}),("scenariu_maine",{"ploaie_mm":0}),
                              ("citire_orara",{"ora":"13:00"}),("comparatie_lunara",{}),("evaluare_ai",{})]:
                rez[name]=tool_data(await session.call_tool(name,args))
                print(f"[MCP] {name}: {json.dumps(rez[name],ensure_ascii=False)}")
            assert rez["rezumat_irigare"]["citiri_sqlite"]==72
            assert rez["scenariu_maine"]["data_tinta"]=="2026-07-02"
            assert abs(rez["scenariu_maine"]["rezerva_estimata_mm"]-9.528)<0.002
            print("OK: 5/5 unelte MCP funcționale; baza accesată doar pentru citire.")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("intrebare",nargs="?",default="Trebuie să irig mâine?")
    p.add_argument("--model",default=MODEL)
    p.add_argument("--test-mcp",action="store_true")
    p.add_argument("--auto",action="store_true",help="LLM decide unealta; mai lent pe CPU.")
    a=p.parse_args()
    if a.test_mcp:
        asyncio.run(test_mcp())
    else:
        text,trace=asyncio.run(intreaba(a.intrebare,a.model,rapid=not a.auto))
        for t in trace:
            print(f"[MCP] {t['unealta']}({json.dumps(t['argumente'],ensure_ascii=False)}) | {t['apel']}")
            print(json.dumps(t["rezultat"],ensure_ascii=False))
        print("\nRĂSPUNS LLM:\n"+text)

if __name__=="__main__":
    main()
