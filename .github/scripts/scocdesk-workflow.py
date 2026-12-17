#!/usr/bin/env python3
"""Aplică personalizările SCOCdesk peste .github/workflows/flutter-build.yml din upstream.

Rulează după fiecare merge cu RustDesk: ia fișierul upstream și reaplică
aceleași modificări, în loc să rezolvăm conflictele de mână.

    git checkout --theirs .github/workflows/flutter-build.yml   # (sau upstream/<tag>)
    python3 .github/scripts/scocdesk-workflow.py

Numele fișierelor rămân cele din upstream (rustdesk-*) pe tot parcursul build-ului;
jobul final `rename-release-assets` le redenumește în SCOCdesk-* în release.
Se schimbă doar numele binarelor, care vin din branding (SCOCdesk.exe, SCOCdesk.app).
"""
import re
import sys
from pathlib import Path

P = Path(".github/workflows/flutter-build.yml")
s = P.read_text(encoding="utf-8")
if "scocdesk-workflow.py" in s:
    sys.exit("flutter-build.yml e deja personalizat")


def sub(old, new, count=None):
    global s
    n = s.count(old)
    if n == 0 or (count is not None and n != count):
        sys.exit(f"Ancoră negăsită ({n}x, aștept {count}): {old!r}")
    s = s.replace(old, new)


# 1. Marcaj + permisiuni (release-ul se publică din workflow)
sub("\nenv:\n", "\n# SCOCdesk: personalizat de .github/scripts/scocdesk-workflow.py\npermissions:\n  contents: write\n\nenv:\n", 1)

# 2. Patch-ul de branding/server după fiecare checkout cu submodule
PATCH_STEP = """
      - name: Patch ScocDesk server config
        env:
          SCOCDESK_PRESET_PWD_HASH: ${{ secrets.SCOCDESK_PRESET_PWD_HASH }}
          SCOCDESK_PRESET_PWD_SALT: ${{ secrets.SCOCDESK_PRESET_PWD_SALT }}
        shell: bash
        run: bash .github/scripts/patch-scocdesk.sh
"""
lines = s.split("\n")
out = []
inserted = 0
for i, line in enumerate(lines):
    out.append(line)
    if line == "          submodules: recursive":
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if nxt.strip():
            sys.exit(f"Checkout la linia {i + 1} are alte chei după submodules")
        out.extend(PATCH_STEP.rstrip("\n").split("\n"))
        inserted += 1
s = "\n".join(out)
if inserted < 10:
    sys.exit(f"Doar {inserted} checkout-uri găsite")

# 3. Bridge-ul primește secretele (pentru patch)
sub("    uses: ./.github/workflows/bridge.yml\n", "    uses: ./.github/workflows/bridge.yml\n    secrets: inherit\n", 1)

# 4. Windows flutter: binarul se numește SCOCdesk.exe
sub('(& ".\\rustdesk\\rustdesk.exe" --version', '(& ".\\rustdesk\\SCOCdesk.exe" --version', 1)
sub("-f ../../rustdesk/ -e rustdesk.exe -l 11", "-f ../../rustdesk/ -e SCOCdesk.exe -l 11", 1)
sub("-f ../../rustdesk/ -o . -e ../../rustdesk/rustdesk.exe", "-f ../../rustdesk/ -o . -e ../../rustdesk/SCOCdesk.exe", 1)
sub("python preprocess.py --arp -d ../../rustdesk\n", 'python preprocess.py --arp -d ../../rustdesk --app-name SCOCdesk -m "SCOC"\n', 1)
sub("mv ./rustdesk-msi-template/rustdesk.exe ./rustdesk-msi-template/RDAPPNAM.exe", "mv ./rustdesk-msi-template/SCOCdesk.exe ./rustdesk-msi-template/RDAPPNAM.exe", 1)

# 5. Windows sciter (32-bit)
sub("mv ./target/release/rustdesk.exe ./Release/rustdesk.exe", "mv ./target/release/rustdesk.exe ./Release/SCOCdesk.exe", 1)
sub('(& ".\\Release\\rustdesk.exe" --version', '(& ".\\Release\\SCOCdesk.exe" --version', 1)
sub("-f ../../Release/ -e rustdesk.exe -l 11", "-f ../../Release/ -e SCOCdesk.exe -l 11", 1)
sub("-f ../../Release/ -o . -e ../../Release/rustdesk.exe", "-f ../../Release/ -o . -e ../../Release/SCOCdesk.exe", 1)

# 6. macOS: aplicația se numește SCOCdesk.app
sub("Contents/MacOS/RustDesk --version", "Contents/MacOS/SCOCdesk --version", 1)
sub("RustDesk.app", "SCOCdesk.app")

# 7. Fără Linux ARMv7 sciter (nu-l folosim; pica la emularea QEMU)
s, n = re.subn(
    r"\n          - \{\n              arch: armv7,\n              target: armv7-unknown-linux-gnueabihf,\n(?:              [^\n]*\n)*?            \}",
    "",
    s,
    count=1,
)
if n != 1:
    sys.exit("Nu găsesc intrarea armv7 din build-rustdesk-linux-sciter")

# 8. La final: redenumește fișierele din release în SCOCdesk-*
s = s.rstrip("\n") + """

  # SCOCdesk: redenumește fișierele publicate (rustdesk-* -> SCOCdesk-*).
  # Rulează și dacă unele build-uri au picat, ca release-ul să rămână consistent.
  rename-release-assets:
    if: ${{ always() && inputs.upload-artifact }}
    needs:
      - build-for-windows-flutter
      - build-for-windows-sciter
      - build-for-macOS
      - publish_unsigned
      - publish-signed-update-metadata
      - build-rustdesk-ios
      - build-rustdesk-android
      - build-rustdesk-android-universal
      - build-rustdesk-linux
      - build-rustdesk-linux-riscv64
      - build-rustdesk-linux-sciter
      - build-appimage
      - build-flatpak
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - name: Rename release assets
        env:
          GH_TOKEN: ${{ github.token }}
          REPO: ${{ github.repository }}
        shell: bash
        run: |
          set -euo pipefail
          id=$(gh api "repos/$REPO/releases/tags/$TAG_NAME" --jq .id)
          assets=$(gh api --paginate "repos/$REPO/releases/$id/assets" --jq '.[] | "\\(.id) \\(.name)"')
          echo "$assets" | while read -r asset name; do
            case "$name" in
              rustdesk-*) new="SCOCdesk-${name#rustdesk-}" ;;
              rustdesk.sbom.json) new="SCOCdesk.sbom.json" ;;
              *) continue ;;
            esac
            # O rulare anterioară poate să fi lăsat deja un fișier cu numele nou: îl înlocuim.
            existing=$(echo "$assets" | awk -v n="$new" '$2 == n { print $1 }')
            if [ -n "$existing" ]; then
              echo "replace existing $new"
              gh api -X DELETE "repos/$REPO/releases/assets/$existing"
            fi
            echo "$name -> $new"
            gh api -X PATCH "repos/$REPO/releases/assets/$asset" -f name="$new" >/dev/null
          done
"""
P.write_text(s, encoding="utf-8")
print(f"OK: {inserted} pași de patch, binare redenumite, armv7 sciter scos, job de redenumire adăugat")
