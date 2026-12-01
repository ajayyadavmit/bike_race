#!/bin/bash
# Builds BikeRacing.app and BikeRacing.dmg. Run this ON A MAC (needs hdiutil).
set -e
cd "$(dirname "$0")"

if [[ "$(uname)" != "Darwin" ]]; then
  echo "This script must be run on macOS (it uses hdiutil to create the .dmg)."
  exit 1
fi

echo "==> Creating virtual environment"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Building BikeRacing.app"
rm -rf build dist BikeRacing.spec
pyinstaller --noconfirm --windowed \
  --name "BikeRacing" \
  --osx-bundle-identifier "com.example.bikeracing" \
  bike_racing.py

echo "==> Creating BikeRacing.dmg"
rm -rf dmg_staging BikeRacing.dmg
mkdir dmg_staging
cp -R dist/BikeRacing.app dmg_staging/
ln -s /Applications dmg_staging/Applications
hdiutil create -volname "Bike Racing" \
  -srcfolder dmg_staging -ov -format UDZO BikeRacing.dmg
rm -rf dmg_staging

echo ""
echo "Done! Your installer is: $(pwd)/BikeRacing.dmg"
echo "Open it and drag BikeRacing into Applications."
