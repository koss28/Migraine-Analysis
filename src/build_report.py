"""Build the PDF report for the physician (in French).

Input:  data/migraine_weather_dataset.csv
        data/hypothesis_tests.csv (written by the notebook: p-values with Holm correction)
Output: reports/01_migraine_analysis_report.pdf (+ the .html it is printed from)

The PDF is printed with a headless Chromium browser (Edge or Chrome).
Set the BROWSER environment variable to its path if it is not found.
"""

import base64
import io
import os
import shutil
import subprocess
import tempfile
import time
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import fisher_exact  # noqa: E402
from statsmodels.stats.contingency_tables import Table2x2  # noqa: E402
from statsmodels.stats.proportion import proportion_confint  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
REPORT_NAME = "01_migraine_analysis_report"

ACCENT = "#257de0"
HIGHLIGHT = "#f47230"
MUTED = "#b8b8b8"
TEXT_2 = "#666666"

MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
             "août", "septembre", "octobre", "novembre", "décembre"]
MONTHS_FR_SHORT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.",
                   "août", "sept.", "oct.", "nov.", "déc."]


# ------------------------------------------------------------------ formatting
def num(x, digits=1):
    return f"{x:.{digits}f}".replace(".", ",")


def pct(x, digits=1):
    """0.409 -> '40,9 %'"""
    return f"{num(x * 100, digits)} %"


def pval(p):
    return "&lt; 0,001" if p < 0.001 else num(p, 3)


def month_year(ts):
    return f"{MONTHS_FR[ts.month - 1]} {ts.year}"


# ------------------------------------------------------------------ figures
def style():
    plt.rcParams.update({
        "figure.dpi": 100,
        "savefig.dpi": 200,
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#cccccc",
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": "#e8e8e8",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "axes.labelcolor": TEXT_2,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
    })


def to_base64(fig):
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode()


def monthly_figure(df, mean_rate):
    monthly = df.groupby(df["date"].dt.to_period("M"))["migraine"].mean() * 100
    # The year is shown under every January only, so labels never collide.
    labels = [f"{MONTHS_FR_SHORT[p.month - 1]}\n{p.year}" if p.month == 1
              else MONTHS_FR_SHORT[p.month - 1] for p in monthly.index]
    fig, ax = plt.subplots(figsize=(7.2, 2.1))
    ax.bar(range(len(monthly)), monthly.values, color=ACCENT, width=0.7)
    ax.axhline(mean_rate * 100, color=TEXT_2, linestyle="--", linewidth=1.2)
    ax.text(-0.4, 88, f"- - -  moyenne {num(mean_rate * 100, 0)} %",
            ha="left", color=TEXT_2, fontsize=8)
    ax.set_xticks(range(len(monthly)), labels, fontsize=7)
    ax.set_ylabel("Jours avec migraine, %")
    ax.set_ylim(0, 100)
    return to_base64(fig)


def weekday_figure(df, mean_rate):
    days = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
    rate = df.groupby("weekday")["migraine"].mean() * 100
    fig, ax = plt.subplots(figsize=(3.6, 2.4))
    ax.bar(days, rate.values, color=[MUTED] * 5 + [HIGHLIGHT] * 2, width=0.65)
    ax.axhline(mean_rate * 100, color=TEXT_2, linestyle="--", linewidth=1.2)
    ax.set_ylabel("Jours avec migraine, %")
    ax.set_ylim(0, 100)
    return to_base64(fig)


def temperature_figure(df, mean_rate):
    groups = pd.cut(df["temperature_mean"], [-float("inf"), 0, 10, 20, float("inf")],
                    labels=["≤ 0 °C", "0–10 °C", "10–20 °C", "> 20 °C"])
    stats = df.groupby(groups, observed=True)["migraine"].agg(["mean", "count"])
    labels = [f"{g}\n(n = {n})" for g, n in zip(stats.index, stats["count"])]
    fig, ax = plt.subplots(figsize=(3.6, 2.4))
    ax.bar(labels, stats["mean"] * 100, color=[HIGHLIGHT] + [MUTED] * 3, width=0.6)
    ax.axhline(mean_rate * 100, color=TEXT_2, linestyle="--", linewidth=1.2)
    ax.set_ylabel("Jours avec migraine, %")
    ax.set_ylim(0, 100)
    ax.tick_params(axis="x", labelsize=7)
    return to_base64(fig)


