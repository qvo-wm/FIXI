"""CPE parsing and normalisation.

VDB is purl-first: every matchable row is keyed by a purl locator, and CPE
support exists so a scan that only knows a CPE (appliances, firmware, OS
products, CycloneDX components carrying a ``cpe`` field and no purl) can still
reach those rows. That makes CPE a *lookup* concern, and the failure mode is
always the same one the OS rounds kept finding: the string a scanner hands us
is not the string the store wrote, so the row is unreachable.

The regex this replaces (``vdb.lib.CPE_FULL_REGEX``) accepted exactly one
spelling — a 13-component CPE 2.3 name whose components contain no colons —
and returned empty strings for everything else, so an unparseable CPE searched
for vendor ``""`` and matched nothing, silently. Measured against the shipped
database, every one of these returned zero rows while the equivalent canonical
name returned matches:

* ``cpe:/a:apache:http_server:2.4.49``          - a CPE 2.2 URI
* ``cpe:2.3:a:apache:http_server:2.4.49``       - a 2.3 name, trailing
  wildcards omitted (both forms are common in CycloneDX ``cpe`` fields)
* ``cpe:2.3:a:Apache:HTTP_Server:2.4.49:*:...`` - CPE 2.3 well-formed names
  are case-insensitive per NIST IR 7695 §5.3.2
* ``cpe:2.3:a:apache:http-server:2.4.49:*:...`` - ``-`` where NVD writes ``_``

and the colon rule is also a *store* bug: ``[^:]+`` splits on an escaped
``\\:`` inside a product name, so ``ibm:sterling_connect\\:express_adapter_for_
sterling_b2b_integrator`` stored the name ``sterling_connect`` and left the
rest of the product sitting in the version bound
(``vers:ibm/<=express_adapter_for_sterling_b2b_integrator|>=5.2.0.00|...``).

Both CPE versions are specified as a fixed-order component list, so the parser
is a splitter that honours the ``\\`` escape, not a regex.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

# CPE 2.3 formatted-string components, in specification order (NIST IR 7695
# §6.2.2). CPE 2.2 URIs carry a prefix of the same list.
CPE23_COMPONENTS: Tuple[str, ...] = (
    "part",
    "vendor",
    "product",
    "version",
    "update",
    "edition",
    "language",
    "sw_edition",
    "target_sw",
    "target_hw",
    "other",
)
CPE22_COMPONENTS: Tuple[str, ...] = (
    "part",
    "vendor",
    "product",
    "version",
    "update",
    "edition",
    "language",
)

# A component that says "any" or "not applicable" carries no lookup value.
_WILDCARDS = frozenset(("*", "-", "", "ANY", "NA"))


def split_escaped(value: str, sep: str = ":") -> List[str]:
    """Split on ``sep`` while honouring the CPE ``\\`` escape.

    ``sterling_connect\\:express`` is ONE component. The escape is kept in the
    output so callers can decide whether to unquote.
    """
    out: List[str] = []
    buf: List[str] = []
    escaped = False
    for ch in value:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\":
            buf.append(ch)
            escaped = True
            continue
        if ch == sep:
            out.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    out.append("".join(buf))
    return out


def unquote(value: str) -> str:
    """Remove CPE quoting: ``crypt\\:\\:secretbuffer`` -> ``crypt::secretbuffer``."""
    out: List[str] = []
    escaped = False
    for ch in value:
        if not escaped and ch == "\\":
            escaped = True
            continue
        out.append(ch)
        escaped = False
    # a dangling backslash, which NVD does emit (``crypt\\``)
    return "".join(out)


def parse(cpe: str) -> Dict[str, str] | None:
    """Parse a CPE 2.2 URI or a CPE 2.3 formatted string into its components.

    Missing trailing components default to ``*`` (the CPE "ANY" value), so a
    truncated name parses as the equivalent wildcard name instead of failing.
    Returns ``None`` only when the string is not a CPE at all.
    """
    if not cpe or not isinstance(cpe, str):
        return None
    text = cpe.strip()
    lowered = text.lower()
    if not lowered.startswith("cpe:"):
        return None
    if lowered.startswith("cpe:2.3:"):
        raw = split_escaped(text[len("cpe:2.3:") :])
        names = CPE23_COMPONENTS
    elif lowered.startswith("cpe:/"):
        raw = split_escaped(text[len("cpe:/") :])
        names = CPE22_COMPONENTS
    else:
        # "cpe:" with neither a 2.3 marker nor a 2.2 slash: treat the remainder
        # as a 2.2 component list, which is what such strings are in practice.
        raw = split_escaped(text[len("cpe:") :])
        names = CPE22_COMPONENTS
    parsed = {name: "*" for name in CPE23_COMPONENTS}
    for name, value in zip(names, raw):
        parsed[name] = value
    if parsed["vendor"] in ("*", "") and parsed["product"] in ("*", ""):
        return None
    return parsed


def is_wildcard(value: str) -> bool:
    return (value or "").strip() in _WILDCARDS


def normalize(value: str) -> str:
    """Canonical lookup form of a CPE vendor/product component.

    Lowercased (CPE 2.3 well-formed names are case-insensitive), unquoted, and
    with a dangling escape dropped — the same trailing backslash
    ``vdb.lib.cve.to_cve_affected`` strips when it writes the row.
    """
    return unquote((value or "").strip()).rstrip("\\").lower()


def separator_variants(value: str) -> List[str]:
    """``value`` plus its ``_``/``-`` spellings, most specific first.

    NVD writes a space as ``_`` (``http_server``); SBOM and vendor-supplied
    CPEs frequently use ``-``. Neither is derivable from the other, so the
    lookup proposes both rather than picking one.
    """
    out = [value]
    for alt in (value.replace("_", "-"), value.replace("-", "_")):
        if alt and alt not in out:
            out.append(alt)
    return out
