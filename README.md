# FitLab — 穿搭合身實驗室

用身體數據 × 衣服實際尺寸，科學判斷「哪件、哪個尺碼」適合你；之後再加上模型給搭配建議。

**線上試衣間**：https://1y1c0c8.github.io/fitlab/ （3D 比例人台＋GU／UNIQLO 衣物；身體數據只存在你自己的瀏覽器）

- 設計與 roadmap：[docs/DESIGN.md](docs/DESIGN.md)
- 量測方法：[docs/MEASURE.md](docs/MEASURE.md)
- 穿搭規則基準（模型之前的規則）：[docs/STYLE_BASELINE.md](docs/STYLE_BASELINE.md)

## 快速開始（只需 Python 3.10+，無外部套件）

```bash
python3 -m fitlab body                 # 看身體數據還缺什麼
python3 -m fitlab list                 # 列出衣物
python3 -m fitlab prefs                # 從參考衣物反推的偏好放鬆量
python3 -m fitlab check oxford         # 某件衣物各尺碼合身度 + 建議
python3 -m fitlab --at-weight 80 check oxford   # 瘦到 80 kg 時呢？
python3 -m fitlab shop                 # 想買清單一次判斷（含目標體重）
```

用示意數據試玩：`python3 -m fitlab --examples shop`；指定目標輪廓：`--look oversized`

## 資料

- `data/profile.json`：身體數據（每月更新 `current`，舊的移到 `history`）
- `data/garments/*.json`：一件衣物一檔。`owned: true` + `rating >= 7`（1–10 分） 的會被當作「參考衣物」學你的偏好。
  示意數據放在 `data/examples/`，不會混進你的資料。
