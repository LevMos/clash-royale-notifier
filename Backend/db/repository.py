from datetime import datetime
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def _parse(ts):
    return datetime.fromisoformat(ts)

def get_subscriptions():
    return supabase.table("user_players") \
        .select("user_id, player_tag") \
        .execute().data or []

def get_recent_battles(tag, limit):
    """Останні бої гравця, від новіших до старіших."""
    rows = supabase.table("battles") \
        .select("battle_time, result") \
        .eq("player_tag", tag) \
        .order("battle_time", desc=True) \
        .limit(limit) \
        .execute().data or []
    return [{"battle_time": _parse(r["battle_time"]), "result": r["result"]} for r in rows]

def save_battle(tag, battle_time, result):
    supabase.table("battles").insert({
        "player_tag": tag,
        "battle_time": battle_time.isoformat(),
        "result": result,
    }).execute()

def save_battles(tag, items):
    """items: список (battle_time, result). Один запит на всі бої."""
    rows = [
        {"player_tag": tag, "battle_time": t.isoformat(), "result": r}
        for t, r in items
    ]
    if rows:
        supabase.table("battles").insert(rows).execute()

def get_results_between(tag, start, end):
    return supabase.table("battles") \
        .select("result") \
        .eq("player_tag", tag) \
        .gte("battle_time", start.isoformat()) \
        .lt("battle_time", end.isoformat()) \
        .order("battle_time") \
        .execute().data or []

def sync_player_name(tag, name):
    if not name:
        return
    rows = supabase.table("users") \
        .select("player_name") \
        .eq("daily_player_tag", tag) \
        .execute().data
    if rows and rows[0]["player_name"] != name:
        supabase.table("users") \
            .update({"player_name": name}) \
            .eq("daily_player_tag", tag) \
            .execute()

def get_daily_users():
    return supabase.table("users") \
        .select("id, daily_player_tag, player_name") \
        .not_.is_("daily_player_tag", "null") \
        .execute().data or []

def daily_report_sent(user_id, report_date):
    rows = supabase.table("daily_report_log") \
        .select("user_id") \
        .eq("user_id", user_id) \
        .eq("report_date", str(report_date)) \
        .execute().data
    return bool(rows)

def log_daily_report(user_id, report_date):
    supabase.table("daily_report_log").upsert(
        {"user_id": user_id, "report_date": str(report_date)},
        on_conflict="user_id,report_date"
    ).execute()