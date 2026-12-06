#!/usr/bin/env bash
set -euo pipefail

PY="$(command -v python3 || command -v python)"

"$PY" - <<'PYEOF'
import json
import os
from pathlib import Path

p = Path("libs/hbb_common/src/config.rs")
if not p.exists():
    raise SystemExit(f"Missing {p}; did submodules checkout?")

s = p.read_text(encoding="utf-8")

old_srv = 'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];'
new_srv = 'pub const RENDEZVOUS_SERVERS: &[&str] = &["desk.scoc.ro"];'

old_key = 'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";'
new_key = 'pub const RS_PUB_KEY: &str = "EADzaV96WgqcFZQBD5NjlGq7ui1lwgv0SCmtL1qhULo=";'

old_default = '    pub static ref DEFAULT_SETTINGS: RwLock<HashMap<String, String>> = Default::default();'
new_default = (
    '    pub static ref DEFAULT_SETTINGS: RwLock<HashMap<String, String>> = '
    'RwLock::new(HashMap::from([("api-server".to_owned(), "https://desk.scoc.ro".to_owned())]));'
)

if new_srv not in s:
    assert old_srv in s, f"Could not find {old_srv!r} in {p}"
    s = s.replace(old_srv, new_srv, 1)

if new_key not in s:
    assert old_key in s, f"Could not find {old_key!r} in {p}"
    s = s.replace(old_key, new_key, 1)

if new_default not in s:
    assert old_default in s, f"Could not find {old_default!r} in {p}"
    s = s.replace(old_default, new_default, 1)

pwd_hash = os.environ.get("SCOCDESK_PRESET_PWD_HASH", "").strip()
pwd_salt = os.environ.get("SCOCDESK_PRESET_PWD_SALT", "").strip()
if pwd_hash and pwd_salt:
    old_hard = '    pub static ref HARD_SETTINGS: RwLock<HashMap<String, String>> = Default::default();'
    new_hard = (
        '    pub static ref HARD_SETTINGS: RwLock<HashMap<String, String>> = RwLock::new(HashMap::from([\n'
        f'        ("password".to_owned(), {json.dumps(pwd_hash)}.to_owned()),\n'
        f'        ("salt".to_owned(), {json.dumps(pwd_salt)}.to_owned()),\n'
        '    ]));'
    )
    if '("password".to_owned(),' not in s:
        assert old_hard in s, f"Could not find {old_hard!r} in {p}"
        s = s.replace(old_hard, new_hard, 1)
    print("Injected preset password hash into HARD_SETTINGS.")

p.write_text(s, encoding="utf-8")
print("Patched libs/hbb_common/src/config.rs for desk.scoc.ro + api-server")
PYEOF
