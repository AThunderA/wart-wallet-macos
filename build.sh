set -e
export PYINSTALLER_CONFIG_DIR="$PWD/pycache"
python -m PyInstaller --noconfirm --windowed --osx-bundle-identifier local.wart.desktop --icon brand/circle_yellow.png --add-data brand:brand --onedir --name Wart --add-binary Verify:. --add-binary Touch:. --add-binary signer.dylib:. --add-data secp/COPYING:Licenses --hidden-import qrcode.image.pil wallet.py > build.log 2>&1
codesign --verify --strict dist/Wart.app
plutil -replace CFBundleShortVersionString -string 5.1.1 dist/Wart.app/Contents/Info.plist
plutil -replace CFBundleVersion -string 52 dist/Wart.app/Contents/Info.plist
codesign --force --sign - dist/Wart.app
codesign --verify --deep --strict dist/Wart.app
archive="dist/Wart-Beta5.1.1-arm64.zip"
ditto -c -k --norsrc --noextattr --keepParent dist/Wart.app "$archive"
check=$(mktemp -d)
trap 'rm -rf "$check"' EXIT
ditto -x -k "$archive" "$check"
codesign --verify --deep --strict "$check/Wart.app"
diff -qr --no-dereference dist/Wart.app "$check/Wart.app"
mkdir "$check/Applications"
ditto "$check/Wart.app" "$check/Applications/Wart.app"
codesign --verify --deep --strict "$check/Applications/Wart.app"
"$check/Applications/Wart.app/Contents/MacOS/Wart" --check-install
