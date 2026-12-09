"""«ВЕРХ США» — предрегистрация 09.12.2026 (отчёт reports/2026-12-09-data-review.md).

Находка ревизии 09.12 на 3 990 рынках (27.08–08.12): в городах США корзина СРАЗУ НАД
лидером систематически переоценена. За 24 ч до конца локальных суток (местная полночь
начала дня рынка) она стоит по bid в среднем 20,9¢, а выигрывает 17,0 % (n=717);
в остальном мире — 21,5¢ и 21,4 % (n=2008, перекоса нет). Механизм: Polymarket
резолвит США по максимуму ЧАСОВЫХ отсчётов станции, а прогнозы (NWS/NBM) и Kalshi целят
в истинный суточный максимум, который выше на 1–2 °F — рынок тянет вверх.

Правило (заморожено, не подкручивать без владельца):
  • рынки: 11 городов США; один взгляд на рынок — первый тик цикла в 00:00–01:00 местного
    времени дня рынка (T−24 ч);
  • лидер = корзина с наибольшей серединой (bid+ask)/2 по стакану CLOB; цель = соседняя
    корзина ВЫШЕ; условие: лучший bid цели 5…60¢;
  • действие: купить NO цели (= продать YES в её bid) на $50, маркет-ордер по реальным
    bid-уровням CLOB через 5 с, не хуже bid−5¢; держать до резолва;
  • стоп-критерий: после 150 сделок результат в $ ≤ 0 — остановить и доложить;
    раньше — при просадке симуляции > $300.
Бэктест (bid Gamma, без стакана): +3,9¢/шт, ROI +4,9 %/сд, t=2,8, плюс во всех четырёх
месяцах; на соседних часах входа (T−30, T−18) эффект +2,2¢ — честное ожидание ROI ≈ +3 %.
Это гипотеза, а не доказанный заработок: проверка — эта симуляция.

Запуск: python upside.py --scan | --resolve | --stats [--tg файл] | --dry <город>
"""
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import station_edge as se

ROOT = Path(__file__).parent
JOURNAL = ROOT / "upside" / "journal.jsonl"
CITIES = {
    "atlanta": "America/New_York", "miami": "America/New_York", "nyc": "America/New_York",
    "chicago": "America/Chicago", "austin": "America/Chicago", "houston": "America/Chicago", "dallas": "America/Chicago",
    "denver": "America/Denver",
    "los-angeles": "America/Los_Angeles", "san-francisco": "America/Los_Angeles", "seattle": "America/Los_Angeles",
}
BID_MIN, BID_MAX = 5.0, 60.0   # ¢, лучший bid цели
STAKE = 50.0                   # $ на сделку
SLIP = 5.0                     # ¢: продаём YES не ниже bid−5 (NO не дороже 100−bid+5)
LATENCY = 5                    # с между сигналом и «ордером»
WINDOW_H = 1.0                 # часов после местной полуночи
BANKROLL = 1000.0
STOP_TRADES, STOP_DD = 150, 300.0


def load():
    out = []
    if JOURNAL.exists():
        for line in open(JOURNAL, encoding="utf-8"):
            try: out.append(json.loads(line))
            except Exception: pass
    return out


