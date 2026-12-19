#!/bin/zsh
cd "${0:A:h}/ikemen"
xattr -dr com.apple.quarantine . 2>/dev/null || true
chmod +x ./Ikemen_GO_MacOS
./Ikemen_GO_MacOS -AppleMagnifiedMode YES
