"""Checks Austin WebTrac for tee times matching config.json and sends ntfy alerts."""
import json, os, re, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup

BASE = "https://txaustinweb.myvscloud.com/webtrac/web/search.html"
COURSES = {"Jimmy Clay": "1", "Roy Kizer": "2", "Morris Williams": "3", "Lions Municipal": "4"}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; personal-tee-time-alerts)"}
TZ = ZoneInfo("America/Chicago")


def fmt12(t):
    return t.strftime("%I:%M %p").lstrip("0").lower()


def parse_rows(soup):
    rows = []
    for tr in soup.select("div.result-content table tbody tr"):
        for s in tr.select(".mobile-column-header"):
            s.decompose()
        tds = tr.find_all("td")
        if len(tds) < 5:
            continue
        slots = re.search(r"\d+", tds[4].get_text())
        link = tr.select_one("a.cart-button")
        rows.append({
            "course": tds[0].get_text(strip=True),
            "date": datetime.strptime(tds[1].get_text(strip=True), "%m/%d/%Y").date(),
            "time": datetime.strptime(tds[2].get_text(strip=True).lower(), "%I:%M %p").time(),
            "slots": int(slots.group()) if slots else 0,
            "link": link["href"] if link else None,
        })
    return rows


def token_of(soup):
    el = soup.find("input", {"name": "_csrf_token"})
    return el["value"] if el else ""


def fetch_day(sess, token, day, cfg, debug=False):
    results = []
    code = COURSES.get(cfg["course"], "")
    for page in range(1, 11):
        params = {
            "Action": "Start", "SubAction": "", "_csrf_token": token,
            "display": "detail", "module": "GR", "search": "yes", "page": page,
            "secondarycode": code, "begintime": fmt12(datetime.strptime(cfg["time_from"], "%H:%M")),
            "begindate": day.strftime("%m/%d/%Y"), "numberofplayers": cfg["players"],
            "numberofholes": cfg.get("holes", 18), "multiselectlist_value": "",
        }
        r = sess.get(BASE, params=params, timeout=30)
        r.raise_for_status()
        if debug and page == 1:
            open("debug.html", "w", encoding="utf8").write(r.text)
        soup = BeautifulSoup(r.text, "html.parser")
        token = token_of(soup) or token
        if "grwebsearch" not in r.text:
            raise RuntimeError("Unexpected page from WebTrac (layout changed or blocked)")
        results += parse_rows(soup)
        m = re.search(r"Showing results (\d+)-(\d+) of (\d+)", soup.get_text(" "))
        if not m or int(m.group(2)) >= int(m.group(3)):
            break
        time.sleep(1.5)
    return results, token


def notify(topic, title, body, click):
    requests.post(f"https://ntfy.sh/{topic}", data=body.encode("utf-8"),
                  headers={"Title": title, "Click": click, "Tags": "golf"}, timeout=30)


def main():
    debug = "--debug" in sys.argv
    cfg = json.load(open("config.json"))
    seen = set(json.load(open("seen.json")))
    now = datetime.now(TZ)
    t_from = datetime.strptime(cfg["time_from"], "%H:%M").time()
    t_to = datetime.strptime(cfg["time_to"], "%H:%M").time()
    wanted = {cfg["course"]} if cfg["course"] in COURSES else set(COURSES)

    sess = requests.Session()
    sess.headers.update(HEADERS)
    r = sess.get(BASE, params={"Module": "GR", "display": "detail"}, timeout=30)
    r.raise_for_status()
    token = token_of(BeautifulSoup(r.text, "html.parser"))

    current = {}
    for d in sorted(cfg["dates"]):
        day = datetime.strptime(d, "%Y-%m-%d").date()
        if day < now.date():
            continue
        rows, token = fetch_day(sess, token, day, cfg, debug)
        for x in rows:
            if (x["course"].replace(" Golf Course", "") in wanted and x["date"] == day
                    and t_from <= x["time"] <= t_to and x["slots"] >= cfg["players"]
                    and datetime.combine(day, x["time"], TZ) > now):
                current[f"{x['course']}|{x['date']}|{fmt12(x['time'])}"] = x
        time.sleep(2)

    new = [k for k in current if k not in seen]
    print(f"{len(current)} matching, {len(new)} new")
    if new:
        lines = [f"{current[k]['date']:%a %b %d} {fmt12(current[k]['time'])} - "
                 f"{current[k]['course'].replace(' Golf Course', '')} ({current[k]['slots']} open)"
                 for k in new]
        topic = os.environ.get("NTFY_TOPIC")
        if topic:
            notify(topic, f"{len(new)} tee time(s) open", "\n".join(lines), BASE + "?Module=GR&display=detail")
        else:
            print("NTFY_TOPIC not set; would send:\n" + "\n".join(lines))
    json.dump(sorted(current), open("seen.json", "w"))


if __name__ == "__main__":
    main()
