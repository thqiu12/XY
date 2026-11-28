#!/usr/bin/env python3
"""Builds en/jobs/*.html from jobs/*.html. Run from anywhere: python3 scripts/build_en_jobs.py

The Japanese page is the source: every table row is translated through the tables below, and an
unknown label or value stops the build, so a changed posting can never keep a stale translation.
Also sets hreflang and the language switch on jobs/*.html, and the links in en/recruit.html.
Safe to run again. Run it after the Japanese job pages are regenerated.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://xy-cloud.org/"

LABELS = {
    "学校": "School", "運営法人": "Operated by", "勤務地": "Location", "勤務先": "Workplace",
    "業務内容": "Work", "勤務時間": "Hours", "待遇": "Pay", "賞与・昇給": "Bonus and raises",
    "福利厚生": "Benefits", "着任時期": "Start date", "必要人員": "Openings",
    "募集要件": "Requirements", "その他": "Other",
}
VALUES = {
    "神奈川柔整鍼灸専門学校": "Kanagawa Jusei Shinkyu Senmon Gakko",
    "学校法人平井学園": "Hirai Gakuen (educational corporation)",
    "株式会社SGG外語学院": "SGG Gaigo Gakuin",
    "相模原市南区": "Minami-ku, Sagamihara, Kanagawa",
    "杉並区高円寺": "Koenji, Suginami-ku, Tokyo",
    "杉並区高円寺南": "Koenji-minami, Suginami-ku, Tokyo",
    "大学・大学院進学受験対策講座の講師": "Teach university and graduate-school entrance exam preparation courses",
    "講座の時間のみ、カリキュラムによる": "Course hours only, according to the curriculum",
    "応相談": "To be discussed",
    "即日": "Immediate",
    "大学院修了以上": "Completed graduate school or above",
    "経験者優遇": "Experience preferred",
    "経験者優遇、個別指導の場合あり": "Experience preferred; may include one-to-one tutoring",
    "SGG外語学院社員の労務管理<br>SGG外語学院の経理": "Labor management for SGG Gaigo Gakuin employees<br>Accounting for SGG Gaigo Gakuin",
    "グループ内（全法人）の総務": "General affairs for all corporations in the group",
    "9:00〜18:00、月曜〜金曜": "9:00–18:00, Monday to Friday",
    "賞与、昇給あり": "Bonuses and pay raises",
    "社保完備": "Full social insurance coverage",
    "高卒以上": "High school graduate or above",
    "経理・労務経験者優遇": "Accounting or labor management experience preferred",
    "総務経験者優遇": "General affairs experience preferred",
}
TITLES = {
    "非常勤 理系科目（数学、物理、生物）講師": "Part-time science instructor (math, physics, biology)",
    "労務・経理": "Labor & accounting",
    "総務": "General affairs",
}
KINDS = {"中途採用": "Experienced hire", "新卒採用": "New graduate"}


def stop(msg):
    sys.exit(f"build_en_jobs: {msg}")


def yen(man):
    return f"{round(float(man) * 10000):,}"


def pay(v):
    for pat, out in (
        (r"時給 ([\d,]+)円", lambda m: f"¥{m[1]} an hour"),
        (r"月給 ([\d.]+)万円以上", lambda m: f"From ¥{yen(m[1])} a month"),
        (r"月収 ([\d.]+)万円以上", lambda m: f"Monthly earnings from ¥{yen(m[1])}"),
    ):
        if m := re.fullmatch(pat, v):
            return out(m)


def value(slug, label, v):
    en = VALUES.get(v) or (pay(v) if label == "待遇" else None)
    if not en and label == "必要人員" and (m := re.fullmatch(r"(\d+)名", v)):
        en = m[1]
    return en or stop(f"{slug}: no translation for {label} = {v!r}")


def deeper(s):
    """en/recruit.html -> en/jobs/: one more ../ on relative links."""
    return re.sub(r'((?:href|src)=")(?!https?:|/|#|mailto:|tel:|data:)([^"]+)"', r'\1../\2"', s)


def set_meta(head, key, val):
    head, n = re.subn(rf'(<meta (?:name|property)="{key}" content=")[^"]*', lambda m: m[1] + html.escape(val), head, count=1)
    return head if n else stop(f"en/recruit.html: meta {key} not found")


def hreflang(slug):
    ja, en = f"{SITE}jobs/{slug}.html", f"{SITE}en/jobs/{slug}.html"
    return "".join(f'\n<link rel="alternate" hreflang="{k}" href="{u}">' for k, u in (("ja", ja), ("en", en), ("x-default", ja)))


def drop_hreflang(s):
    return re.sub(r'\n<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", s)


def patch_ja(path, s):
    s = drop_hreflang(s)
    s = re.sub(r'<link rel="canonical"[^>]*>', lambda m: m[0] + hreflang(path.stem), s, count=1)
    s = re.sub(r'<a href="\.\./en/[^"]*" hreflang="en" lang="en">EN</a>',
               f'<a href="../en/jobs/{path.name}" hreflang="en" lang="en">EN</a>', s, count=1)
    path.write_text(s, encoding="utf-8")


def build(path, shell):
    slug, s = path.stem, path.read_text(encoding="utf-8")
    h1 = html.unescape(re.search(r"<h1>(.*?)</h1>", s)[1])
    title = TITLES.get(h1) or stop(f"{slug}: no translation for title {h1!r}")
    kind_ja = re.search(r"<h1>.*?</h1>\s*<p>.*?｜([^<]+)</p>", s, re.S)[1]
    kind = KINDS.get(kind_ja) or stop(f"{slug}: no translation for {kind_ja!r}")
    rows_ja = re.findall(r"<tr><th>(.*?)</th><td>(.*?)</td></tr>", s)
    rows = [(LABELS.get(k) or stop(f"{slug}: no translation for label {k!r}"), value(slug, k, v)) for k, v in rows_ja]
    d = dict(rows)
    place = d.get("School") or f"Head office ({d['Operated by']})"
    wage = d["Pay"]
    full = f"{title}, {place}"
    if "School" in d:
        full += f" ({wage})"
    page_title = f"{full} | Careers | XY Group"
    desc = f"Job posting: {title} ({kind.lower()}) at {place}. Location: {d['Location']}. Pay: {wage}."
    url = f"{SITE}en/jobs/{slug}.html"

    head, rest = shell.split("<main>", 1)
    tail = rest.split("</main>", 1)[1]
    head, tail = deeper(head), deeper(tail)
    head = re.sub(r"<title>.*?</title>", lambda m: f"<title>{html.escape(page_title)}</title>", head, count=1)
    for key, val in (("description", desc), ("og:title", page_title), ("og:description", desc), ("og:url", url)):
        head = set_meta(head, key, val)
    head = drop_hreflang(head)
    head = re.sub(r'<link rel="canonical"[^>]*>', lambda m: f'<link rel="canonical" href="{url}">' + hreflang(slug), head, count=1)
    # JobPosting stays on the Japanese page only, so one opening is not listed twice in job search
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "en/"},
            {"@type": "ListItem", "position": 2, "name": "Careers", "item": SITE + "en/recruit.html"},
            {"@type": "ListItem", "position": 3, "name": title}]},
        {"@type": "WebPage", "name": page_title, "url": url, "inLanguage": "en"}]}
    head = re.sub(r'<script type="application/ld\+json">.*?</script>',
                  lambda m: '<script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, indent=1) + "\n</script>",
                  head, count=1, flags=re.S)
    head = re.sub(r'<a href="[^"]*" hreflang="ja" lang="ja">JA</a>',
                  f'<a href="../../jobs/{slug}.html" hreflang="ja" lang="ja">JA</a>', head, count=1)
    tail = re.sub(r'<a class="float-cta"[^>]*>.*?</a>',
                  f'<a class="float-cta" href="../../entry.html?job={slug}" hreflang="ja" aria-label="Apply for this job"><i class="ph-fill ph-paper-plane-tilt"></i>Apply</a>',
                  tail, count=1)
    t = html.escape(title)
    apply_btn = f'<a class="btn btn--primary" href="../../entry.html?job={slug}" hreflang="ja"><i class="ph ph-paper-plane-tilt"></i>Apply for this job</a>'
    sub = f"{place} (operated by {d['Operated by'].split(' (')[0]}), {wage}" if "School" in d else place
    table = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
    main = f"""<main>
  <section class="page-hero">
    <div class="wrap">
      <div class="crumb"><a href="../index.html">Home</a> / <a href="../recruit.html">Careers</a> / {t}</div>
      <h1>{t}</h1>
      <p>{html.escape(sub)} | {kind}</p>
    </div>
  </section>
  <section class="section">
    <div class="wrap">
      <div class="job-actions">{apply_btn}</div>
      <p>The application form and résumé are in Japanese. This page is an English translation of the <a href="../../jobs/{slug}.html" hreflang="ja">Japanese job posting</a>.</p>
      <div class="section-head" style="margin-top:28px"><span class="eyebrow">Job details</span></div>
      <div class="job-table-wrap"><table class="profile-table job-table">{table}</table></div>
      <div class="job-actions">{apply_btn}<a class="btn btn--ghost" href="../recruit.html#jobs">See other openings</a></div>
    </div>
  </section>
</main>"""
    return s, head + main + tail


if __name__ == "__main__":
    recruit = ROOT / "en" / "recruit.html"
    shell = recruit.read_text(encoding="utf-8")
    pages = {p: build(p, shell) for p in sorted((ROOT / "jobs").glob("*.html"))}  # all or nothing
    out = ROOT / "en" / "jobs"
    out.mkdir(exist_ok=True)
    for p, (ja, en) in pages.items():
        (out / p.name).write_text(en, encoding="utf-8")
        patch_ja(p, ja)
    for old in out.glob("*.html"):
        if not (ROOT / "jobs" / old.name).exists():
            old.unlink()
    recruit.write_text(re.sub(r'href="\.\./jobs/([\w-]+\.html)"', r'href="jobs/\1"', shell), encoding="utf-8")
    print(f"{len(pages)} page(s) written to en/jobs/")