def append(rows):
    if not rows: return
    JOURNAL.parent.mkdir(exist_ok=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")


def book_bids(token_id):
    """bid-уровни YES по убыванию цены: [(цена ¢, размер шт.)] или None"""
    try: bk = se._get(f"{se.CLOB_API}/book?token_id={token_id}")
    except Exception as ex:  # noqa: BLE001
        print(f"WARN upside book: {ex}", file=sys.stderr); return None
    return sorted(((round(float(a["price"]) * 100, 2), float(a["size"])) for a in bk.get("bids", [])), key=lambda x: -x[0])


def fill_no(bids, stake, floor):
    """покупка NO на stake $: идём по bid-уровням YES сверху вниз, пока цена ≥ floor; цена NO = 100 − bid"""
    shares = cost = 0.0; used = []
    for p, sz in bids or []:
        if p < floor or cost >= stake - 1e-9: break
        no = (100 - p) / 100
        take = min(sz, (stake - cost) / no)
        if take <= 0: break
        shares += take; cost += take * no; used.append((p, round(take, 2)))
    return dict(sim_shares=round(shares, 2), sim_cost=round(cost, 2), sim_no_vwap=round(cost / shares * 100, 2) if shares else None,
                sim_unfilled=round(stake - cost, 2), sim_levels=used)


def signal(slug, d):
    """(запись, token_id цели) или (запись-пропуск, None)"""
    b, tok = se.live_market(slug, d)
    base = dict(rule="usup", slug=slug, d=d, ts_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), price_src=se.LAST_PRICE_SRC)
    names = [k for k in se.ordered(b) if se.bnum(k) is not None]
    if len(names) < 3: return dict(base, type="skip", why="нет рынка"), None
    mid = {k: ((b[k][1] or 0) + (b[k][2] if b[k][2] is not None else 0)) / 2 for k in names}
    lead = max(names, key=lambda k: mid[k]); i = names.index(lead)
    if i + 1 >= len(names): return dict(base, type="skip", why="лидер — верхняя корзина", lead=lead), None
    t = names[i + 1]; last, bid, ask = b[t]
    info = dict(lead=lead, lead_bid=b[lead][1], lead_ask=b[lead][2], bucket=t, last=last, bid=bid, ask=ask,
                below=names[i - 1] if i else None, below_bid=b[names[i - 1]][1] if i else None)
    if bid is None or not (BID_MIN <= bid <= BID_MAX):
        return dict(base, type="skip", why=f"bid цели {bid} вне {BID_MIN:.0f}–{BID_MAX:.0f}", **info), None
    return dict(base, type="entry", **info), tok.get(t)


def simulate(e, tok_id):
    e.update(sim_stake=STAKE, sim_floor=round(e["bid"] - SLIP, 2))
    if not tok_id:
        e.update(sim_shares=0.0, sim_cost=0.0, sim_no_vwap=None, sim_unfilled=STAKE, sim_levels=[], sim_note="нет token_id"); return e
    b0 = book_bids(tok_id); e["book_at_signal"] = (b0 or [])[:5]
    time.sleep(LATENCY)
    b1 = book_bids(tok_id)
    if b1 is None: b1 = b0
    e["book_at_order"] = (b1 or [])[:5]
    e.update(fill_no(b1, STAKE, e["sim_floor"]))
    return e


def scan():
    J = load(); seen = {(r["slug"], r["d"]) for r in J if r.get("type") in ("entry", "skip")}
    now = datetime.now(timezone.utc); out = []
    for slug, tz in CITIES.items():
        loc = now.astimezone(ZoneInfo(tz)); d = loc.date().isoformat()
        if loc.hour + loc.minute / 60 >= WINDOW_H or (slug, d) in seen: continue
        try: e, tok_id = signal(slug, d)
        except Exception as ex:  # noqa: BLE001
            print(f"WARN upside {slug} {d}: {ex}", file=sys.stderr); continue
        e["local"] = loc.strftime("%H:%M")
        if e["type"] == "entry": e = simulate(e, tok_id)
        out.append(e)
        print(f"upside {slug} {d} {e['local']}: " + (f"NO {e['bucket']} (лидер {e['lead']}) bid {e['bid']} → вошло {e['sim_cost']} $ по NO {e['sim_no_vwap']}¢" if e["type"] == "entry" else f"пропуск — {e['why']}"))
    append(out); return out


