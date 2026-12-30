import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, request

from app.intelligence.sie_engine import (
    execute_confirmed_action,
    get_role_suggestions,
    run_sie_turn,
)
from app.security.csrf import require_csrf
from app.security.rbac import require_auth
from app.security.sanitize import clean_str
from app.utils.responses import err, ok

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api/v1/assistant")

_CHAT_RATE_BUCKETS = defaultdict(deque)
_CHAT_RATE_MAX = 25
_CHAT_RATE_WINDOW = 60.0


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _check_chat_rate(user_id_str: str) -> bool:
    if current_app.config.get("TESTING"):
        return True
    now = time.monotonic()
    q = _CHAT_RATE_BUCKETS[user_id_str]
    while q and now - q[0] > _CHAT_RATE_WINDOW:
        q.popleft()
    if len(q) >= _CHAT_RATE_MAX:
        return False
    q.append(now)
    return True


def _serialize_conv(doc):
    return {
        "id": str(doc["_id"]),
        "title": doc.get("title", "New conversation"),
        "message_count": doc.get("message_count", 0),
        "created_at": doc["created_at"].isoformat() if isinstance(doc.get("created_at"), datetime) else doc.get("created_at"),
        "updated_at": doc["updated_at"].isoformat() if isinstance(doc.get("updated_at"), datetime) else doc.get("updated_at"),
    }


def _serialize_msg(doc):
    return {
        "id": str(doc["_id"]),
        "sender": doc.get("sender", "assistant"),
        "text": doc.get("text", ""),
        "intent": doc.get("intent"),
        "provider_mode": doc.get("provider_mode", "local_sie"),
        "suggestions": doc.get("suggestions") or [],
        "action_proposal": doc.get("action_proposal"),
        "created_at": doc["created_at"].isoformat() if isinstance(doc.get("created_at"), datetime) else doc.get("created_at"),
    }


@assistant_bp.get("/suggestions")
@require_auth
def get_suggestions():
    role = g.current_user.get("role", "job_seeker")
    return ok({"suggestions": get_role_suggestions(role), "role": role})


@assistant_bp.get("/conversations")
@require_auth
def list_conversations():
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    rows = list(
        db.ai_conversations.find({"owner_id": uid})
        .sort("updated_at", -1)
        .limit(30)
    )
    return ok({"conversations": [_serialize_conv(r) for r in rows]})


@assistant_bp.post("/conversations")
@require_auth
@require_csrf
def create_conversation():
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    body = request.get_json(silent=True) or {}
    title = clean_str(body.get("title") or "New conversation", 80) or "New conversation"
    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": uid,
        "role": g.current_user.get("role", "job_seeker"),
        "title": title,
        "context_meta": {},
        "message_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    res = db.ai_conversations.insert_one(doc)
    doc["_id"] = res.inserted_id
    return ok({"conversation": _serialize_conv(doc)}, status=201)


@assistant_bp.get("/conversations/<conv_id>")
@require_auth
def get_conversation(conv_id):
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    cid = _oid(conv_id)
    if not cid:
        return err("NOT_FOUND", "Conversation not found.", 404)
    conv = db.ai_conversations.find_one({"_id": cid, "owner_id": uid})
    if not conv:
        return err("NOT_FOUND", "Conversation not found.", 404)
    msgs = list(
        db.ai_messages.find({"conversation_id": cid, "owner_id": uid})
        .sort("created_at", 1)
        .limit(60)
    )
    return ok({
        "conversation": _serialize_conv(conv),
        "messages": [_serialize_msg(m) for m in msgs],
    })


@assistant_bp.delete("/conversations/<conv_id>")
@require_auth
@require_csrf
def delete_conversation(conv_id):
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    cid = _oid(conv_id)
    if not cid:
        return err("NOT_FOUND", "Conversation not found.", 404)
    conv = db.ai_conversations.find_one({"_id": cid, "owner_id": uid})
    if not conv:
        return err("NOT_FOUND", "Conversation not found.", 404)
    db.ai_messages.delete_many({"conversation_id": cid, "owner_id": uid})
    db.ai_action_confirmations.delete_many({"conversation_id": cid, "owner_id": uid})
    db.ai_conversations.delete_one({"_id": cid, "owner_id": uid})
    return ok({"deleted": True, "conversation_id": conv_id})


