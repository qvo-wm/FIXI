"""
Signal verdict: the one language Akshi (+ CNN), Ashtadhyayi and Dhruv use to describe an incident.

Today each stage re-classifies from text and the next stage overwrites it:
    CNN          -> 'Discovered Cluster 6', GOVERNED_HUMAN_APPROVAL, HIGH, 21% confidence
    Ashtadhyayi  -> api_parameter_validation_failures, AUTONOMOUS_AIOPS_HOTFIX     (matched on 'guardianhub')
    Mahavakya    -> sāmānya_yantra / parīkṣ, LOW, 0 errors
    Dhruv        -> takes Ashtadhyayi, drops the CNN's human gate, lineage + DNA built on the guess

A verdict is passed along instead. Every stage ADDS an opinion (never rewrites another's) and the
consensus is computed by the same rules everywhere:

    tier       strictest among TRUSTED opinions; nothing trusted -> recon only; unknown tier -> human-gated
    severity   highest among trusted opinions (all opinions when nothing is trusted)
    class      only from a *trusted* opinion (Ashtadhyayi with real evidence, or a trained+confident CNN);
               otherwise the incident is 'unresolved' and its lineage says so
    identity   fingerprint = hash of entity + normalized error signature: the same fault repeating every
               5 minutes is the same incident (replaces INC-CNN-<python hash()>, which changed per process)

Wire format (plain JSON, carried as content_payload["verdict"] and in Ashtadhyayi requests/responses):
    {"v": 1, "fingerprint": "sig:…", "incident_id": "INC-…",
     "entity": {"canonical_id", "namespace", "ci_class"},
     "evidence": {"signature", "error_lines": [...]},
     "opinions": [{"source", "trusted", "reason", "fault_class", "gana_key", "primary_root",
                   "primary_action", "ci_class", "governance_tier", "severity", "confidence",
                   "matched_triggers"}],
     "consensus": {...same keys..., "resolved", "decided_by", "reason"}}

No third-party imports: services pinned to older SDKs may vendor this file unchanged.
"""
import hashlib
import re
from typing import Any, Dict, Iterable, List, Optional

VERSION = 1

# Strictest first. Anything not listed is treated as the strictest (fail closed).
TIER_ORDER = [
    "GOVERNED_HUMAN_APPROVAL",
    "AUTONOMOUS_AIOPS_HOTFIX",
    "AUTONOMOUS_INFRASTRUCTURE_NODE",
    "AUTONOMOUS_K8S_RECON",
    "RULE_GOVERNED_PRIMITIVE",
]
SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
UNRESOLVED = "unresolved"
# An unclassified incident may be investigated (read-only recon) but never remediated automatically.
UNRESOLVED_TIER = "AUTONOMOUS_K8S_RECON"

# Which source decides the classification when several are trusted (first wins)
CLASS_AUTHORITY = ["human", "ashtadhyayi", "cnn"]

_OPINION_KEYS = ("fault_class", "gana_key", "primary_root", "primary_action", "ci_class",
                 "governance_tier", "severity", "confidence", "matched_triggers")

# ── normalization (same rules as Dhruv's DNA signature) ─────────────────────────────────────────────
_NOISE = [
    (re.compile(r"\[?\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?\]?"), " "),
    (re.compile(r"\b(info|debug|warning|warn|error|critical)\s*:\s*", re.I), " "),
    # quoted resource paths (prompt names, URLs, file paths): one missing-resource fault, not one per name
    (re.compile(r"(['\"])[^'\"\s]*/[^'\"\s]*\1"), r"\1<path>\1"),
    (re.compile(r"(['\"])[\w.-]+(?::[\w.-]+)+\1"), r"\1<id>\1"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "<email>"),
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b"), "<ip>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<id>"),
    (re.compile(r"\b(?:[A-Z]+-)*(?:INC|REF|MSG|CHG|TASK)-[A-Z0-9-]+\b", re.I), "<ref>"),
    (re.compile(r"\b[0-9a-f]{10,}\b", re.I), "<id>"),
    (re.compile(r"\b\d{3,}\b"), "<n>"),
    (re.compile(r"(discovered|unnamed)\s+(cnn\s+)?cluster\s*\d*", re.I), " "),
    (re.compile(r"(?:-\s*)?\berror signature\s*:\s*", re.I), " "),
    (re.compile(r"^\s*(primary classification match|model confidence score)\s*:\s*", re.I), ""),
]


def normalize(text: Any) -> str:
    t = str(text or "").strip()
    for rx, rep in _NOISE:
        t = rx.sub(rep, t)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s<>:/.,()'\[\]_-]", " ", t)).strip().lower()


