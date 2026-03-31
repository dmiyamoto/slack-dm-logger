import os
import re
import json
from datetime import datetime, timezone
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "/output")
LIMIT = int(os.environ.get("FETCH_LIMIT", "200"))  # 1回で取得するメッセージ数上限
OLDEST = os.environ.get("OLDEST", "")              # 取得開始タイムスタンプ（省略可）
LATEST = os.environ.get("LATEST", "")              # 取得終了タイムスタンプ（省略可）

def clean_text(text: str) -> str:
    """Slack の mrkdwn フォーマットを読みやすいテキストに変換"""
    # <https://url|表示名> → 表示名 (https://url)
    text = re.sub(r"<(https?://[^|>]+)\|([^>]+)>", r"\2 (\1)", text)
    # <https://url> → https://url
    text = re.sub(r"<(https?://[^>]+)>", r"\1", text)
    return text

def ts_to_jst(ts: str) -> str:
    """Slack タイムスタンプ（epoch秒）を JST 文字列に変換"""
    dt = datetime.fromtimestamp(float(ts), tz=timezone.utc).astimezone(
        tz=__import__("zoneinfo").ZoneInfo("Asia/Tokyo")
    )
    return dt.strftime("%Y-%m-%d %H:%M:%S JST")


def get_self_dm_channel(client: WebClient, user_id: str) -> str | None:
    """自分自身との DM チャンネル ID を取得"""
    cursor = None
    while True:
        resp = client.conversations_list(
            types="im",
            limit=200,
            cursor=cursor,
        )
        for ch in resp["channels"]:
            if ch.get("user") == user_id:
                return ch["id"]
        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    return None


def fetch_all_messages(client: WebClient, channel_id: str) -> list[dict]:
    """ページネーションしながら全メッセージを取得"""
    messages = []
    cursor = None

    kwargs: dict = {"channel": channel_id, "limit": LIMIT}
    if OLDEST:
        kwargs["oldest"] = OLDEST
    if LATEST:
        kwargs["latest"] = LATEST

    while True:
        if cursor:
            kwargs["cursor"] = cursor

        resp = client.conversations_history(**kwargs)
        messages.extend(resp.get("messages", []))

        if not resp.get("has_more"):
            break
        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break

    # 古い順に並び替え
    messages.sort(key=lambda m: float(m["ts"]))
    return messages


def write_txt(messages: list[dict], user_name: str, output_path: str) -> int:
    """メッセージ一覧を txt に書き出す"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# Slack Self-DM Log\n")
        f.write(f"# User    : {user_name}\n")
        f.write(f"# Exported: {datetime.now(tz=__import__('zoneinfo').ZoneInfo('Asia/Tokyo')).strftime('%Y-%m-%d %H:%M:%S JST')}\n")
        f.write(f"# Total   : {len(messages)} messages\n")
        f.write("=" * 60 + "\n\n")

        for msg in messages:
            # bot_message や slackbot_response などのサブタイプはスキップ
            subtype = msg.get("subtype", "")
            if subtype in ("bot_message", "slackbot_response"):
                continue

            timestamp = ts_to_jst(msg["ts"])
            text = msg.get("text", "")
            text = clean_text(text)

            # ファイル添付があれば補足
            files = msg.get("files", [])
            file_notes = ""
            if files:
                names = [f.get("name", "unknown") for f in files]
                file_notes = f"\n  [添付ファイル: {', '.join(names)}]"

            # リアクション
            reactions = msg.get("reactions", [])
            reaction_notes = ""
            if reactions:
                r_str = "  ".join(f":{r['name']}: x{r['count']}" for r in reactions)
                reaction_notes = f"\n  [リアクション: {r_str}]"

            f.write(f"[{timestamp}]\n{text}{file_notes}{reaction_notes}\n\n")

    return len(messages)


def main():
    client = WebClient(token=SLACK_BOT_TOKEN)

    # 自分のユーザー情報を取得
    me = client.auth_test()
    user_id = me["user_id"]
    user_name = me["user"]
    print(f"✅ 認証成功: @{user_name} (ID: {user_id})")

    # 自分宛 DM チャンネルを取得
    channel_id = get_self_dm_channel(client, user_id)
    if not channel_id:
        print("❌ 自分自身への DM チャンネルが見つかりませんでした。")
        print("   Slack 上で一度自分宛にメッセージを送信してからお試しください。")
        return

    print(f"📥 DM チャンネル ID: {channel_id}")

    # メッセージ取得
    print("📨 メッセージを取得中...")
    messages = fetch_all_messages(client, channel_id)
    print(f"   {len(messages)} 件取得しました。")

    # ファイル出力
    now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(OUTPUT_DIR, f"slack_self_dm_{now_str}.txt")
    count = write_txt(messages, user_name, output_path)

    print(f"✅ 出力完了: {output_path} ({count} 件)")


if __name__ == "__main__":
    main()
