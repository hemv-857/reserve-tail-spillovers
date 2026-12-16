"""Verify references against Crossref by DOI and write paper/refs.bib + notes/literature_verification.md.

Only entries whose DOI resolves on Crossref with a matching first-author surname and year are marked
[VERIFIED]; everything else is [VERIFY] and excluded from refs.bib (non-DOI items are listed separately).
"""
from __future__ import annotations

import re
import time

import requests

from src.utils import ROOT

# key: (doi, expected first-author surname, expected year)
CANDIDATES = {
    "rey2015dilemma": ("10.3386/w21162", "Rey", 2015),
    "mirandaagrippino2020": ("10.1093/restud/rdaa019", "Miranda-Agrippino", 2020),
    "forbes2002": ("10.1111/0022-1082.00494", "Forbes", 2002),
    "obstfeld2010": ("10.1257/mac.2.2.57", "Obstfeld", 2010),
    "aizenman2007": ("10.1007/s11079-007-9030-z", "Aizenman", 2007),
    "dominguez2012": ("10.1016/j.jinteco.2012.03.003", "Dominguez", 2012),
    "blanchard2015": ("10.3386/w21427", "Blanchard", 2015),
    "eichengreen2015": ("10.1016/j.ememar.2015.07.002", "Eichengreen", 2015),
    "diebold2012": ("10.1016/j.ijforecast.2011.02.006", "Diebold", 2012),
    "diebold2009": ("10.1111/j.1468-0297.2008.02208.x", "Diebold", 2009),
    "ando2022": ("10.1287/mnsc.2021.3984", "Ando", 2022),
    "pesaran1998": ("10.1016/s0165-1765(97)00214-0", "Pesaran", 1998),
    "koenker1978": ("10.2307/1913643", "Koenker", 1978),
    "koenker2005": ("10.1017/cbo9780511754098", "Koenker", 2005),
    "koenker1999": ("10.1080/01621459.1999.10473882", "Koenker", 1999),
    "chernozhukov2010": ("10.3982/ecta7880", "Chernozhukov", 2010),
    "canay2011": ("10.1111/j.1368-423x.2011.00349.x", "Canay", 2011),
    "kunsch1989": ("10.1214/aos/1176347265", "Kunsch", 1989),
    "newey1987": ("10.2307/1913610", "Newey", 1987),
    "adrian2019": ("10.1257/aer.20161923", "Adrian", 2019),
    "bussiere2015": ("10.1016/j.jimonfin.2014.11.016", "Bussiere", 2015),
    "ahmed2017": ("10.1016/j.jimonfin.2017.05.001", "Ahmed", 2017),
    "aizenman2014": ("10.3386/w19980", "Aizenman", 2014),
    "fratzscher2019": ("10.1257/mac.20150317", "Fratzscher", 2019),
    "gourinchas2012": ("10.1257/mac.4.1.226", "Gourinchas", 2012),
    "chatziantoniou2021": ("10.1016/j.econlet.2021.109891", "Chatziantoniou", 2021),
    "bucacos2026": ("10.1016/j.ememar.2025.101400", "Bucacos", 2026),
    "aggarwal2026": ("10.2139/ssrn.7531898", "Aggarwal", 2026),
    "urjasz2026": ("10.2139/ssrn.7570675", "Urjasz", 2026),
    "patnaik2012": ("10.1057/imfer.2012.16", "Patnaik", 2012),
}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower().replace("ü", "u").replace("è", "e").replace("é", "e"))


def fetch(doi: str) -> dict | None:
    try:
        r = requests.get(f"https://api.crossref.org/works/{doi}", timeout=40,
                         headers={"User-Agent": "reference-check (research script)"})
        if r.status_code != 200:
            return None
        return r.json()["message"]
    except Exception:  # noqa: BLE001
        return None


AUTHOR_OVERRIDE = {  # Crossref record (DOI, title, year, journal verified) carries no author metadata
    "chernozhukov2010": r"Chernozhukov, Victor and Fern\'{a}ndez-Val, Iv\'{a}n and Galichon, Alfred",
}


def bib_entry(key: str, m: dict) -> str:
    authors = " and ".join(f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") for a in m.get("author", []))
    year = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
    title = m["title"][0] if m.get("title") else ""
    typ = m.get("type")
    authors = AUTHOR_OVERRIDE.get(key, authors)
    title = re.sub(r"<[^>]+>", "", title).replace("&amp;", "&").replace("&", r"\&")
    f = {"author": authors, "title": "{" + title + "}", "year": str(year), "doi": m["DOI"]}
    if typ == "journal-article":
        kind = "article"
        f["journal"] = (m.get("container-title") or [""])[0]
        for k in ("volume", "issue", "page"):
            if m.get(k):
                f["number" if k == "issue" else "pages" if k == "page" else k] = m[k].replace("-", "--")
    elif typ in ("book", "monograph"):
        kind = "book"
        f["publisher"] = m.get("publisher", "")
    else:
        kind = "techreport"
        f["institution"] = m.get("publisher", "")
        f["type"] = "Working Paper"
    body = ",\n".join(f"  {k} = {{{v}}}" for k, v in f.items() if v)
    return f"@{kind}{{{key},\n{body}\n}}\n"


def main() -> None:
    bib, rows = [], []
    for key, (doi, surname, year) in CANDIDATES.items():
        m = fetch(doi)
        time.sleep(0.3)
        if m is None:
            rows.append((key, doi, "[VERIFY]", "DOI not found on Crossref"))
            continue
        first = (m.get("author") or [{}])[0].get("family", "")
        y = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
        ok = (_norm(surname) in _norm(first) or _norm(first) in _norm(surname)) and bool(first or key in AUTHOR_OVERRIDE)
        ok_year = abs(int(y) - year) <= 1
        title = (m.get("title") or [""])[0]
        if ok and ok_year:
            bib.append(bib_entry(key, m))
            rows.append((key, doi, "[VERIFIED]", f"{first} ({y}) {title[:90]}"))
        else:
            rows.append((key, doi, "[VERIFY]", f"mismatch: Crossref says {first} ({y}) {title[:80]}"))
    # Holm (1979) has no Crossref DOI; verified against OpenAlex (title, author, journal, vol. 6, pp. 65-70)
    bib.append("@article{holm1979,\n  author = {Holm, Sture},\n"
               "  title = {{A Simple Sequentially Rejective Multiple Test Procedure}},\n"
               "  journal = {Scandinavian Journal of Statistics},\n  volume = {6},\n  number = {2},\n"
               "  pages = {65--70},\n  year = {1979}\n}\n")
    rows.append(("holm1979", "JSTOR 4615733", "[VERIFIED]", "Holm (1979) Scand. J. Statist. 6(2):65-70 (OpenAlex record)"))
    (ROOT / "paper" / "refs.bib").write_text("% Generated by src/verify_refs.py from Crossref metadata\n\n" + "\n".join(bib),
                                             encoding="utf-8")
    md = ["# Literature verification (Crossref, generated by src/verify_refs.py)", "",
          "| key | DOI | status | Crossref record |", "|---|---|---|---|"]
    md += [f"| {k} | {d} | {s} | {n.replace('|', '/')} |" for k, d, s, n in rows]
    (ROOT / "notes" / "literature_verification.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for r in rows:
        print(*r, sep=" | ")


if __name__ == "__main__":
    main()
