"""FitLab 合身判斷引擎。

核心：每個部位算「差值」（多為放鬆量 = 衣服 − 身體），和偏好區間比較。

兩種區間要分開：
- 舒適條件（belly、waist、袖口、衣長、褲長）：跟穿搭風格無關，是「你的身體能不能舒服地穿」。
  從所有參考衣物學。
- 輪廓條件（chest、shoulder、hip、thigh）：取決於想要的輪廓（slim / regular / relaxed / oversized）。
  KOL 的建議差異主要在這裡。只從「同輪廓」的參考衣物學，沒有就用該輪廓的預設值。
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EXAMPLES = DATA / "examples"

FITS = ["slim", "regular", "relaxed", "oversized"]

# 減重時各圍度粗估變化（cm / kg）。只是粗估，量到新數字以實測為準。
SHRINK_PER_KG = {
    "chest": 0.6, "waist": 1.0, "belly": 1.1, "hip": 0.6, "thigh": 0.4,
    "upper_arm": 0.25, "neck": 0.2, "calf": 0.15,
}

REF_MIN_RATING = 7   # rating 1–10，>= 7 的已購衣物當參考衣物

LENGTH_RATIO = 0.415
TUCK_BELOW_CROTCH = 2  # 紮的衣服：下襬至少要到胯下以下幾 cm 才紮得住（暫定，依參考衣物修正）  # 沒量高度點時，上衣衣長預設 ≈ 身高 × 0.415


@dataclass
class Dim:
    key: str
    label: str
    weight: float                  # 計分權重
    default: tuple                 # (下限, 上限)，None = 不設
    tol: float                     # 學到中位數後的上下容許範圍
    words: tuple = ("偏緊", "偏鬆")
    critical_low: bool = False     # 低於下限 2 cm 以上 = 穿不下 / 很不舒服
    by_fit: dict = field(default_factory=dict)   # 輪廓條件：各輪廓的預設區間


# ---------- 各部位差值 ----------

def _top_chest(g, b, ctx):
    if g.get("chest_width") is None or b.get("chest") is None:
        return None
    return g["chest_width"] * 2 - b["chest"]


def _top_belly(g, b, ctx):
    if g.get("chest_width") is None or b.get("belly") is None:
        return None
    return g["chest_width"] * 2 - b["belly"]


def _top_shoulder(g, b, ctx):
    if g.get("shoulder") is None or b.get("shoulder_width") is None:
        return None
    return g["shoulder"] - b["shoulder_width"]


def _top_reach(g, b, ctx):
    # 裄長：後中心→袖口。用它比較可同時處理落肩與一般肩線。
    if ctx.get("sleeve_type") != "long":
        return None
    if None in (g.get("shoulder"), g.get("sleeve"), b.get("shoulder_width"), b.get("arm_length")):
        return None
    return (g["shoulder"] / 2 + g["sleeve"]) - (b["shoulder_width"] / 2 + b["arm_length"])


def length_mode(b) -> str:
    return "landmark" if all(b.get(k) for k in ("hps_height", "belly_height", "inseam")) else "ratio"


def _top_length(g, b, ctx):
    """landmark 模式：回傳「下襬離胯下幾 cm」（正 = 在胯下以上）。ratio 模式：衣長 − 身高×比例。"""
    if g.get("length") is None:
        return None
    if length_mode(b) == "landmark":
        return (b["hps_height"] - g["length"]) - b["inseam"]
    if b.get("height") is None:
        return None
    return g["length"] - b["height"] * LENGTH_RATIO


def length_band(b):
    """不塞衣角時的衣長區間。下限：下襬至少在胯下以上 2 cm；上限：蓋過腹部最突出處 5 cm。
    ratio 模式的數值方向相反（正 = 偏長），所以回傳時一併給出。"""
    if length_mode(b) == "landmark":
        return (2, b["belly_height"] - 5 - b["inseam"])
    return (-3, 2)


def _bot_waist(g, b, ctx):
    if g.get("waist") is None or b.get("waist") is None:
        return None
    if ctx.get("waist_elastic") and not g.get("waist_stretch_max"):
        return None  # 鬆緊/半彈性腰但不知道最大拉伸，無法判斷
    if ctx.get("waist_elastic") and g.get("waist_stretch_max"):
        lo, hi = g["waist"], g["waist_stretch_max"] - 4
        if lo <= b["waist"] <= hi:
            return 1.0
        return g["waist"] - b["waist"] if b["waist"] < lo else hi - b["waist"]
    return g["waist"] - b["waist"]


def _ease(gkey, bkey):
    def f(g, b, ctx):
        if g.get(gkey) is None or b.get(bkey) is None:
            return None
        return g[gkey] - b[bkey]
    return f


def _bot_inseam(g, b, ctx):
    if g.get("inseam") is None or b.get("inseam") is None:
        return None
    return g["inseam"] - b["inseam"]


def _collar(g, b, ctx):
    # 扣最上面一顆扣子時，領圍是硬限制
    if g.get("collar") is None or b.get("neck") is None:
        return None
    return g["collar"] - b["neck"]


def _upper_dims(chest_fit, shoulder_fit, belly_min):
    return [
        (Dim("chest", "胸圍放鬆量", 1.5, chest_fit["regular"], 3, critical_low=True, by_fit=chest_fit), _top_chest),
        (Dim("belly", "腹圍放鬆量", 1.5, (belly_min, None), 3, critical_low=True), _top_belly),
        (Dim("shoulder", "肩寬差", 1.0, shoulder_fit["regular"], 1.5, ("肩線太內", "肩線太外"), by_fit=shoulder_fit), _top_shoulder),
        (Dim("reach", "袖口位置(裄長差)", 0.6, (0, 3), 1.5, ("袖子短", "袖子長")), _top_reach),
        (Dim("length", "衣長", 0.6, (-3, 2), 2, ("偏短", "偏長")), _top_length),
        (Dim("collar", "領圍(扣頂扣)", 1.5, (1.5, 4), 1, ("領口勒", "領口鬆"), critical_low=True), _collar),
    ]


DIMS = {
    # 單穿或內層的上衣
    "top": _upper_dims(
        {"slim": (6, 12), "regular": (10, 18), "relaxed": (18, 28), "oversized": (28, 42)},
        {"slim": (-2, 1), "regular": (-1, 3), "relaxed": (2, 8), "oversized": (6, 14)},
        4),
    # 穿在別件外面的：外套、當外層的襯衫（要多留內層的空間）
    "outer": _upper_dims(
        {"slim": (10, 16), "regular": (14, 24), "relaxed": (22, 34), "oversized": (32, 48)},
        {"slim": (-1, 2), "regular": (0, 4), "relaxed": (3, 9), "oversized": (7, 15)},
        8),
    "bottom": [
        (Dim("waist", "腰圍差", 2.0, (0, 4), 2, critical_low=True), _bot_waist),
        (Dim("hip", "臀圍放鬆量", 1.0, (6, 14), 3, critical_low=True,
             by_fit={"slim": (4, 8), "regular": (6, 14), "relaxed": (12, 22), "oversized": (18, 32)}), _ease("hip", "hip")),
        (Dim("thigh", "大腿放鬆量", 1.0, (5, 12), 3, critical_low=True,
             by_fit={"slim": (3, 7), "regular": (5, 12), "relaxed": (10, 20), "oversized": (16, 30)}), _ease("thigh", "thigh")),
        (Dim("inseam", "褲長差", 0.5, (-4, 0), 1.5, ("偏短", "會堆積")), _bot_inseam),
    ],
}
CATEGORIES = list(DIMS)


def _skip(dim, garment):
    """穿法讓某些部位不需判斷。"""
    if dim.key == "belly" and garment.get("worn") == "open":
        return "敞開穿，不判斷"
    if dim.key == "shoulder" and garment.get("shoulder_seam") == "angled":
        return "斜向袖襱縫，肩寬不可比"
    return None


BODY_KEYS = ["height", "weight", "chest", "waist", "belly", "hip", "shoulder_width",
             "arm_length", "neck", "upper_arm", "thigh", "calf", "inseam",
             "hps_height", "belly_height", "knee_height", "calf_peak_height"]
REQUIRED = {"top": ["chest", "belly", "shoulder_width", "arm_length"],
            "outer": ["chest", "shoulder_width", "arm_length"],
            "bottom": ["waist", "hip", "thigh", "inseam"]}


# ---------- 讀資料 ----------

def data_dir(examples: bool = False) -> Path:
    return EXAMPLES if examples else DATA


def load_profile(examples: bool = False) -> dict:
    return json.loads((data_dir(examples) / "profile.json").read_text("utf-8"))


def load_garments(examples: bool = False) -> list[dict]:
    out = []
    for p in sorted((data_dir(examples) / "garments").glob("*.json")):
        g = json.loads(p.read_text("utf-8"))
        g["_path"] = str(p)
        out.append(g)
    return out


def find_garment(query: str, examples: bool = False) -> dict:
    p = Path(query)
    if p.exists():
        g = json.loads(p.read_text("utf-8"))
        g["_path"] = str(p)
        return g
    hits = [g for g in load_garments(examples) if query in g.get("id", "")
            or query in Path(g["_path"]).stem or query in g.get("name", "")]
    if not hits:
        raise SystemExit(f"找不到衣物：{query}")
    if len(hits) > 1:
        raise SystemExit("符合多件：" + ", ".join(g["id"] for g in hits))
    return hits[0]


def body_at_weight(body: dict, weight: float | None) -> dict:
    if weight is None or body.get("weight") is None:
        return dict(body)
    dw = weight - body["weight"]
    b = dict(body)
    b["weight"] = weight
    for k, c in SHRINK_PER_KG.items():
        if b.get(k) is not None:
            b[k] = round(b[k] + c * dw, 1)
    return b


# ---------- 偏好學習 ----------

def _usable(dim_key, g):
    """這件參考衣物能不能用來學這個部位：使用者在 feedback 標過「這裡不對」的部位不學。"""
    return dim_key not in (g.get("feedback") or {})


def _learn_tucked_length(body, refs):
    """紮的衣服只怕太短（下襬太高紮不住）：單邊上限。"""
    if length_mode(body) != "landmark":
        return (None, None, "需量高度點")
    hi = -TUCK_BELOW_CROTCH
    vals = [v for g in refs if g.get("worn") == "tucked" and _usable("length", g)
            and (v := _top_length(g["sizes"][g["owned_size"]], body, g)) is not None]
    if vals:
        return (None, max(vals) + 1, f"參考衣物×{len(vals)}(紮)")
    return (None, hi, "預設(紮)")


def learn_prefs(body: dict, garments: list[dict], look: str = "regular") -> dict:
    """回傳 {category: {dim_key: (lo, hi, source)}}，針對某個目標輪廓 look。
    衣長分兩組：length（不紮）與 length_tucked（紮）。"""
    prefs = {}
    for cat, dims in DIMS.items():
        refs = [g for g in garments if g.get("category") == cat and g.get("owned")
                and (g.get("rating") or 0) >= REF_MIN_RATING and g.get("owned_size") in g.get("sizes", {})]
        prefs[cat] = {}
        for dim, fn in dims:
            use = [g for g in refs if g.get("fit", "regular") == look] if dim.by_fit else refs
            if dim.key == "length":
                use = [g for g in use if g.get("worn") != "tucked"]
            vals = [v for g in use if not _skip(dim, g) and _usable(dim.key, g)
                    and (v := fn(g["sizes"][g["owned_size"]], body, g)) is not None]
            if dim.key == "length":
                lo, hi = length_band(body)
            elif dim.by_fit:
                lo, hi = dim.by_fit.get(look, dim.default)
            else:
                lo, hi = dim.default
            if dim.key == "length" and lo > hi:
                src = "身形：不塞衣角無解"   # 參考衣物也救不了，保留矛盾讓使用者看到
            elif vals:
                m = statistics.median(vals)
                if hi is None:
                    # 單邊舒適條件（只怕太緊）：以「穿過覺得 OK 的最緊那件」再寬容 1 cm 為底線
                    lo = min(vals) - 1
                else:
                    lo, hi = m - dim.tol, m + dim.tol
                src = f"參考衣物×{len(vals)}"
            else:
                src = f"預設({look})" if dim.by_fit else "預設"
            prefs[cat][dim.key] = (lo, hi, src)
        if any(d.key == "length" for d, _ in dims):
            prefs[cat]["length_tucked"] = _learn_tucked_length(body, refs)
    return prefs


# ---------- 判斷 ----------

def _length_words(body):
    # landmark 模式數值 = 下襬在胯下以上幾 cm：太小 = 太長；ratio 模式數值 = 多長：太小 = 太短
    if length_mode(body) == "landmark":
        return ("偏長(腿顯短)", "偏短(蓋不住肚)")
    return ("偏短", "偏長")


def evaluate_size(garment: dict, size: str, body: dict, prefs: dict) -> dict:
    cat = garment["category"]
    g = garment["sizes"][size]
    rows, score, blocked = [], 0.0, False
    for dim, fn in DIMS[cat]:
        words = _length_words(body) if dim.key == "length" else dim.words
        lo, hi, src = prefs[cat][dim.key]
        if dim.key == "length" and garment.get("worn") == "tucked":
            lo, hi, src = prefs[cat]["length_tucked"]
            words = ("—", "太短不好紮")
            if hi is None:
                rows.append({"dim": dim, "value": None, "verdict": "紮：需量高度點", "src": src})
                continue
        if (why := _skip(dim, garment)):
            rows.append({"dim": dim, "value": None, "verdict": why, "src": src})
            continue
        v = fn(g, body, garment)
        if v is None:
            rows.append({"dim": dim, "value": None, "verdict": "—（缺資料）", "src": src})
            continue
        if lo is not None and hi is not None and lo > hi:
            # 區間矛盾：例如腹部位置很低，不塞衣角時沒有任何衣長能同時蓋肚又不切腿
            over, verdict = 0.0, "⚠ 不塞衣角無解，改用塞衣"
        elif lo is not None and v < lo:
            over = lo - v
            verdict = f"{words[0]} {over:.1f}"
            if dim.critical_low and over >= 2:
                blocked = True
        elif hi is not None and v > hi:
            over = v - hi
            verdict = f"{words[1]} {over:.1f}"
        else:
            over, verdict = 0.0, "剛好"
        score += dim.weight * over
        rows.append({"dim": dim, "value": v, "lo": lo, "hi": hi, "verdict": verdict, "src": src})
    known = sum(r["value"] is not None for r in rows)
    rows = [r for r in rows if not (r["dim"].key == "collar" and r["value"] is None)]  # 沒填領圍就不顯示
    return {"size": size, "rows": rows, "score": score, "blocked": blocked, "known": known}


def evaluate(garment: dict, body: dict, prefs: dict, size: str | None = None) -> list[dict]:
    sizes = [size] if size else list(garment["sizes"])
    results = [evaluate_size(garment, s, body, prefs) for s in sizes]
    return sorted(results, key=lambda r: (r["blocked"], r["score"]))


def tips(garment: dict, result: dict, body: dict) -> list[str]:
    """把數字翻成可執行的建議（褲腳、袖口、前塞…）。"""
    out = []
    by = {r["dim"].key: r for r in result["rows"] if r["value"] is not None}

    def above(k):
        r = by.get(k)
        return bool(r and r["hi"] is not None and r["value"] > r["hi"])

    def below(k):
        r = by.get(k)
        return bool(r and r["lo"] is not None and r["value"] < r["lo"])

    landmark = length_mode(body) == "landmark"
    too_long = below("length") if landmark else above("length")
    too_short = above("length") if landmark else below("length")

    if above("inseam"):
        out.append(f"褲長多 {by['inseam']['value'] - by['inseam']['hi']:.0f} cm：改褲腳（Uniqlo/GU 門市可修改），或反摺一次。")
    if above("reach"):
        out.append("袖子偏長：捲袖兩摺，露出手腕會更俐落、顯高。")
    if landmark and by.get("length") and None not in (by["length"]["lo"], by["length"]["hi"]):
        # 由目前的衣長區間（下襬在胯下以上 lo~hi cm）換回衣長
        base = body["hps_height"] - body["inseam"]
        lmin, lmax = base - by["length"]["hi"], base - by["length"]["lo"]
        rng = f"（你的不紮衣長區間：{lmin:.0f}–{lmax:.0f} cm）"
    else:
        rng = ""
    tucked = garment.get("worn") == "tucked"
    if tucked:
        too_long = False
        if above("length"):
            out.append("下襬太短：紮進去一抬手、一坐下就會跑出來，挑長一點的或改成不紮。")
        too_short = False
    if too_long and garment["category"] == "outer":
        out.append(f"外層下襬過胯：敞開穿的兩條縱線能抵銷一部分，但仍會切到腿；挑短一點的{rng}。")
    elif too_long:
        out.append(f"衣長偏長{rng}：前塞或全塞，配皮帶/中高腰褲把腰線拉回來。")
    if too_short:
        out.append(f"衣長偏短{rng}：不紮會停在肚子上；適合塞進褲子，或當內搭外面加一層。")
    if below("belly"):
        out.append("腹部偏緊：下襬容易貼肚、往上縮。換大一號或選挺一點的布料。")
    if by.get("shoulder") and by["shoulder"]["value"] > 5 and garment.get("fit") not in ("relaxed", "oversized"):
        out.append("肩線明顯落肩：整體會被放寬，若想顯瘦挑肩線在肩峰附近的版型。")

    g = garment["sizes"][result["size"]]
    if garment["category"] == "bottom" and g.get("inseam") and body.get("inseam"):
        hem = body["inseam"] - g["inseam"]   # 褲口離地高度
        cp, kn = body.get("calf_peak_height"), body.get("knee_height")
        if cp and abs(hem - cp) <= 5:
            out.append(f"褲口離地約 {hem:.0f} cm，正好落在小腿最粗處（{cp:.0f} cm）：最顯腿短腿粗，避開這個長度。")
        if kn and garment.get("type") == "shorts" and not (kn + 2 <= hem <= kn + 8):
            out.append(f"短褲褲口離地約 {hem:.0f} cm；膝上 2–8 cm（離地 {kn + 2:.0f}–{kn + 8:.0f}）最顯腿長。")
    if garment["category"] == "bottom" and garment.get("fit") == "slim" and (body.get("calf") or 0) >= 42:
        out.append("小腿圍較大：窄版/錐形褲要確認膝下到小腿有空間，否則會繃出小腿線條。")
    return out
