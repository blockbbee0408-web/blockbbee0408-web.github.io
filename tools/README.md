# 今日海況卡

- 網頁：`sea/index.html`（單一檔案，沒有其他程式庫）
- 資料：`tools/sea_fetch.py` 每小時由 `.github/workflows/sea-data.yml` 執行，產生 `sea/now.json`（浪高、風、水溫、特報）和 `sea/tide.json`（一個月潮汐）
- 地區和潛點：`tools/sea_areas.json`。代碼是氣象署 M-B0078-001 和 F-A0021-001 的地點編號，例如 N00700 是後壁湖航道西側
- 排程延遲超過 3 小時，網頁會自己向氣象署讀最新的浪高和風
- 停掉排程：倉庫的 Actions 分頁，選「海況資料」，按 Disable workflow

原則：只顯示氣象署發布的數字，註明來源和時間，不寫「適合下水」這類判斷。