def resolve():
    J = load(); done = {(r["slug"], r["d"]) for r in J if r.get("type") == "resolve"}
    now = datetime.now(timezone.utc); out = []
    for e in J:
        if e.get("type") != "entry" or (e["slug"], e["d"]) in done: continue
        end = datetime.combine(date.fromisoformat(e["d"]) + timedelta(days=1), datetime.min.time(), ZoneInfo(CITIES[e["slug"]]))
        if now < end: continue
        w = se.gamma_winner(e["slug"], e["d"])
        if not w: continue
        hit = (w != e["bucket"])                       # NO выиграл, если цель НЕ победила
        paper = round(e["bid"] if hit else e["bid"] - 100, 2)       # ¢ на долю при продаже по bid сигнала
        pnl = round(e["sim_shares"] - e["sim_cost"], 2) if hit else round(-e["sim_cost"], 2)
        out.append(dict(type="resolve", rule="usup", slug=e["slug"], d=e["d"], winner=w, hit=hit, paper=paper, sim_pnl=pnl, ts_utc=now.strftime("%Y-%m-%dT%H:%M:%SZ")))
        done.add((e["slug"], e["d"]))
    append(out)
    print(f"upside: закрыто {len(out)}")
    return out


def stats(tg=None):
    J = load()
    ent = {(r["slug"], r["d"]): r for r in J if r.get("type") == "entry"}
    res = sorted((r for r in J if r.get("type") == "resolve" and (r["slug"], r["d"]) in ent), key=lambda r: (r["d"], r["ts_utc"]))
    skips = sum(1 for r in J if r.get("type") == "skip")
    L = [f"🧢 <b>ВЕРХ США</b> (с 09.12; NO на корзину над лидером в полночь местного, ${STAKE:.0f} по стакану CLOB, продажа не ниже bid−{SLIP:.0f}¢)"]
    if not ent:
        L.append("сделок пока нет" + (f"; пропусков {skips}" if skips else ""))
    else:
        n = len(res); h = sum(bool(r["hit"]) for r in res); paper = sum(r["paper"] for r in res)
        traded = [r for r in res if ent[(r["slug"], r["d"])]["sim_shares"] > 0]
        eq = BANKROLL; peak = eq; dd = 0.0
        for r in traded:
            eq += r["sim_pnl"]; peak = max(peak, eq); dd = max(dd, peak - eq)
        cost = sum(ent[(r["slug"], r["d"])]["sim_cost"] for r in traded)
        opn = [e for k, e in ent.items() if k not in {(r["slug"], r["d"]) for r in res}]
        L.append(f"бумага (по bid сигнала): {h}/{n} цель не победила" + (f", {paper / n:+.2f}¢/шт" if n else "") + f"; открыто {len(opn)}, пропусков {skips}")
        L.append(f"деньги: закрыто {len(traded)}, результат {eq - BANKROLL:+.2f} $" + (f" (ROI {100 * (eq - BANKROLL) / cost:+.1f}% на вложенные {cost:.0f} $)" if cost else "") + f", макс. просадка {dd:.2f} $")
        full = sum(1 for e in ent.values() if e["sim_unfilled"] < 0.01); zero = sum(1 for e in ent.values() if e["sim_shares"] == 0)
        L.append(f"заполнение: полностью {full} из {len(ent)}, без стакана {zero}")
        if len(traded) >= STOP_TRADES and eq <= BANKROLL: L.append("⛔ стоп-критерий: 150 сделок без плюса — остановить")
        if dd > STOP_DD: L.append(f"⛔ стоп-критерий: просадка больше {STOP_DD:.0f} $ — остановить")
        for r in res[-6:]:
            e = ent[(r["slug"], r["d"])]
            L.append(f"{'✅' if r['hit'] else '❌'} {r['d'][8:10]}.{r['d'][5:7]} {r['slug']} NO {e['bucket']} @bid {e['bid']:.0f} → {r['winner']} {r['sim_pnl']:+.2f} $")
    text = "\n".join(L)
    print(text)
    if tg: Path(tg).write_text(text + "\n", encoding="utf-8")
    return text


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--dry" in a:
        slug = a[a.index("--dry") + 1]; d = datetime.now(ZoneInfo(CITIES[slug])).date().isoformat()
        e, tok_id = signal(slug, d)
        if e["type"] == "entry": e = simulate(e, tok_id)
        print(json.dumps(e, ensure_ascii=False, indent=1))
    if "--scan" in a: scan()
    if "--resolve" in a: resolve()
    if "--stats" in a: stats(a[a.index("--tg") + 1] if "--tg" in a else None)
