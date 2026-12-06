#!/usr/bin/env bash
set -euo pipefail

PY="$(command -v python3 || command -v python)"

"$PY" - <<'PYEOF'
from pathlib import Path

p = Path("libs/hbb_common/src/config.rs")
if not p.exists():
    raise SystemExit(f"Missing {p}; did submodules checkout?")

s = p.read_text(encoding="utf-8")

old_srv = 'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];'
new_srv = 'pub const RENDEZVOUS_SERVERS: &[&str] = &["desk.scoc.ro"];'

old_key = 'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";'
new_key = 'pub const RS_PUB_KEY: &str = "EADzaV96WgqcFZQBD5NjlGq7ui1lwgv0SCmtL1qhULo=";'

if new_srv not in s:
    assert old_srv in s, f"Could not find {old_srv!r} in {p}"
    s = s.replace(old_srv, new_srv, 1)

if new_key not in s:
    assert old_key in s, f"Could not find {old_key!r} in {p}"
    s = s.replace(old_key, new_key, 1)

p.write_text(s, encoding="utf-8")
print("Patched libs/hbb_common/src/config.rs for desk.scoc.ro")
PYEOF