def calendar_figure(df):
    severity = (df["migraine"] + df["moderate"] + 2 * df["severe"]).astype(float)
    grid = (df.assign(level=severity,
                      month=df["date"].dt.to_period("M"),
                      day=df["date"].dt.day)
              .pivot(index="month", columns="day", values="level"))
    colors = ["#f2f2f2", "#a8cdf5", "#5d9ee8", "#1a5cb0"]  # none, mild, moderate, severe
    cmap = matplotlib.colors.ListedColormap(colors)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.pcolormesh(grid.to_numpy(), cmap=cmap, vmin=-0.5, vmax=3.5,
                  edgecolors="white", linewidth=1.2)
    ax.invert_yaxis()
    ax.set_yticks([i + 0.5 for i in range(len(grid))],
                  [f"{MONTHS_FR_SHORT[p.month - 1]} {p.year}" for p in grid.index], fontsize=7)
    ax.set_xticks([i + 0.5 for i in range(31)], range(1, 32), fontsize=7)
    ax.set_xlabel("Jour du mois")
    ax.grid(False)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    handles = [matplotlib.patches.Patch(color=c, label=l)
               for c, l in zip(colors[1:], ["légère", "modérée", "forte"])]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.12),
              ncol=3, frameon=False, fontsize=8)
    return to_base64(fig)


# ------------------------------------------------------------------ numbers
def compute(df, tests):
    p = tests.set_index("hypothesis")
    r = {}
    r["start"], r["end"] = df["date"].min(), df["date"].max()
    r["days"] = len(df)
    r["migraine_days"] = int(df["migraine"].sum())
    r["rate"] = df["migraine"].mean()
    r["rate_ci"] = proportion_confint(r["migraine_days"], r["days"], method="wilson")
    r["per_month"] = r["rate"] * 30.4
    r["trend_p"] = p.loc["Trend over time", "p_value"]

    m = df[df["migraine"] == 1].copy()
    r["time"] = {c: m[c].mean() for c in ["morning", "evening", "night"]}
    r["severity"] = {c: (int(m[c].sum()), m[c].mean()) for c in ["mild", "moderate", "severe"]}

    m["worse"] = m[["moderate", "severe"]].max(axis=1)
    night, other = m[m["night"] == 1], m[m["night"] == 0]
    table = [[night["worse"].sum(), (1 - night["worse"]).sum()],
             [other["worse"].sum(), (1 - other["worse"]).sum()]]
    odds = Table2x2(table)
    r["night"] = dict(
        n=len(night), worse=int(night["worse"].sum()), rate=night["worse"].mean(),
        other_n=len(other), other_worse=int(other["worse"].sum()), other_rate=other["worse"].mean(),
        odds=odds.oddsratio, ci=odds.oddsratio_confint(), p=fisher_exact(table).pvalue,
        p_holm=p.loc["Night attack -> moderate/severe", "p_holm"],
    )

    weekend = df.groupby("weekend")["migraine"].mean()
    r["weekend"] = dict(rate=weekend[1], weekday_rate=weekend[0],
                        p=p.loc["Weekend vs weekday", "p_value"],
                        p_holm=p.loc["Weekend vs weekday", "p_holm"])

    prev = df["migraine"].shift()
    r["next_day"] = dict(after_migraine=df.loc[prev == 1, "migraine"].mean(),
                         after_free=df.loc[prev == 0, "migraine"].mean(),
                         p=p.loc["Migraine today -> migraine tomorrow", "p_value"],
                         p_holm=p.loc["Migraine today -> migraine tomorrow", "p_holm"])

    frost = df["temperature_mean"] <= 0
    r["frost"] = dict(n=int(frost.sum()), rate=df.loc[frost, "migraine"].mean(),
                      other_rate=df.loc[~frost, "migraine"].mean(),
                      p=p.loc["Frost day (≤ 0 °C) vs other days", "p_value"],
                      p_holm=p.loc["Frost day (≤ 0 °C) vs other days", "p_holm"])

    r["n_tests"] = len(tests)
    r["n_significant"] = int((tests["p_holm"] < 0.05).sum())
    return r


