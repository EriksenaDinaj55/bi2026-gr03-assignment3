from pathlib import Path
from rdflib import Graph

# Automatically pick the newest provenance run folder that has 01_dataIngestion.trace.ttl
runs = sorted(
    (p for p in Path("provenance").iterdir() if p.is_dir() and (p / "01_dataIngestion.trace.ttl").exists()),
    key=lambda p: p.stat().st_mtime,
    reverse=True,
)
latest = runs[0]
trace_file = latest / "01_dataIngestion.trace.ttl"

g = Graph()
g.parse(trace_file)

query = """
PREFIX cr:   <http://mlcommons.org/croissant/>
PREFIX dqv:  <http://www.w3.org/ns/dqv#>
PREFIX sc:   <https://schema.org/>

SELECT ?col ?metric ?val WHERE {
  ?field a cr:Field ;
         sc:name ?col .
  ?m a dqv:QualityMeasurement ;
     dqv:computedOn ?field ;
     dqv:isMeasurementOf ?metric ;
     dqv:value ?val .
}
ORDER BY ?col ?metric
"""

stats = {}
for row in g.query(query):
    col = str(row.col)
    metric = str(row.metric).split("#")[-1]
    stats.setdefault(col, {})[metric] = str(row.val)

def fmt(v):
    if v is None:
        return "--"
    try:
        num = float(v)
        return f"{int(num):,}" if num.is_integer() else f"{num:,.2f}"
    except ValueError:
        return v

lines = [
    r"\begin{table*}[t]",
    r"\centering",
    rf"\caption{{Automated DQV data profile queried via SPARQL from provenance run \texttt{{{latest.name}}}.}}",
    r"\label{tab:dqv_auto}",
    r"\footnotesize",
    r"\begin{tabular}{lrrrrr}",
    r"\toprule",
    r"\textbf{Column} & \textbf{Missing} & \textbf{Min} & \textbf{Median} & \textbf{Mean} & \textbf{Max} \\",
    r"\midrule",
]

for col in sorted(stats):
    s = stats[col]
    safe_col = col.replace("_", r"\_")
    lines.append(
        f"\\texttt{{{safe_col}}} & {fmt(s.get('missingValues'))} & "
        f"{fmt(s.get('minimum'))} & {fmt(s.get('median'))} & "
        f"{fmt(s.get('mean'))} & {fmt(s.get('maximum'))} \\\\"
    )

lines += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]

Path("tab_dqv_auto.tex").write_text("\n".join(lines), encoding="utf-8")
print(f"Success! Created tab_dqv_auto.tex from run {latest.name} ({len(stats)} columns).")
