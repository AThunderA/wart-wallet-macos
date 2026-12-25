set -e
export PYINSTALLER_CONFIG_DIR="$PWD/pycache"
python -m PyInstaller --noconfirm --windowed --osx-bundle-identifier local.wart.desktop --icon brand/circle_yellow.png --add-data brand:brand --onedir --name Wart --add-binary Verify:. --add-binary Touch:. --add-binary signer.dylib:. --add-data secp/COPYING:Licenses --hidden-import qrcode.image.pil wallet.py > build.log 2>&1
codesign --verify --strict dist/Wart.app
plutil -replace CFBundleShortVersionString -string 4.9.0 dist/Wart.app/Contents/Info.plist
plutil -replace CFBundleVersion -string 49 dist/Wart.app/Contents/Info.plist
codesign --force --sign - dist/Wart.app
codesign --verify --deep --strict dist/Wart.app