# ------------------------------------------------------------------ html
CSS = """
@page { size: A4; margin: 16mm 16mm 16mm 16mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; color: #191919; line-height: 1.4; margin: 0; }
h1 { font-size: 18pt; margin: 0 0 2mm; }
h2 { font-size: 12.5pt; margin: 6mm 0 2mm; padding-bottom: 1mm; border-bottom: 1px solid #ddd; }
p { margin: 1.5mm 0; }
ul { margin: 1mm 0; padding-left: 5mm; }
li { margin: 0.8mm 0; }
.sub { color: #666; margin-bottom: 4mm; }
.tiles { display: flex; gap: 3mm; margin: 3mm 0; }
.tile { flex: 1; border: 1px solid #e3e3e3; border-radius: 2mm; padding: 2.5mm 3mm; }
.tile .v { font-size: 16pt; font-weight: 600; }
.tile .l { color: #666; font-size: 8.5pt; }
table { border-collapse: collapse; width: 100%; margin: 2mm 0; font-size: 9pt; }
th, td { text-align: left; padding: 1.5mm 2mm; border-bottom: 1px solid #e3e3e3; vertical-align: top; }
th { color: #666; font-weight: 600; }
td.n { text-align: right; white-space: nowrap; }
img { display: block; max-width: 100%; }
.row { display: flex; gap: 4mm; }
.row > div { flex: 1; }
.cap { color: #666; font-size: 8.5pt; margin: 1mm 0 0; }
.note { background: #f6f6f6; border-left: 3px solid #f47230; padding: 2mm 3mm; margin: 3mm 0; font-size: 9pt; }
h2 { break-after: avoid; }
table, tr, img, .row, .note, .tiles, ul, .section { break-inside: avoid; }
.small { font-size: 8.5pt; color: #666; }
"""


def build_html(r, figures):
    n = r["night"]
    w = r["weekend"]
    nd = r["next_day"]
    f = r["frost"]
    sev = r["severity"]
    ci_low, ci_high = r["rate_ci"]
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Analyse personnelle des migraines</title>
<style>{CSS}</style></head><body>

<h1>Analyse personnelle des migraines</h1>
<div class="sub">Période d'observation : {month_year(r['start'])} – {month_year(r['end'])}
({r['start']:%d/%m/%Y} – {r['end']:%d/%m/%Y}) · Rapport mis à jour le {date.today():%d/%m/%Y}</div>

<div class="tiles">
  <div class="tile"><div class="v">{r['days']}</div><div class="l">jours observés</div></div>
  <div class="tile"><div class="v">{r['migraine_days']}</div><div class="l">jours avec migraine</div></div>
  <div class="tile"><div class="v">{pct(r['rate'], 0)}</div><div class="l">des jours<br>IC 95 % {num(ci_low * 100, 0)}–{num(ci_high * 100, 0)} %</div></div>
  <div class="tile"><div class="v">≈ {num(r['per_month'], 0)}</div><div class="l">jours de migraine par mois</div></div>
</div>

<h2>Fréquence</h2>
<img src="data:image/png;base64,{figures['monthly']}" alt="Part des jours avec migraine par mois">
<p class="cap">Part des jours avec migraine, par mois.</p>
<p>La fréquence varie d'un mois à l'autre, mais <b>aucune tendance</b> à la hausse ou à la baisse
n'est observée sur l'ensemble de la période (p = {num(r['trend_p'], 2)}).</p>