@assistant_bp.post("/chat")
@require_auth
@require_csrf
def post_chat():
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    if not _check_chat_rate(str(uid)):
        return err("RATE_LIMITED", "Too many assistant messages. Please wait a moment.", 429)

    body = request.get_json(silent=True) or {}
    raw_msg = clean_str(body.get("message") or "", 1000)
    current_page = clean_str(body.get("current_page") or "", 160)
    if not raw_msg:
        return err("VALIDATION_ERROR", "Please enter a question or message.", 400)

    conv_id_raw = body.get("conversation_id")
    now = datetime.now(timezone.utc)
    if conv_id_raw:
        cid = _oid(conv_id_raw)
        conv = db.ai_conversations.find_one({"_id": cid, "owner_id": uid}) if cid else None
        if not conv:
            return err("NOT_FOUND", "Conversation not found.", 404)
    else:
        title = raw_msg[:56] + ("..." if len(raw_msg) > 56 else "")
        conv = {
            "owner_id": uid,
            "role": g.current_user.get("role", "job_seeker"),
            "title": title,
            "context_meta": {},
            "message_count": 0,
            "created_at": now,
            "updated_at": now,
        }
        ins = db.ai_conversations.insert_one(conv)
        conv["_id"] = ins.inserted_id

    recent_msgs = list(
        db.ai_messages.find({"conversation_id": conv["_id"], "owner_id": uid})
        .sort("created_at", -1)
        .limit(6)
    )
    recent_msgs.reverse()

    user_msg_doc = {
        "conversation_id": conv["_id"],
        "owner_id": uid,
        "sender": "user",
        "text": raw_msg,
        "created_at": now,
    }
    u_ins = db.ai_messages.insert_one(user_msg_doc)
    user_msg_doc["_id"] = u_ins.inserted_id

    sie_out = run_sie_turn(db, g.current_user, raw_msg, conv, recent_msgs, current_page=current_page)
    reply_time = datetime.now(timezone.utc)
    bot_msg_doc = {
        "conversation_id": conv["_id"],
        "owner_id": uid,
        "sender": "assistant",
        "text": sie_out["reply"],
        "intent": sie_out["intent"],
        "provider_mode": sie_out["provider_mode"],
        "suggestions": sie_out["suggestions"],
        "action_proposal": sie_out["action_proposal"],
        "created_at": reply_time,
    }
    b_ins = db.ai_messages.insert_one(bot_msg_doc)
    bot_msg_doc["_id"] = b_ins.inserted_id

    new_title = conv.get("title") or "New conversation"
    if new_title == "New conversation":
        new_title = raw_msg[:56] + ("..." if len(raw_msg) > 56 else "")

    db.ai_conversations.update_one(
        {"_id": conv["_id"]},
        {
            "$set": {
                "title": new_title,
                "context_meta": sie_out["context_meta"],
                "updated_at": reply_time,
            },
            "$inc": {"message_count": 2},
        },
    )
    conv["title"] = new_title
    conv["message_count"] = conv.get("message_count", 0) + 2
    conv["updated_at"] = reply_time

    return ok({
        "conversation": _serialize_conv(conv),
        "user_message": _serialize_msg(user_msg_doc),
        "assistant_message": _serialize_msg(bot_msg_doc),
        "provider_note": sie_out["provider_note"],
    })


@assistant_bp.post("/actions/confirm")
@require_auth
@require_csrf
def confirm_action():
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    body = request.get_json(silent=True) or {}
    nonce = clean_str(body.get("nonce") or "", 120)
    if not nonce:
        return err("VALIDATION_ERROR", "Confirmation token is required.", 400)

    success, message, info = execute_confirmed_action(db, g.current_user, nonce)
    if not success:
        return err(info.get("code", "ACTION_FAILED"), message, info.get("http", 400))

    db.ai_messages.update_one(
        {"owner_id": uid, "action_proposal.nonce": nonce},
        {"$set": {"action_proposal.status": "executed"}},
    )
    now = datetime.now(timezone.utc)
    cid = _oid(info.get("conversation_id"))
    follow_msg = None
    if cid:
        follow_doc = {
            "conversation_id": cid,
            "owner_id": uid,
            "sender": "assistant",
            "text": f"Done: {message}",
            "intent": "action_executed",
            "provider_mode": "local_sie",
            "suggestions": get_role_suggestions(g.current_user.get("role", "job_seeker"))[:3],
            "created_at": now,
        }
        ins = db.ai_messages.insert_one(follow_doc)
        follow_doc["_id"] = ins.inserted_id
        db.ai_conversations.update_one({"_id": cid}, {"$inc": {"message_count": 1}, "$set": {"updated_at": now}})
        follow_msg = _serialize_msg(follow_doc)

    return ok({"executed": True, "message": message, "assistant_message": follow_msg})


@assistant_bp.post("/actions/cancel")
@require_auth
@require_csrf
def cancel_action():
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    body = request.get_json(silent=True) or {}
    nonce = clean_str(body.get("nonce") or "", 120)
    if not nonce:
        return err("VALIDATION_ERROR", "Confirmation token is required.", 400)

    now = datetime.now(timezone.utc)
    doc = db.ai_action_confirmations.find_one_and_update(
        {"nonce": nonce, "owner_id": uid, "status": "pending"},
        {"$set": {"status": "cancelled", "cancelled_at": now}},
    )
    if not doc:
        return err("NOT_FOUND", "Pending action not found or already resolved.", 404)

    db.ai_messages.update_one(
        {"owner_id": uid, "action_proposal.nonce": nonce},
        {"$set": {"action_proposal.status": "cancelled"}},
    )
    return ok({"cancelled": True, "message": "Action cancelled. No changes were made."})
