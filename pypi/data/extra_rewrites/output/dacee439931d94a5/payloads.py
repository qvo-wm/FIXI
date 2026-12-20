"""Stable structured payload builders for bilibili-cli commands."""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any


def _to_int(value: object, default: int = 0) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return default
    return default


def _format_duration(seconds: object) -> str:
    total = max(_to_int(seconds, 0), 0)
    if total >= 3600:
        hours, rem = divmod(total, 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours}:{minutes:02d}:{secs:02d}"
    minutes, secs = divmod(total, 60)
    return f"{minutes:02d}:{secs:02d}"


def _strip_html(text: object) -> str:
    if not isinstance(text, str):
        return ""
    return re.sub(r"<[^>]+>", "", text).strip()


def _normalize_url(url: object) -> str:
    return url.strip() if isinstance(url, str) else ""


def _get_dict(data, key):
    return data.get(key, {}) if isinstance(data.get(key), dict) else {}


def normalize_user(info: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(info.get("mid", "")),
        "name": info.get("name", ""),
        "username": info.get("name", ""),
        "level": _to_int(info.get("level"), 0),
        "coins": _to_int(info.get("coins"), 0),
        "sign": info.get("sign", ""),
        "vip": _get_dict(info, "vip"),
    }


def normalize_relation(info: dict[str, Any]) -> dict[str, Any]:
    return {
        "following": _to_int(info.get("following"), 0),
        "follower": _to_int(info.get("follower"), 0),
    }


def normalize_video_summary(video: dict[str, Any]) -> dict[str, Any]:
    owner = _get_dict(video, "owner")
    stat = _get_dict(video, "stat")
    duration_seconds = _to_int(video.get("duration"), _to_int(video.get("length"), 0))
    url = ""
    if isinstance(video.get("bvid"), str) and video.get("bvid"):
        url = f"https://www.bilibili.com/video/{video['bvid']}"

    return {
        "id": str(video.get("bvid") or video.get("aid") or ""),
        "bvid": video.get("bvid", ""),
        "aid": _to_int(video.get("aid"), 0),
        "title": _strip_html(video.get("title")),
        "description": video.get("desc", "") or video.get("description", ""),
        "duration_seconds": duration_seconds,
        "duration": _format_duration(duration_seconds),
        "url": url,
        "owner": {
            "id": str(owner.get("mid", owner.get("id", ""))),
            "name": owner.get("name", owner.get("uname", "")),
        },
        "stats": {
            "view": _to_int(stat.get("view", video.get("play", 0)), 0),
            "danmaku": _to_int(stat.get("danmaku"), 0),
            "like": _to_int(stat.get("like"), 0),
            "coin": _to_int(stat.get("coin"), 0),
            "favorite": _to_int(stat.get("favorite"), 0),
            "share": _to_int(stat.get("share"), 0),
        },
    }


