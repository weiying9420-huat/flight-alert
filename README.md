# ✈ Chiang Mai Flight Price Alert (SerpAPI 版)

每周自动检查 **Penang (PEN)** 和 **KL (KUL)** 飞往 **Chiang Mai (CNX)** 的来回机票，
价格低于 **RM 500**（7晚行程）就发邮件提醒你。

数据来源：**Google Flights**（通过 SerpAPI）

---

## 为什么用 SerpAPI 而不是 Tequila？

Tequila (Kiwi.com) 已停止新用户公开注册，需要通过 affiliates@kiwi.com 申请商业合作，不适合个人使用。
SerpAPI 提供免费层（100 次/月），数据直接来自 Google Flights，更准确。

---

## 免费额度计算

| | 数量 |
|---|---|
| 每次运行的 API calls | 12个月 × 2条航线 = **24 calls** |
| 每月运行次数 | 每周一次 × 4 = **4 次** |
| 每月总用量 | 24 × 4 = **96 calls** |
| SerpAPI 免费额度 | **100 calls/月** ✅ |

---

## 设置步骤（约 10 分钟）

### Step 1 — 注册 SerpAPI（免费）

1. 前往 https://serpapi.com 注册账号
2. 登录后进入 Dashboard
3. 复制页面上的 **API Key**

### Step 2 — 设置 Gmail App Password

1. 前往 https://myaccount.google.com/security
2. 确保 **2-Step Verification** 已开启
3. 搜索 **"App passwords"** → 创建新密码
4. 选择 App: Mail，Device: Other → 输入名字（如 Flight Alert）
5. 复制生成的 16 位密码

### Step 3 — 创建 GitHub Private Repo

1. 前往 https://github.com/new，创建 **Private** repo
2. 上传以下文件（保留目录结构）：
   - `flight_checker.py`
   - `.github/workflows/weekly_check.yml`

### Step 4 — 添加 GitHub Secrets

进入 repo → **Settings → Secrets and variables → Actions → New repository secret**

| Secret 名称 | 填入内容 |
|---|---|
| `SERPAPI_KEY` | SerpAPI Dashboard 的 API Key |
| `GMAIL_USER` | 你的 Gmail 地址 |
| `GMAIL_APP_PASS` | 16位 App Password（去掉空格） |
| `ALERT_EMAIL` | 接收提醒的邮箱 |

### Step 5 — 手动测试

1. GitHub repo → **Actions** 标签
2. 找到 **"Weekly Flight Price Alert"** → **Run workflow**
3. 等约 1 分钟，检查邮箱 📬

---

## 运行时间

每周**周一早上 8:00 AM MYT** 自动运行。

---

## 搜索策略

脚本会检查未来 12 个月中，每个月 15 日 出发、7 晚后回程的来回机票价格。
每次共检查 24 个出行日期组合（12个月 × 2条航线）。

如需更精确，可修改代码加入更多采样日期（但注意不要超过 100 calls/月）。

---

## 自定义

修改 `flight_checker.py` 顶部的变量：

```python
PRICE_LIMIT_MYR = 500   # 价格上限（RM）
TRIP_NIGHTS     = 7     # 行程天数
```
