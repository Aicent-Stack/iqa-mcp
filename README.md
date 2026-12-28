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

The active line of this organization is the **RTTP & IQA two-pillar protocol**: **RTTP (`rttp://`)** derives an address and states an intent (IANA Provisional **CRI 27**); **IQA (`iqa://`)** carries offline-verifiable standing (IANA Provisional **CRI 28**). `rttp` resolves where & when; `iqa` states whether — and where the two agree, action begins. The combined specification is [`draft-li-rttp-iqa-addressing-04`](https://datatracker.ietf.org/doc/html/draft-li-rttp-iqa-addressing-04) (54 pp., 2026-12-20, TXT sha256 `c2df169d67bf7a0688c5fbd1a2fac852511639f33d2e52b3863536792d678992`), an Independent Submission under ISE review, not an IETF standard. Revision -03 (44 pp., 2026-11-21) remains a submitted historical snapshot; IANA status is submitted · Provisional · under review.

Version 1.0.3 of `iqa-mcp` is the LIVE horizontal tool layer: four stateless primitives (`derive_route_shard`, `parse_envelope`, `verify_envelope`, `published_vector`) that let any MCP agent derive an intent address and verify an AE-128 envelope offline, fail-closed. The other vertical scenarios extend the same base with a root-authorized `xxx/*` scoped Ed25519 key delegated by an Organ Authorization credential (root fingerprint `f8374788dde0036a`, root epoch `2026-12`); the five public credentials are at [azuli.com/materials/index.json](https://azuli.com/materials/index.json). The [AZULI open root verification station](https://azuli.com/verify) recomputes the four steps of any scoped receipt from public bytes without signing, grading, or callbacks. This is a demonstration sample, not an operated business, and asserts no standardization, adoption, or joint ownership.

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
pip install "iqa-org>=1.3.2" "mcp>=2"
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
| `derive_route_shard` | authority string | `SHA-256(authority)[0:16]` hex — the derived, action-independent intent address | no |
| `parse_envelope` | AE-128 frame hex | structural decode: version, lease, shard, organ, nonce, standing — fails closed on every layout rule | no |
| `verify_envelope` | frame hex + organ key | full verification: constant-time HMAC-SHA256 over the whole 128-byte frame (attestation zeroed) + lease check. REJECT is a result, not an error | yes (caller-supplied) |
| `published_vector` | — | the published AE128-VECTOR-1 (authority, test key, frame hex — see [iqa-org](https://github.com/Aicent-Stack/iqa-org)) for byte-for-byte self-test | — |

## Try it in thirty seconds

```text
published_vector            -> AE128-VECTOR-1: authority + test key + frame hex
parse_envelope(frame)       -> standing radiant · nonce 1 · lease unexpired
verify_envelope(frame, key) -> PASS
flip one byte of standing   -> REJECT (HMAC mismatch)
```

That last line is the point: tampering is not detected by anyone
watching — the frame simply stops verifying, offline, for any verifier,
forever.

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
- **Not a delegation scheme.** v1.3.x intentionally specifies no
  delegation semantics — see the draft's honest-boundary notes.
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
  no custody.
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

The specification reference above is now:

> **`draft-li-rttp-iqa-addressing` — revision -02** (40 pp.,
> 2026-11-01), Independent Submission, in review:
> https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing/

Three -02 sections map directly onto these tools:

* **§6 — the trust lease.** `verify_envelope` performs its lease check
  against the verifier's own clock; deployments use 120 seconds,
  configurable. An expired lease is a REJECT result — fail-closed, in
  line with the section's normative rule that an expired answer MUST be
  refused.
* **§8 — the closed refusal vocabulary with grant references.**
  REJECT results are asked to surface the reason as one of the five
  closed-set values (`evidence_binding_mismatch`, `evidence_expired`,
  `authority_not_determined`, `authority_revoked`,
  `operation_not_permitted`) plus a grant reference, so that agents
  across different MCP clients see the same refusal words for the same
  failure.
* The attestation envelope these tools parse and verify is specified as
  a normative wire format in **§7** of the I-D; `parse_envelope` and
  `verify_envelope` implement exactly that layout (fixed offsets, HMAC
  over the whole frame with the attestation field zeroed).

Nothing about the tools, their inputs, or their self-test output
changes; this is a specification-pointer update only.

## Status update — revision -03 (2026-11-21)

The specification reference above is now:

> **`draft-li-rttp-iqa-addressing` — revision -03** (44 pp.,
> 2026-11-21), Independent Submission, in review:
> https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing//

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
> https://datatracker.ietf.org/doc/draft-li-rttp-iqa-addressing/
> TXT sha256 `c2df169d67bf7a0688c5fbd1a2fac852511639f33d2e52b3863536792d678992`.

Revision -04 preserves the section numbering of -02/-03, so the three
mappings in the -02 status update (sec. 6 lease, sec. 7 wire formats,
sec. 8 refusal vocabulary) carry over unchanged; the closed refusal set
and its priority order are unchanged. -04 adds sec. 6.5 sealed records,
sec. 8.2.1/8.2.2 scoped seal keys and Organ Authorization credentials,
and sec. 11.3 a requested refusal-reason registry. No tool input or
output changes. Revision -03 (44 pp., 2026-11-21) remains a submitted
historical snapshot.

## 1.4.0 release alignment (2026-12-28)

The underlying `rttp` and `iqa-org` reference lines are published at 1.4.0 across
PyPI, npm and crates.io (six byte-verified artifacts), aligned with draft-04 with
no wire or vector byte change; the `iqa-mcp` tools, their inputs, outputs and
seven-step self-test are unchanged, and this package remains at 1.0.3.
See [iqa.org/downloads/#packages](https://iqa.org/downloads/#packages) for the
signed bytes and [`URI/V1.4.0`](https://github.com/Aicent-Stack/iqa-org/tree/main/URI/V1.4.0)
for the archived source tree.

## License

Apache-2.0 — © RTTP & IQA Organization