def error_signature(error_lines: Iterable[Any], max_lines: int = 3) -> str:
    """Normalized, de-duplicated fault text. Classifier bookkeeping lines are not part of the fault."""
    seen, out = set(), []
    for line in error_lines or []:
        raw = str(line or "")
        if re.match(r"\s*(primary classification match|model confidence score)\s*:", raw, re.I):
            continue
        n = normalize(raw)
        if n and n not in seen:
            seen.add(n)
            out.append(n)
        if len(out) >= max_lines:
            break
    return " ; ".join(out)


def fingerprint(canonical_id: str, signature: str) -> str:
    h = hashlib.sha1(f"{(canonical_id or '').lower()}|{signature}".encode()).hexdigest()
    return f"sig:{h[:16]}"


def incident_id(fp: str, prefix: str = "INC") -> str:
    """Stable, human-sized id from a fingerprint: the same fault keeps the same id across runs/processes."""
    return f"{prefix}-{fp.split(':', 1)[-1][:8].upper()}"


# ── ordering helpers ────────────────────────────────────────────────────────────────────────────────
def tier_rank(tier: Optional[str]) -> int:
    t = str(tier or "").upper()
    return TIER_ORDER.index(t) if t in TIER_ORDER else 0  # unknown -> strictest


def strictest_tier(*tiers: Optional[str]) -> str:
    known = [t for t in tiers if t]
    if not known:
        return TIER_ORDER[0]
    best = min(known, key=tier_rank)
    return best.upper() if best.upper() in TIER_ORDER else TIER_ORDER[0]


def highest_severity(*sevs: Optional[str]) -> Optional[str]:
    known = [s.upper() for s in sevs if s and s.upper() in SEVERITY_ORDER]
    return min(known, key=SEVERITY_ORDER.index) if known else None


# ── evidence: when does a text match count? (one rule for Ashtadhyayi and Dhruv) ───────────────────
# Words that say nothing about WHAT failed: log levels and generic log vocabulary.
WEAK_TRIGGERS = {
    "info", "debug", "warning", "warn", "error", "critical", "trace", "log", "logs", "message",
    "response", "request", "call", "calls", "data", "structured", "result", "status", "failed", "failure",
    "fail", "service", "api", "check", "host", "system", "event", "returning", "final", "from", "address",
    "state", "router", "level", "handshake", "fallback", "return", "tier", "template", "profile", "match",
    "matched", "resolution", "most", "recent", "last", "traceback", "during", "across", "while", "fetching",
    # logfmt / structured-log field names and their stock values (Loki: org_id=fake): format, not fault
    "ts", "time", "timestamp", "caller", "msg", "err", "addr", "org_id", "orgid", "fake", "traceid", "trace_id",
    "spanid", "span_id", "component", "logger", "query", "code", "desc", "requests", "processing", "try",
}

# Class names that say "we don't know" (resolved=true, but the class itself is a placeholder). Same rule as
# Dhruv's lineage check: an opinion naming one of these is never trusted, whatever words it matched.
CATCHALL_CLASS = re.compile(r"(^|_)(unknown|unidentified|generic|unclassified|default|samanya|sāmānya|"
                            r"discovered_cluster|cluster_\d+)(_|$)", re.IGNORECASE)


def is_catchall(*names: Any) -> bool:
    return any(n and CATCHALL_CLASS.search(str(n)) for n in names)

# A classifier opinion needs at least this many distinct meaningful words before it is trusted: the corpus
# triggers are single words, and one word ('state' in "state router fallback") is a coincidence, not a class.
# A matched multi-word phrase counts on its own.
MIN_MEANINGFUL_TRIGGERS = 2


def whole_term(term: str, text: str) -> bool:
    """`term` as a whole word/phrase: not inside a longer word, a hyphenated id, a dotted module path
    ('guardianhub' in 'tenant-service.guardianhub.clients') or a URL path."""
    return re.search(r"(?<![\w./-])" + re.escape(term) + r"(?![\w/-]|\.\w)", text or "") is not None


