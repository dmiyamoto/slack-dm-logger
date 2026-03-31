# Slack Self-DM Logger

自分自身への Slack DM（メモ代わりの投稿）を取得して txt ファイルに書き出すツールです。

---

## ディレクトリ構成

```
slack-dm-logger/
├── fetch_dm.py        # メイン処理
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example       # 環境変数テンプレート
├── .env               # ← 自分で作成（gitignore済み）
└── output/            # ← 実行後に自動生成
```

---

## Slack App のセットアップ

1. https://api.slack.com/apps にアクセスし、**Create New App** → **From scratch**
2. **OAuth & Permissions** → **User Token Scopes** に以下を追加:

   | Scope        | 用途                      |
   | ------------ | ------------------------- |
   | `im:history` | DM の履歴（必須）         |
   | `im:read`    | DM チャンネル一覧（必須） |

3. **Install App to Workspace** → User OAuth Token (`xoxp-...`) をコピー

---

## 使い方

### 1. 環境変数ファイルを作成

```bash
cp .env.example .env
# .env を編集して SLACK_BOT_TOKEN を設定
```

### 2. 実行

```bash
# ビルド＆実行
docker compose up --build

# 2回目以降（再ビルド不要）
docker compose up
```

### 3. 出力確認

```bash
ls output/
# → slack_self_dm_20250331_120000.txt
```

---

## 出力フォーマット

```
# Slack Self-DM Log
# User    : your_username
# Exported: 2025-03-31 12:00:00 JST
# Total   : 42 messages
============================================================

[2025-01-10 09:15:23 JST]
明日のMTGのアジェンダ: 1. 予算確認 2. ロードマップ

[2025-01-11 14:30:01 JST]
あとで読む: https://example.com/article
  [添付ファイル: memo.pdf]
  [リアクション: :white_check_mark: x1]
```

---

## 取得範囲の絞り込み

`.env` で `OLDEST` / `LATEST` を Unix タイムスタンプで指定:

```bash
# 例: 2025-01-01 以降のみ取得
OLDEST=1735657200
```

```bash
# タイムスタンプ変換（Mac/Linux）
date -j -f "%Y-%m-%d" "2025-01-01" +%s   # Mac
date -d "2025-01-01" +%s                  # Linux
```