<h2>Moment d'apparition et intensité</h2>
<div class="row">
<div>
<table>
<tr><th>Début de la crise</th><th class="n">% des jours de migraine</th></tr>
<tr><td>Matin</td><td class="n">{pct(r['time']['morning'])}</td></tr>
<tr><td>Journée / soir</td><td class="n">{pct(r['time']['evening'])}</td></tr>
<tr><td>Nuit</td><td class="n">{pct(r['time']['night'])}</td></tr>
</table>
<p class="small">Une crise longue peut avoir plusieurs moments notés.</p>
</div>
<div>
<table>
<tr><th>Intensité</th><th class="n">Jours</th><th class="n">%</th></tr>
<tr><td>Légère (0–3), soulagée par 25 mg de sumatriptan</td><td class="n">{sev['mild'][0]}</td><td class="n">{pct(sev['mild'][1], 0)}</td></tr>
<tr><td>Modérée (4–6)</td><td class="n">{sev['moderate'][0]}</td><td class="n">{pct(sev['moderate'][1], 0)}</td></tr>
<tr><td>Forte (7–10)</td><td class="n">{sev['severe'][0]}</td><td class="n">{pct(sev['severe'][1], 0)}</td></tr>
</table>
</div>
</div>

<div class="section"><h2>Résultats statistiquement confirmés</h2>
<p>{r['n_tests']} hypothèses ont été testées. Pour limiter les faux positifs, les p-valeurs sont corrigées
(méthode de Holm). Les {r['n_significant']} résultats ci-dessous restent significatifs après correction.</p>
<table>
<tr><th>Observation</th><th>Résultat</th><th class="n">p</th><th class="n">p corrigée</th></tr>
<tr><td><b>Les crises nocturnes sont plus intenses</b></td>
    <td>{n['worse']} crises modérées/fortes sur {n['n']} crises nocturnes ({pct(n['rate'], 0)}),
        contre {n['other_worse']} sur {n['other_n']} pour les autres crises ({pct(n['other_rate'], 1)}).
        Rapport de cotes {num(n['odds'])} (IC 95 % {num(n['ci'][0])}–{num(n['ci'][1])}).</td>
    <td class="n">{pval(n['p'])}</td><td class="n">{pval(n['p_holm'])}</td></tr>
<tr><td><b>Plus de migraines le week-end</b></td>
    <td>Migraine {pct(w['rate'])} des samedis et dimanches, contre {pct(w['weekday_rate'])} des jours de semaine.</td>
    <td class="n">{pval(w['p'])}</td><td class="n">{pval(w['p_holm'])}</td></tr>
<tr><td><b>Le lendemain d'une migraine est moins souvent un jour de migraine</b></td>
    <td>{pct(nd['after_migraine'], 0)} après un jour de migraine, contre {pct(nd['after_free'], 0)} après un jour sans migraine.
        La plupart des crises durent un seul jour.</td>
    <td class="n">{pval(nd['p'])}</td><td class="n">{pval(nd['p_holm'])}</td></tr>
</table></div>

<div class="note">La version précédente de ce rapport indiquait un rapport de cotes de 14,7 pour les crises nocturnes.
Ce chiffre était erroné (le groupe de comparaison incluait par erreur des jours sans migraine). La valeur correcte est
{num(n['odds'])}. Les autres chiffres ont aussi été recalculés avec des données météo mises à jour.</div>

<div class="row" style="margin-top:5mm">
<div><img src="data:image/png;base64,{figures['weekday']}" alt="Migraine par jour de la semaine">
<p class="cap">Part des jours avec migraine selon le jour de la semaine.</p></div>
<div><img src="data:image/png;base64,{figures['temperature']}" alt="Migraine selon la température">
<p class="cap">Part des jours avec migraine selon la température moyenne du jour.</p></div>
</div>

<h2>Facteurs météorologiques</h2>
<p><b>Froid — tendance non confirmée.</b> Les jours de gel (température moyenne ≤ 0 °C) avaient un taux de migraine
de {pct(f['rate'], 0)}, contre {pct(f['other_rate'], 0)} les autres jours (p = {num(f['p'], 3)}). L'effet persiste en tenant compte
de la saison, mais il ne repose que sur {f['n']} jours de gel et <b>n'est plus significatif après correction</b>
(p corrigée = {num(f['p_holm'], 2)}). Un hiver supplémentaire de données permettra de le confirmer ou non.</p>
<p><b>Aucune association</b> n'a été trouvée avec : la pression atmosphérique (niveau, variation sur 24 h,
chute de plus de 5 hPa le jour même ou 1–2 jours avant), le vent et les rafales, l'humidité, les précipitations,
l'ensoleillement, ni la saison. Aucun facteur météo ne distingue les crises légères des crises modérées/fortes.</p>

