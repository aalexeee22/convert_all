#!/bin/sh
# Face pachetul pentru Linux sau Mac în pachet/. Se rulează pe sistemul pentru care vrei pachetul.
set -e
cd "$(dirname "$0")"
VENV="${CONVERTALL_VENV:-backend/.venv-$(uname -s)}"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet -r backend/requirements.txt "pyinstaller>=6.22"
(cd frontend && npm install --no-audit --no-fund && npm run build)
"$VENV/bin/python" -m PyInstaller --noconfirm --log-level WARN --distpath pachet \
  --workpath "${TMPDIR:-/tmp}/convertall-build" impachetare/convert_all.spec
if [ -d pachet/ConvertAll ]; then
  cp user_manual.md pachet/ConvertAll/
fi
echo "Gata. Pachetul este în folderul pachet."
