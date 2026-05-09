# flight-alert
Daily check Chiang Mai Price Ticket, alert when below rm 500
# ✈ Chiang Mai Flight Price Alert

自动每天检查 **Penang (PEN)** 和 **KL (KUL)** 飞往 **Chiang Mai (CNX)** 的来回机票，
价格低于 **RM 500**（7晚行程）就发邮件提醒你。

---

## 📁 Files

```
flight_checker/
├── flight_checker.py              # 主程序
└── .github/
    └── workflows/
        └── daily_check.yml        # GitHub Actions 自动排程
```

---

## 🛠 Setup（一次性设置，约 15 分钟）

### Step 1 — 获取 Kiwi Tequila API Key（免费）

1. 前往 https://tequila.kiwi.com
2. 注册账号 → 登录
3. 进入 **My API Keys** → 创建一个新的 API Key
4. 复制这个 key，等下会用到

---

### Step 2 — 设置 Gmail App Password

> ⚠️ 不是你的 Gmail 普通密码！是专门给 App 用的密码。

1. 前往 https://myaccount.google.com/security
2. 确保 **2-Step Verification** 已开启
3. 搜索 **"App passwords"** → 创建一个新的
4. 选择 App: **Mail**，Device: **Other** → 输入名字（例如：Flight Alert）
5. 复制生成的 16 位密码（格式：`xxxx xxxx xxxx xxxx`，去掉空格存储）

---

### Step 3 — 创建 GitHub Repo

1. 前往 https://github.com/new 创建一个 **私有（Private）** repo
   - 名字随意，例如：`flight-alert`
2. 将以下文件上传到 repo 的根目录：
   - `flight_checker.py`
   - `.github/workflows/daily_check.yml`（注意要保留目录结构）

---

### Step 4 — 添加 GitHub Secrets

在你的 GitHub Repo 里：

1. 进入 **Settings → Secrets and variables → Actions**
2. 点击 **New repository secret**，添加以下 4 个：

| Secret Name       | 填入的内容                         |
|-------------------|------------------------------------|
| `TEQUILA_API_KEY` | Kiwi Tequila 的 API Key            |
| `GMAIL_USER`      | 你的 Gmail 地址（xxx@gmail.com）   |
| `GMAIL_APP_PASS`  | 刚才生成的 16 位 App Password      |
| `ALERT_EMAIL`     | 你想接收提醒的邮箱（可以是同一个） |

---

### Step 5 — 手动测试一次

1. 在 GitHub Repo 里，进入 **Actions** 标签
2. 找到 **"Daily Flight Price Alert"** workflow
3. 点击 **"Run workflow"** → **"Run workflow"**（手动触发）
4. 等约 30 秒，查看是否成功运行
5. 检查你的邮箱 📬

---

## ⏰ 自动运行时间

每天 **早上 8:00 AM（马来西亚时间 MYT）** 自动运行。

免费的 GitHub Actions 每月有 **2,000 分钟**免费额度，
这个脚本每次运行约 **1 分钟**，一年约用 365 分钟 → 完全免费 ✅

---

## 📧 邮件样本

**有 deals 时：**
```
主题: 🔥 3 Chiang Mai deal(s) under RM500 — 09 May 2025
```
邮件内会有表格列出所有符合条件的日期、航空公司、价格和订票链接。

**没有 deals 时：**
```
主题: ✈ No CNX deals today (09 May 2025)
```

---

## ✏️ 自定义设置

打开 `flight_checker.py`，修改顶部的变量：

```python
PRICE_LIMIT_MYR = 500    # 改成你想要的价格上限
TRIP_NIGHTS     = 7      # 改成你的行程天数
SEARCH_MONTHS   = 12     # 搜索未来几个月（最多 12）
```

---

## ❓ 常见问题

**Q: 为什么用 Kiwi 而不是 AirAsia 官网？**
A: AirAsia 没有公开 API。Kiwi 会汇集多家航空数据，包括 AirAsia、Batik Air、Thai AirAsia 等，价格接近实际。

**Q: 价格准确吗？**
A: 接近实际，但最终价格以航空公司官网结账时为准。找到 deal 后记得快速确认。

**Q: GitHub Actions 会停止运行吗？**
A: 如果 repo 连续 60 天没有任何活动，GitHub 可能会暂停 scheduled workflow。解决方法：偶尔 push 一个小改动，或者手动触发一次。