<div class="section"><h2>Calendrier des crises</h2>
<img src="data:image/png;base64,{figures['calendar']}" alt="Calendrier des crises"></div>

<div class="section"><h2>Limites</h2>
<ul>
<li>Données d'une seule personne sur environ 20 mois : les résultats peuvent évoluer avec plus de données.</li>
<li>Intensité auto-évaluée sur trois niveaux ; la durée des crises n'est pas notée.</li>
<li>Le sommeil, le stress, les traitements de fond, la caféine et l'alcool ne sont pas encore notés ;
l'effet du week-end pourrait, par exemple, s'expliquer par un changement de rythme de sommeil.</li>
<li>Les changements de traitement n'ont pas été datés : leur efficacité ne peut pas encore être évaluée.</li>
<li>Météo : réanalyse ERA5 (Open-Meteo) pour la région de Dole, maille d'environ 25 km.</li>
</ul></div>

<div class="section"><h2>Prochaines étapes</h2>
<ul>
<li>Noter les changements de traitement (molécule, dose, date de début) et la durée de chaque crise.</li>
<li>Ajouter les données de sommeil, de variabilité de la fréquence cardiaque et de stress (montre Garmin),
afin d'identifier les changements 24 à 72 heures avant une crise.</li>
</ul></div>
</body></html>
"""


# ------------------------------------------------------------------ pdf
def find_browser():
    candidates = [
        os.environ.get("BROWSER"),
        shutil.which("msedge"), shutil.which("chrome"), shutil.which("google-chrome"),
        shutil.which("chromium"), shutil.which("chromium-browser"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    return None


def build() -> Path:
    df = pd.read_csv(DATA_DIR / "migraine_weather_dataset.csv", parse_dates=["date"])
    tests = pd.read_csv(DATA_DIR / "hypothesis_tests.csv")

    style()
    r = compute(df, tests)
    figures = {
        "monthly": monthly_figure(df, r["rate"]),
        "weekday": weekday_figure(df, r["rate"]),
        "temperature": temperature_figure(df, r["rate"]),
        "calendar": calendar_figure(df),
    }

    REPORTS_DIR.mkdir(exist_ok=True)
    html_path = REPORTS_DIR / f"{REPORT_NAME}.html"
    pdf_path = REPORTS_DIR / f"{REPORT_NAME}.pdf"
    html_path.write_text(build_html(r, figures), encoding="utf-8")

    browser = find_browser()
    if browser is None:
        print(f"No Edge/Chrome found: open {html_path} and print it to PDF manually "
              "(or set the BROWSER environment variable).")
        return html_path

    # Print to a fresh file, then move it into place. The browser launcher can
    # return before the PDF is written, so wait for the file to appear.
    # A separate profile makes the browser start a new headless process even
    # when a normal browser window is already open.
    with tempfile.TemporaryDirectory() as tmp:
        tmp_pdf = Path(tmp) / "report.pdf"
        subprocess.run(
            [browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={Path(tmp) / 'profile'}", f"--print-to-pdf={tmp_pdf}",
             html_path.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        for _ in range(60):
            if tmp_pdf.exists() and tmp_pdf.stat().st_size > 0:
                time.sleep(1)  # let the browser finish writing
                break
            time.sleep(1)
        else:
            raise RuntimeError("The browser did not produce a PDF")
        shutil.copyfile(tmp_pdf, pdf_path)
        time.sleep(2)  # let the browser release the profile before cleanup
    print(f"Report: {pdf_path.relative_to(BASE_DIR)}")
    return pdf_path


if __name__ == "__main__":
    build()
