"""FitLab CLI。用法：python3 -m fitlab <command> ...  （詳見 README）"""
from __future__ import annotations

import argparse
from . import engine as E


def _body(args):
    prof = E.load_profile(args.examples)
    body = prof["current"]
    if args.at_weight:
        body = E.body_at_weight(body, args.at_weight)
    return prof, body


def _fmt(v):
    return "—" if v is None else f"{v:+.1f}"


def _band(lo, hi):
    return f"[{'' if lo is None else f'{lo:+.1f}'}, {'' if hi is None else f'{hi:+.1f}'}]"


def cmd_body(args):
    prof, body = _body(args)
    print(f"身體數據（{body.get('date')}）")
    for k in E.BODY_KEYS:
        print(f"  {k:<15}{body.get(k) if body.get(k) is not None else '⚠ 未量'}")
    missing = [k for k in E.BODY_KEYS if body.get(k) is None]
    if missing:
        print(f"\n還缺：{', '.join(missing)}（量法見 docs/MEASURE.md）")
    h, w = body.get("height"), body.get("weight")
    if h and w:
        print(f"\nBMI {w / (h / 100) ** 2:.1f}")
    hist = prof.get("history", [])
    if len(hist) >= 2:
        a, b = hist[0], hist[-1]
        print(f"體重 {a['date']} {a['weight']} kg → {b['date']} {b['weight']} kg（{b['weight'] - a['weight']:+.1f}）")
    if prof.get("target_weight") and w:
        print(f"目標 {prof['target_weight']} kg，還差 {w - prof['target_weight']:.1f} kg")


def cmd_list(args):
    for g in E.load_garments(args.examples):
        own = f"已購 {g.get('owned_size')} ★{g.get('rating', '-')}" if g.get("owned") else "想買"
        print(f"  {g['id']:<34}{g['category']:<7}{own:<14}{g.get('brand', '')} {g.get('name', '')}")


def cmd_prefs(args):
    _, body = _body(args)
    prefs = E.learn_prefs(body, E.load_garments(args.examples), args.look or "regular")
    print(f"目標輪廓：{args.look or 'regular'}　衣長模式：{E.length_mode(body)}")
    for cat, dims in E.DIMS.items():
        print(f"\n[{cat}]")
        for dim, _ in dims:
            lo, hi, src = prefs[cat][dim.key]
            print(f"  {dim.label:<16}{_band(lo, hi):<18}{src}")


def _check_one(g, body, prefs, size, quiet=False):
    look = prefs.get("_look")
    results = E.evaluate(g, body, prefs, size)
    print(f"\n■ {g.get('brand', '')} {g.get('name', '')}  ({g['id']})　以「{look}」輪廓判斷")
    missing = [k for k in E.REQUIRED[g["category"]] if body.get(k) is None]
    if missing:
        print(f"  ⚠ 身體數據缺 {', '.join(missing)}，相關項目無法判斷")
    for i, r in enumerate(results):
        if r["known"] == 0:
            tag = "（資料不足，無法判斷）"
        else:
            tag = "❌ 不建議" if r["blocked"] else ("✅ 推薦" if i == 0 and not size else "")
        print(f"\n  尺碼 {r['size']}  分數 {r['score']:.1f}（越低越合）{tag}")
        if quiet and i > 0:
            continue
        for row in r["rows"]:
            band = _band(row.get("lo"), row.get("hi")) if row["value"] is not None else ""
            print(f"    {row['dim'].label:<16}{_fmt(row['value']):>7}  {band:<16}{row['verdict']}")
        if i == 0:
            for t in E.tips(g, r, body):
                print(f"    💡 {t}")
    return results


def _default_worn(g, prof):
    """還沒買的上衣沒寫穿法時，用 profile 的預設穿法（例如 tucked）來判斷。"""
    if not g.get("owned") and not g.get("worn") and g.get("category") == "top" and prof.get("default_worn"):
        g["worn"] = prof["default_worn"]


def cmd_check(args):
    _, body = _body(args)
    if args.at_weight:
        print(f"（以 {args.at_weight} kg 粗估身體尺寸）")
    g = E.find_garment(args.garment, args.examples)
    _default_worn(g, E.load_profile(args.examples))
    if args.worn:
        g["worn"] = args.worn  # 假設換一種穿法
    look = args.look or g.get("fit", "regular")
    prefs = E.learn_prefs(E.load_profile(args.examples)["current"], E.load_garments(args.examples), look)
    prefs["_look"] = look
    _check_one(g, body, prefs, args.size)


def cmd_shop(args):
    """所有『想買』的衣物各推薦一個尺碼，並同時看目標體重。"""
    prof, body = _body(args)
    garments = E.load_garments(args.examples)
    target = prof.get("target_weight")
    body_t = E.body_at_weight(prof["current"], target) if target else None
    print(f"{'衣物':<26}{'現在':<14}" + (f"{'@' + str(target) + 'kg':<14}" if target else "") + "結論")
    for g in garments:
        if g.get("owned"):
            continue
        _default_worn(g, prof)
        prefs = E.learn_prefs(prof["current"], garments, args.look or g.get("fit", "regular"))
        now = E.evaluate(g, body, prefs)[0]
        line = f"{g.get('name', g['id'])[:12]:<24}{now['size']:>4} ({now['score']:.1f}){'❌' if now['blocked'] else '  '}  "
        miss = [k for k in E.REQUIRED[g["category"]] if body.get(k) is None]
        if miss:
            print(f"{g.get('name', g['id'])[:12]:<24}身體數據不足（缺 {', '.join(miss)}）")
            continue
        ok_now = not now["blocked"] and now["score"] < 6
        verdict = "現在合身" if ok_now else "現在不太合"
        if body_t:
            later = E.evaluate(g, body_t, prefs, now["size"])[0]
            line += f"{later['size']:>4} ({later['score']:.1f})    "
            if ok_now and later["score"] <= 10:
                verdict = "✅ 可買（瘦下來也能穿）"
            elif ok_now:
                verdict += "，但瘦下來偏大 → 只買便宜款"
        elif ok_now:
            verdict = "✅ 可買"
        print(line + verdict)


def main():
    ap = argparse.ArgumentParser(prog="fitlab")
    ap.add_argument("--examples", action="store_true", help="改用 data/examples/ 的示意數據")
    ap.add_argument("--look", choices=E.FITS, help="目標輪廓（預設用衣物本身的 fit）")
    ap.add_argument("--at-weight", type=float, help="以某體重粗估身體尺寸")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("body", help="顯示身體數據與缺漏").set_defaults(fn=cmd_body)
    sub.add_parser("list", help="列出衣物").set_defaults(fn=cmd_list)
    sub.add_parser("prefs", help="從參考衣物反推的偏好放鬆量").set_defaults(fn=cmd_prefs)
    c = sub.add_parser("check", help="判斷一件衣物各尺碼合身度")
    c.add_argument("garment", help="衣物 id、名稱片段或 json 路徑")
    c.add_argument("--size")
    c.add_argument("--worn", choices=["untucked", "tucked", "open"], help="假設用這種穿法")
    c.set_defaults(fn=cmd_check)
    sub.add_parser("shop", help="所有想買清單一次判斷（含目標體重）").set_defaults(fn=cmd_shop)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
