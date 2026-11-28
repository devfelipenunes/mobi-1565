import json, urllib.request
def get(url, cap=32*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"mobi-1565-research/0.3"}),timeout=25) as r:b=r.read(cap+1)
    if len(b)>cap:raise ValueError("size limit")
    return b
def emit(p):print(json.dumps(p,ensure_ascii=False,indent=2))

import csv,io,zipfile
from openpyxl import load_workbook
SOURCES={
"ticketing_aggregate_may_2025":"https://dadosabertos.rj.gov.br/dataset/4068a13c-d2bd-4be5-aa3e-e63c3b71429d/resource/6c55fe51-46e1-4be9-b3bd-8fce4da5fb50/download/transacoesconsolidadobe_2025_05.csv.zip",
"metro_month_line":"https://dadosabertos.rj.gov.br/dataset/cc5e8808-e613-48c7-962c-4e6a7e9c1fa4/resource/74751a4f-8baf-44bd-bc60-c704f92d54e0/download/pax-transp-por-mes-metro-dez-25.xlsx"}
def inspect_csv(b):
    z=zipfile.ZipFile(io.BytesIO(b));out=[]
    for x in z.infolist():
        if x.filename.lower().endswith(".csv") and x.file_size<=8*1024*1024:
            raw=z.read(x)
            try:s=raw.decode("utf-8-sig")
            except UnicodeDecodeError:s=raw.decode("latin-1")
            try:d=csv.Sniffer().sniff(s[:4096],delimiters=";,\t")
            except csv.Error:d=csv.excel
            rows=csv.reader(io.StringIO(s),d);header=next(rows,[])
            out.append({"columns":header,"rows":sum(1 for r in rows if any(r))})
    return out
def main():
    out={}
    for k,u in SOURCES.items():
        try:
            b=get(u,8*1024*1024)
            if k.startswith("ticket"):out[k]={"csv":inspect_csv(b)}
            else:
                w=load_workbook(io.BytesIO(b),read_only=True,data_only=True)
                out[k]={"sheets":[{"title":s.title,"rows":s.max_row,"cols":s.max_column,"first_nonempty_row":next(([str(x)[:80] if x is not None else None for x in r] for r in s.iter_rows(max_row=10,values_only=True) if any(x is not None for x in r)),[])} for s in w]};w.close()
        except Exception as e:out[k]={"error":type(e).__name__}
    emit({"sources":out,"caveat":"Aggregate files only; no transaction rows published, no real-time occupancy inference. Ticketing license unspecified."})
if __name__=="__main__":main()