def normalize_subtitle_items(raw: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        items.append(
            {
                "from": float(item.get("from", 0.0) or 0.0),
                "to": float(item.get("to", 0.0) or 0.0),
                "content": item.get("content", ""),
            }
        )
    return items


def normalize_comment(item: dict[str, Any]) -> dict[str, Any]:
    member = _get_dict(item, "member")
    content = _get_dict(item, "content")
    return {
        "id": str(item.get("rpid_str") or item.get("rpid") or ""),
        "author": {
            "id": str(member.get("mid", "")),
            "name": member.get("uname", ""),
        },
        "message": content.get("message", ""),
        "like": _to_int(item.get("like"), 0),
        "reply_count": _to_int(item.get("rcount"), 0),
    }


def normalize_related_video(item: dict[str, Any]) -> dict[str, Any]:
    return normalize_video_summary(item)


def normalize_search_user(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(item.get("mid", "")),
        "name": item.get("uname", ""),
        "sign": item.get("usign", ""),
        "fans": _to_int(item.get("fans"), 0),
        "videos": _to_int(item.get("videos"), 0),
    }


def normalize_search_video(item: dict[str, Any]) -> dict[str, Any]:
    duration = item.get("duration", "")
    if not isinstance(duration, str):
        duration = _format_duration(duration)
    return {
        "id": str(item.get("bvid", "")),
        "bvid": item.get("bvid", ""),
        "title": _strip_html(item.get("title")),
        "author": item.get("author", ""),
        "play": _to_int(item.get("play"), 0),
        "duration": duration,
    }


def normalize_favorite_folder(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": _to_int(item.get("id"), 0),
        "title": item.get("title", ""),
        "media_count": _to_int(item.get("media_count"), 0),
    }


def normalize_favorite_media(item: dict[str, Any]) -> dict[str, Any]:
    upper = _get_dict(item, "upper")
    return {
        "id": str(item.get("bvid", "") or item.get("id", "")),
        "bvid": item.get("bvid", ""),
        "title": item.get("title", ""),
        "duration_seconds": _to_int(item.get("duration"), 0),
        "duration": _format_duration(item.get("duration")),
        "upper": {
            "name": upper.get("name", ""),
        },
    }


def normalize_following_user(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(item.get("mid", "")),
        "name": item.get("uname", ""),
        "sign": item.get("sign", ""),
    }


def normalize_history_item(item: dict[str, Any]) -> dict[str, Any]:
    history = _get_dict(item, "history")
    owner = _get_dict(item, "owner")
    view_at = _to_int(history.get("view_at", item.get("view_at", 0)), 0)
    viewed_at = datetime.fromtimestamp(view_at).isoformat() if view_at > 0 else ""
    return {
        "id": str(history.get("bvid") or item.get("bvid") or history.get("oid") or ""),
        "bvid": history.get("bvid") or item.get("bvid", ""),
        "title": item.get("title", "") or item.get("name", ""),
        "author": owner.get("name", "") or item.get("author_name", "") or item.get("author", ""),
        "viewed_at": viewed_at,
    }


def normalize_watch_later_item(item: dict[str, Any]) -> dict[str, Any]:
    owner = _get_dict(item, "owner")
    return {
        "id": str(item.get("bvid", "")),
        "bvid": item.get("bvid", ""),
        "title": item.get("title", ""),
        "author": owner.get("name", ""),
        "duration_seconds": _to_int(item.get("duration"), 0),
        "duration": _format_duration(item.get("duration")),
    }


def _decode_json(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if not isinstance(value, str):
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def normalize_dynamic_item(item: dict[str, Any]) -> dict[str, Any]:
    modules = _get_dict(item, "modules")
    author = _get_dict(modules, "module_author")
    dynamic_mod = _get_dict(modules, "module_dynamic")
    stat = _get_dict(modules, "module_stat")
    desc = _get_dict(dynamic_mod, "desc")
    major = _get_dict(dynamic_mod, "major")
    archive = _get_dict(major, "archive")
    article = _get_dict(major, "article")

    card = _decode_json(item.get("card"))
    desc_info = _get_dict(item, "desc")
    dynamic_id = desc_info.get("dynamic_id_str") or desc_info.get("dynamic_id") or item.get("id_str") or item.get("id") or ""
    ts = _to_int(desc_info.get("timestamp"), 0)
    published_at = datetime.fromtimestamp(ts).isoformat() if ts > 0 else ""

    text = desc.get("text", "")
    if not text:
        for key in ("dynamic", "description", "summary", "title"):
            if isinstance(card.get(key), str) and card.get(key):
                text = card[key]
                break
        item_info = card.get("item")
        if isinstance(item_info, dict) and not text:
            text = item_info.get("content", "") or item_info.get("description", "") or item_info.get("title", "")

    title = archive.get("title", "") or article.get("title", "")
    comment_info = _get_dict(stat, "comment")
    like_info = _get_dict(stat, "like")

    return {
        "id": str(dynamic_id),
        "author": {
            "name": author.get("name", ""),
        },
        "published_at": published_at,
        "published_label": author.get("pub_time", ""),
        "title": title,
        "text": text,
        "stats": {
            "comment": _to_int(comment_info.get("count"), 0),
            "like": _to_int(like_info.get("count"), 0),
        },
    }


def normalize_video_command_payload(
    info: dict[str, Any],
    *,
    subtitle_text: str = "",
    subtitle_items: list[dict[str, Any]] | None = None,
    subtitle_format: str = "timeline",
    ai_summary: str = "",
    comments: list[dict[str, Any]] | None = None,
    related: list[dict[str, Any]] | None = None,
    warnings: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    subtitle_payload = {
        "available": bool(subtitle_text or subtitle_items),
        "format": subtitle_format,
        "text": subtitle_text,
        "items": normalize_subtitle_items(subtitle_items),
    }
    return {
        "video": normalize_video_summary(info),
        "subtitle": subtitle_payload,
        "ai_summary": ai_summary,
        "comments": [normalize_comment(item) for item in comments or []],
        "related": [normalize_related_video(item) for item in related or []],
        "warnings": warnings or [],
    }


def action_result(action: str, *, success: bool = True, **fields: Any) -> dict[str, Any]:
    payload = {"success": success, "action": action}
    payload.update(fields)
    return payload
