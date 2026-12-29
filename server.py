"""iqa-mcp -- the IQA attestation primitives, exposed as MCP tools.

A thin, stateless wrapper around the published ``iqa-org`` reference
implementation (v1.4.0). Every tool runs offline: no network, no
accounts, no key storage. Fail-closed: malformed input is a REJECT
result, never a normalised partial answer.

Tools
-----
derive_route_shard(authority)
    SHA-256(authority), first 16 bytes, lowercase hex -- the derived,
    action-independent intent address (draft-04 sec. 4.4).
parse_envelope(envelope_hex)
    Structural decode of one AE-128 frame. No key needed; fails closed
    on every layout rule of draft-04 sec. 7.2.
verify_envelope(envelope_hex, organ_key, now, check_lease)
    Full AE-128 verification: constant-time HMAC over the whole frame
    (attestation zeroed) plus the lease check. REJECT is a result.
published_vector()
    The published AE128-VECTOR-1 (authority, test key, lease, frame
    hex) so any MCP client can reproduce [PASS] byte for byte.

Run
---
    python server.py          # stdio transport
"""

import json
import math
from datetime import datetime, timezone

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from iqa import envelope
from iqa.envelope import (
    VECTOR_1_AUTHORITY,
    VECTOR_1_FRAME_HEX,
    VECTOR_1_KEY,
    VECTOR_1_LEASE,
    VECTOR_1_NONCE,
    VECTOR_1_ORGAN,
    VECTOR_1_STANDING,
    vector_1_frame,
)

mcp = MCPServer(
    "iqa",
    title="iqa attestation tools",
    description="Offline, fail-closed IQA attestation primitives: derived intent addressing and AE-128 envelope verification, wrapping the published iqa-org 1.4.0 reference implementation.",
)

# Every tool here is pure local computation: no environment mutation, no
# network, no external entities, deterministic output. One shared annotation
# block states that contract to MCP clients and directories in machine-
# readable form (MCP spec: tool annotations).
_ANN = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)


def _decode_hex(envelope_hex: str) -> bytes:
    if not isinstance(envelope_hex, str):
        raise envelope.EnvelopeError("envelope must be a hex string")
    cleaned = envelope_hex.strip().lower().replace(" ", "").replace("\n", "")
    try:
        raw = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise envelope.EnvelopeError(f"invalid hex: {exc}") from exc
    return raw


def _frame_json(frame: dict) -> str:
    out = dict(frame)
    out["intent_shard"] = out["intent_shard"].hex()
    out["attestation"] = out["attestation"].hex()
    return json.dumps(out, indent=2)


@mcp.tool(annotations=_ANN, description="Derive the ROUTE_SHARD / intent shard for an authority: SHA-256 of the exact authority string, first 16 bytes, lowercase hex. Deterministic, offline, action-independent (draft-04 sec. 4.4). No lookup, no registry, no network call. Caller supplies the lowercase US-ASCII canonical authority (intent.pillar.root); no URI syntax check is performed.")
def derive_route_shard(authority: str) -> str:
    """Derive the ROUTE_SHARD / intent shard for an authority."""
    if not isinstance(authority, str):
        return json.dumps({"ok": False, "reject": f"authority must be a string, got {type(authority).__name__}"})
    try:
        return envelope.intent_shard_hex(authority)
    except envelope.EnvelopeError as exc:
        return json.dumps({"ok": False, "reject": str(exc)})


@mcp.tool(annotations=_ANN, description="Structural decode of one AE-128 attestation envelope (128 bytes, hex). No organ key needed. Fails closed on every layout rule of draft-04 sec. 7.2; does not compare the lease against a clock. Malformed input is never normalised into a partial result.")
def parse_envelope(envelope_hex: str) -> str:
    """Structural decode of one AE-128 attestation envelope (128 bytes, hex). No organ key needed. Fails closed on every layout rule of draft-04 sec. 7.2; does not compare the lease against a clock. Malformed input is never normalised into a partial result."""
    try:
        frame = envelope.parse(_decode_hex(envelope_hex))
    except envelope.EnvelopeError as exc:
        return json.dumps({"ok": False, "reject": str(exc)})
    return json.dumps({"ok": True, "frame": json.loads(_frame_json(frame))}, indent=2)