def judge_triggers(triggers: Iterable[Any], text: str = "", entity_hint: str = "",
                   extra_weak: Iterable[str] = (), min_meaningful: int = MIN_MEANINGFUL_TRIGGERS,
                   class_names: Iterable[Any] = ()) -> Dict[str, Any]:
    """{'trusted', 'meaningful', 'reason'} for the words a classifier matched on. `class_names` (gaṇa key,
    root, fault pattern): a catch-all class is never trusted."""
    catchall = [str(n) for n in (class_names or ()) if is_catchall(n)]
    if catchall:
        return {"trusted": False, "meaningful": [], "reason": f"catch-all class {catchall[0]!r} is not a classification"}
    trig = [str(t).lower().strip() for t in (triggers or []) if str(t).strip()]
    if not trig:
        return {"trusted": False, "meaningful": [], "reason": "no matched words"}
    weak = WEAK_TRIGGERS | {w.lower() for w in extra_weak}
    entity = {w for w in re.split(r"[^a-z0-9]+", str(entity_hint or "").lower()) if w}
    low = str(text or "").lower()
    fragments = [x for x in trig if low and not whole_term(x, low)]
    meaningful = list(dict.fromkeys(x for x in trig if x not in weak and x not in entity and x not in fragments))
    if len(meaningful) >= max(1, int(min_meaningful)) or any(" " in x for x in meaningful):  # a phrase is specific
        return {"trusted": True, "meaningful": meaningful, "reason": f"matched {meaningful}"}
    if meaningful:
        return {"trusted": False, "meaningful": meaningful,
                "reason": f"only {len(meaningful)} specific word(s) {meaningful}; needs >= {min_meaningful}"}
    return {"trusted": False, "meaningful": [],
            "reason": f"matched only generic words, the entity name or identifier fragments {trig}"}


# ── verdict lifecycle ───────────────────────────────────────────────────────────────────────────────
def new_verdict(canonical_id: str, error_lines: List[Any], namespace: Optional[str] = None,
                ci_class: Optional[str] = None, id_prefix: str = "INC") -> Dict[str, Any]:
    sig = error_signature(error_lines)
    fp = fingerprint(canonical_id, sig)
    return {
        "v": VERSION,
        "fingerprint": fp,
        "incident_id": incident_id(fp, id_prefix),
        "entity": {"canonical_id": canonical_id, "namespace": namespace, "ci_class": ci_class},
        "evidence": {"signature": sig, "error_lines": [str(e) for e in (error_lines or [])][:10]},
        "opinions": [],
        "consensus": {},
    }


def add_opinion(verdict: Dict[str, Any], source: str, *, trusted: bool, reason: str = "",
                **fields: Any) -> Dict[str, Any]:
    """Record one stage's view. A stage replaces only its own earlier opinion, never another's."""
    op = {"source": source, "trusted": bool(trusted), "reason": reason}
    op.update({k: v for k, v in fields.items() if k in _OPINION_KEYS and v not in (None, "", [])})
    verdict["opinions"] = [o for o in verdict.get("opinions", []) if o.get("source") != source] + [op]
    verdict["consensus"] = consensus(verdict)
    return verdict


def opinion(verdict: Optional[Dict[str, Any]], source: str) -> Optional[Dict[str, Any]]:
    for o in (verdict or {}).get("opinions", []):
        if o.get("source") == source:
            return o
    return None


def consensus(verdict: Dict[str, Any]) -> Dict[str, Any]:
    ops = verdict.get("opinions", [])
    trusted = [o for o in ops if o.get("trusted")]
    trusted.sort(key=lambda o: CLASS_AUTHORITY.index(o["source"]) if o["source"] in CLASS_AUTHORITY else 99)
    decider = trusted[0] if trusted else None
    entity_ci = (verdict.get("entity") or {}).get("ci_class")
    out = {
        "resolved": decider is not None,
        "decided_by": decider["source"] if decider else None,
        # Tier/severity come from the trusted opinions (strictest/highest among them). With nothing trusted
        # the incident is unresolved: investigate only (recon), at the highest severity anyone reported.
        "governance_tier": (strictest_tier(*(o.get("governance_tier") for o in trusted)) if trusted
                            else UNRESOLVED_TIER),
        "severity": highest_severity(*(o.get("severity") for o in (trusted or ops))),
        "ci_class": (decider or {}).get("ci_class") or entity_ci,
    }
    if decider:
        for k in ("fault_class", "gana_key", "primary_root", "primary_action", "confidence", "matched_triggers"):
            if decider.get(k) is not None:
                out[k] = decider[k]
        out["reason"] = decider.get("reason") or f"classified by {decider['source']}"
    else:
        out["fault_class"] = UNRESOLVED
        out["reason"] = "; ".join(f"{o['source']}: {o.get('reason') or 'not trusted'}" for o in ops) or "no opinions"
    return out


def summary(verdict: Optional[Dict[str, Any]]) -> str:
    """One log line every stage prints identically, so the three logs read the same."""
    v = verdict or {}
    c = v.get("consensus") or {}
    ops = ",".join(f"{o['source']}{'✓' if o.get('trusted') else '✗'}" for o in v.get("opinions", []))
    cls = c.get("gana_key") or c.get("fault_class") or UNRESOLVED
    return (f"[VERDICT] {v.get('incident_id')} {v.get('fingerprint')} | entity={(v.get('entity') or {}).get('canonical_id')}"
            f" | class={cls} | action={c.get('primary_action')} | ci={c.get('ci_class')} | tier={c.get('governance_tier')}"
            f" | sev={c.get('severity')} | by={c.get('decided_by')} | opinions=[{ops}]")
