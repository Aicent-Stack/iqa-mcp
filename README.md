# iqa-mcp

[![PyPI](https://img.shields.io/pypi/v/iqa-mcp)](https://pypi.org/project/iqa-mcp/)
[![License](https://img.shields.io/pypi/l/iqa-mcp)](https://github.com/Aicent-Stack/iqa-mcp/blob/main/LICENSE)
[![self-test](https://github.com/Aicent-Stack/iqa-mcp/actions/workflows/self-test.yml/badge.svg)](https://github.com/Aicent-Stack/iqa-mcp/actions/workflows/self-test.yml)
[![M8ven Score](https://m8ven.ai/badge/mcp/aicent-stack/iqa-mcp)](https://m8ven.ai/mcp/aicent-stack/iqa-mcp?s=readme)

The IQA attestation primitives — derived intent addressing and AE-128
envelope verification — exposed as Model Context Protocol tools, so any
MCP agent (Claude Desktop, Cline, your own client, an Uber-style MCP
Gateway) can verify trust offline, fail-closed.

A thin, stateless wrapper around the published `iqa-org 1.4.0` reference
implementation. No network. No accounts. No key storage. No state.

**PyPI** · [iqa-mcp](https://pypi.org/project/iqa-mcp/) · Apache-2.0
**Spec** · [draft-li-rttp-iqa-addressing](https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing/) — revision -04, Independent Submission, in review
**Landing page** · [iqa.org/MCP/](https://iqa.org/MCP/)

---

## Current narrative — DOMAIN 5 · MCP TOOLS (LIVE)

The active line of this organization is the **RTTP & IQA two-pillar protocol**: **RTTP (`rttp://`)** derives an address and states an intent (IANA Provisional **CRI 27**); **IQA (`iqa://`)** carries offline-verifiable standing (IANA Provisional **CRI 28**). `rttp` resolves where & when; `iqa` states whether — and where the two agree, action begins. The combined specification is [`draft-li-rttp-iqa-addressing-04`](https://datatracker.ietf.org/doc/html/draft-li-rttp-iqa-addressing-04) (54 pp., 2026-12-20, TXT sha256 `c2df169d67bf7a0688c5fbd1a2fac852511639f33d2e52b3863536792d678992`), an Independent Submission under ISE review, not an IETF standard. Revision -03 (44 pp., 2026-11-21) remains a submitted historical snapshot.

Version 1.0.4 of `iqa-mcp` is the LIVE horizontal tool layer: four stateless primitives (`derive_route_shard`, `parse_envelope`, `verify_envelope`, `published_vector`) that let any MCP agent derive an intent address and verify an AE-128 envelope offline, fail-closed. The other vertical scenarios extend the same base with a root-authorized `xxx/*` scoped Ed25519 key delegated by an Organ Authorization credential; the current public scoped credentials are at [azuli.com/materials/index.json](https://azuli.com/materials/index.json) (root fingerprint `f8374788dde0036a`, root epoch `2026-12`). The [AZULI open root verification station](https://azuli.com/verify) recomputes the four steps of any scoped receipt from public bytes without signing, grading, or callbacks. This is a demonstration sample, not an operated business, and asserts no standardization, adoption, or joint ownership.

---

## Why

Agent platforms are converging on MCP as the tool-calling layer, at
industrial scale. What none of them standardize is trust semantics:
what intent is being addressed, and whether the counterparty holds
standing — verifiable without a network call. These four tools make
that layer native to any MCP agent.

## Install

Requires Python ≥ 3.11.

```bash
# from PyPI — installs the `iqa-mcp` console command
pip install iqa-mcp

# launcher equivalents — same `iqa-mcp` command, they fetch and wrap the Python package above
npm install -g iqa-mcp        # or run once: npx iqa-mcp
cargo install iqa-mcp

# or run from source
pip install "iqa-org>=1.4.0" "mcp>=2"
python server.py            # stdio transport
```

All three install paths end at the same `iqa-mcp` command; the MCP client configuration below works unchanged for any of them.

MCP client configuration (Claude Desktop / Cline style):

```json
{
  "mcpServers": {
    "iqa": {
      "command": "iqa-mcp"
    }
  }
}
```

(From source, use `"command": "python", "args": ["/path/to/server.py"]`
instead.)

---

## Tools

| Tool | Input | Returns | Key needed |
|---|---|---|---|
| `derive_route_shard` | authority string | `SHA-256(authority)[0:16]` hex — the derived, action-independent intent address; caller supplies lowercase US-ASCII canonical authority (`intent.pillar.root`), no URI syntax check | no |
| `parse_envelope` | AE-128 frame hex | structural decode: version, lease, shard, organ, nonce, standing — fails closed on every layout rule | no |
| `verify_envelope` | frame hex + organ key | full verification: constant-time HMAC-SHA256 over the whole 128-byte frame (attestation zeroed) + lease check. REJECT is a result, not an error | yes (caller-supplied) |
| `published_vector` | — | the published AE128-VECTOR-1 (authority, test key, frame hex — see [iqa-org](https://github.com/Aicent-Stack/iqa-org)) for byte-for-byte self-test | — |

## Try it in thirty seconds

```text
published_vector                                       -> AE128-VECTOR-1: authority + test key + frame hex
parse_envelope(frame)                                  -> standing radiant · nonce 1 · lease_expiry 1798761600
verify_envelope(frame, key, check_lease=False)          -> PASS (archival mode)
verify_envelope(flipped_frame, key, check_lease=False)  -> REJECT (HMAC mismatch)
```

The tamper line is the point: tampering is not detected by anyone
watching — the frame simply stops verifying, offline, for any verifier,
forever.

`published_vector()` returns AE128-VECTOR-1 with `lease_expiry = 1798761600`
(2027-01-01T00:00:00Z). Because `verify_envelope` defaults to
`check_lease=True`, a default call rejects the frame once that lease passes;
reproduction uses `check_lease=False` (draft-04 sec. 6.5 archival evidence
axis), so the seven-step self-test is unaffected by vector lease expiry.

## Self-test

```bash
# installed from PyPI — runs against the iqa-mcp console script
python -m test_mcp

# or from a source checkout — runs against ./server.py
python test_mcp.py
# [PASS] 1 · list_tools        -> 4 tools
# [PASS] 2 · derive_route_shard -> 5c378581f92754d0bc88adaed84b7c5a
# [PASS] 3 · published_vector   -> f3b2a1c4.pillar.example
# [PASS] 4 · parse_envelope     -> standing radiant
# [PASS] 5 · verify_envelope    -> [PASS] radiant · nonce 1
# [PASS] 6 · tampered frame     -> REJECT (HMAC mismatch)
# [PASS] 7 · malformed hex      -> REJECT
# ALL 7/7 PASS
```

---

## Design invariants

Inherited from the schemes:

- **Zero-parser** — fixed offsets, no TLV, no heap-shaped parsing.
- **Fail-closed** — malformed input is a REJECT result, never a
  normalised partial answer.
- **Offline** — verification needs the frame, the key, and a hash
  function. Nothing else.
- **Stateless** — the server stores nothing; the organ key is passed per
  call by the client and never persisted.

## What this is not

Stated plainly, because evidence tooling that oversells is just
marketing:

- **Not real-time governance.** Gateways and policy engines decide in
  the moment; this server proves after the fact. The two compose; neither
  replaces the other.
- **Not a delegation authority.** Delegation semantics (scoped seal keys
  and Organ Authorization credentials, draft-04 sec. 8.2.1/8.2.2) are
  specified by the schemes and exercised by vertical scenario runtimes;
  this MCP server neither issues nor verifies scoped credentials, performs
  no revocation or epoch checks, and stores no keys.
- **Not a key custodian.** The organ key never touches this server's
  state; verification is caller-supplied, per call. Never pass a
  production organ key through a host you do not control — whoever sees
  the key holds the verification power.
- **Not a benchmark.** The demos at iqa.org execute real WebCrypto in
  the browser; this server wraps the same published primitives.

---

## Status

- **Published on PyPI**: <https://pypi.org/project/iqa-mcp/> —
  current version in the badge above.
- **Transport**: stdio, plus a hosted streamable-HTTP endpoint at
  <https://mcp.iqa.org/> (MCP server URL: `https://mcp.iqa.org/mcp` —
  stateless, rate-limited, no session, no keys stored; landing page:
  <https://mcp.iqa.org/>). The tools are stateless, so hosting adds
  no custody. Calling `verify_envelope` on a hosted endpoint transmits
  `organ_key` to that host; pass production keys only to hosts you control.
- **Underlying schemes**: `rttp` and `iqa-org` 1.4.0 (PyPI / npm / crates.io —
  three registries, six byte-verified artifacts, byte-exact vectors, offline self-test;
  source at [`URI/V1.4.0`](https://github.com/Aicent-Stack/iqa-org/tree/main/URI/V1.4.0),
  signed bytes at [iqa.org/downloads/#packages](https://iqa.org/downloads/#packages)).
- **Specification**: `draft-li-rttp-iqa-addressing` — Independent
  Submission, in review.

## Sister repositories

- **[iqa-org](https://github.com/Aicent-Stack/iqa-org)** — the reference
  implementation (addressing, envelope, verification).
- **[rttp](https://github.com/Aicent-Stack/rttp)** — the addressing
  scheme: design notes and open questions.
- **[Organization discussions](https://github.com/orgs/Aicent-Stack/discussions)** —
  start-here map and cross-repo threads.

---

## Public record

Everything this tool wraps is public and checkable — no asking us:

- **Landing page**: <https://iqa.org/MCP/>
- **Public record, dated**: <https://iqa.org/brief/>
- **Live demos — the audit chain this tool joins**:
  <https://iqa.org/demo/compare/> · <https://iqa.org/demo/delegation/>
- **Whitepaper**: <https://iqa.org/whitepaper/> (also at rttp.com/whitepaper)
- **Internet-Draft**: draft-li-rttp-iqa-addressing — Independent
  Submission, in review
- **The library this server wraps**: iqa-org 1.4.0 on PyPI (and npm / crates.io;
  1.4.0 aligns the scheme-text reading to draft-04 with no wire or vector byte change),
  byte-exact vectors, offline self-test — archive at
  [iqa.org/downloads/#packages](https://iqa.org/downloads/#packages)

---

## Status update — revision -02 (2026-11-01)

Historical note: superseded by the -04 and 1.0.4 alignment sections below.

The specification reference above is now:

> **`draft-li-rttp-iqa-addressing` — revision -02** (40 pp.,
> 2026-11-01), Independent Submission, in review:
> https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing/

Three -02 sections map directly onto these tools:

* **§6 — the trust lease.** `verify_envelope` checks the AE-128 frame's
  embedded `lease_expiry` against the receiver's clock (or caller-supplied
  `now`); an expired lease is a REJECT result — fail-closed, in line with
  the section's normative rule that an expired answer MUST be refused.
  The 120-second value appears both as the current deployment lease window
  noted in -04 §6.1 (configurable) and as the `iqa.attest` JSON replay skew
  window; this MCP server hard-codes no window and reads the frame's
  embedded `lease_expiry` (see 1.0.4 release alignment below).
* **§8 — the closed refusal vocabulary.** These tools fail closed with
  a rejection reason on malformed or unverifiable frames; the five-value
  closed refusal vocabulary, its priority order and grant references of
  §8.1/§8.2 are defined at the consumer/checker layer and are not emitted
  by these four primitives.
* The attestation envelope these tools parse and verify is specified as
  a normative wire format in **§7** of the I-D; `parse_envelope` and
  `verify_envelope` implement exactly that layout (fixed offsets, HMAC
  over the whole frame with the attestation field zeroed).

Nothing about the tools, their inputs, or their self-test output
changes; this is a specification-pointer update only.

## Status update — revision -03 (2026-11-21)

Historical note: superseded by the -04 and 1.0.4 alignment sections below.

The specification reference above is now:

> **`draft-li-rttp-iqa-addressing` — revision -03** (44 pp.,
> 2026-11-21), Independent Submission, in review:
> https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing/

Revision -03 preserves the section numbering of -02, so the three
mappings above (§6 lease, §7 wire formats, §8 refusal vocabulary) carry
over unchanged; -03 adds clarifications to the response semantics and
anchors the organ names as roles of the addressing model, neither of
which changes any tool input or output. The tools still ship the
published AE128-VECTOR-1 and the same seven-step self-test.

## Status update — revision -04 (2026-12-20)

The specification reference above is now:

> **`draft-li-rttp-iqa-addressing` — revision -04** (54 pp.,
> 2026-12-20), Independent Submission, in review:
> https://datatracker.ietf.org/doc/html/draft-li-rttp-iqa-addressing-04
> TXT sha256 `c2df169d67bf7a0688c5fbd1a2fac852511639f33d2e52b3863536792d678992`.

Revision -04 preserves the section numbering of -02/-03, so the three
mappings in the -02 status update (sec. 6 lease, sec. 7 wire formats,
sec. 8 refusal vocabulary) carry over unchanged; the closed refusal set
and its priority order are unchanged. -04 adds sec. 6.5 sealed records,
sec. 8.2.1/8.2.2 scoped seal keys and Organ Authorization credentials,
and sec. 11.3 a requested refusal-reason registry. No tool input or
output changes. Revision -03 (44 pp., 2026-11-21) remains a submitted
historical snapshot. For the current -04 contract, including the
lease/evidence axis split and the exact scope of failure reporting, see
1.0.4 release alignment below.

## 1.4.0 release alignment (2026-12-28)

The underlying `rttp` and `iqa-org` reference lines are published at 1.4.0 across
PyPI, npm and crates.io (six byte-verified artifacts), aligned with draft-04 with
no wire or vector byte change; the `iqa-mcp` tools, their inputs, outputs and
seven-step self-test are unchanged, and `iqa-mcp` advances to 1.0.4 with its dependency floor raised to `iqa-org>=1.4.0`.
See [iqa.org/downloads/#packages](https://iqa.org/downloads/#packages) for the
signed bytes and [`URI/V1.4.0`](https://github.com/Aicent-Stack/iqa-org/tree/main/URI/V1.4.0)
for the archived source tree.

## 1.0.4 release alignment (2026-12-29)

`iqa-mcp` 1.0.4 aligns the package metadata and stated baseline with
`draft-li-rttp-iqa-addressing-04` and `iqa-org` / `rttp` 1.4.0:
`pyproject.toml` requires `iqa-org>=1.4.0`, and the server docstring and
description name the 1.4.0 reference implementation. The four tools, their
inputs and outputs, AE128-VECTOR-1 and the seven-step self-test are unchanged.

The verification contract separates integrity from time: `verify_envelope` with
`check_lease=True` checks the AE-128 frame's embedded `lease_expiry` at an
inclusive boundary (PASS at `L`, REJECT at `L+1`), declared here as the
deployment convention required by draft-04 §6.1; `now` may be supplied by
the caller for offline replay, and `check_lease=False` is archival integrity
mode under §6.5. That frame lease is distinct from the 120-second
JSON attestation replay window (`check_freshness`) on the `iqa.attest` surface
and from consumer-layer `verdict.lease_until` values; see the field-level
[receipt-interchange v0.2 cross-check](https://github.com/Aicent-Stack/interchange/blob/main/receipt-interchange/mapping-v0.2.md).
Verification establishes integrity under the supplied `organ_key` only; a
trusted binding between that key and an operator is outside the signature.

## License

Apache-2.0 — © RTTP & IQA Organization