@mcp.tool(annotations=_ANN, description="Full AE-128 verification (draft-04 sec. 7.2): constant-time HMAC-SHA256 over the whole 128-byte frame with the attestation field zeroed, plus the optional lease check. organ_key is the organ's shared test/deployment key (this server is stateless and stores nothing). REJECT is a result, not an error: a flipped byte anywhere breaks the MAC. check_lease=False is archival integrity mode; a trusted binding between organ_key and an operator is established outside the signature.")
def verify_envelope(envelope_hex: str, organ_key: str, now=None, check_lease: bool = True) -> str:
    """Full AE-128 verification (draft-04 sec. 7.2): constant-time HMAC-SHA256 over the whole 128-byte frame with the attestation field zeroed, plus the optional lease check. organ_key is the organ's shared test/deployment key (this server is stateless and stores nothing). REJECT is a result, not an error: a flipped byte anywhere breaks the MAC. check_lease=False is archival integrity mode; a trusted binding between organ_key and an operator is established outside the signature."""
    try:
        raw = _decode_hex(envelope_hex)
    except envelope.EnvelopeError as exc:
        return json.dumps({"ok": False, "reject": str(exc)})
    if now is not None and (isinstance(now, bool) or not isinstance(now, (int, float))
                            or (isinstance(now, float) and not math.isfinite(now))):
        return json.dumps({"ok": False, "reject": f"now must be a finite unix timestamp number, got {type(now).__name__}"})
    if not isinstance(check_lease, bool):
        return json.dumps({"ok": False, "reject": f"check_lease must be a boolean, got {type(check_lease).__name__}"})
    if not isinstance(organ_key, str) or not organ_key:
        return json.dumps({"ok": False, "reject": "organ_key must be a non-empty string"})
    try:
        key = organ_key.encode("ascii")
    except UnicodeEncodeError:
        return json.dumps({"ok": False, "reject": "organ_key must be US-ASCII"})
    ok, reason, frame = envelope.verify(raw, key, now=now, check_lease=check_lease)
    if not ok:
        return json.dumps({"ok": False, "reject": reason})
    out = json.loads(_frame_json(frame))
    try:
        out["lease_expiry_iso"] = datetime.fromtimestamp(
            out["lease_expiry"], timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, OSError, ValueError):
        pass
    return json.dumps({"ok": True, "reason": reason, "frame": out}, indent=2)


@mcp.tool(annotations=_ANN, description="Return AE128-VECTOR-1, the published conformance vector (draft-04 sec. 7.2.1): the example authority, the documented test organ key, the lease, and the full 128-byte frame as hex. Feed these into verify_envelope with check_lease=False and you must get [PASS] -- byte for byte, offline (archival mode; the frame lease may have expired).")
def published_vector() -> str:
    """Return AE128-VECTOR-1, the published conformance vector (draft-04 sec. 7.2.1): the example authority, the documented test organ key, the lease, and the full 128-byte frame as hex. Feed these into verify_envelope with check_lease=False and you must get [PASS] -- byte for byte, offline (archival mode; the frame lease may have expired)."""
    return json.dumps({
        "authority": VECTOR_1_AUTHORITY,
        "organ_key": VECTOR_1_KEY.decode("ascii"),
        "lease_expiry": VECTOR_1_LEASE,
        "standing": VECTOR_1_STANDING,
        "organ": VECTOR_1_ORGAN,
        "nonce": VECTOR_1_NONCE,
        "frame_hex": VECTOR_1_FRAME_HEX,
        "expected": "verify_envelope(frame_hex, organ_key, check_lease=False) -> [PASS] standing=radiant (archival mode; see lease_expiry)",
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
