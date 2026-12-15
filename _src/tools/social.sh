#!/bin/sh
# Regenerates _src/assets/social.png (1200x630, the first screen) from site/index.html with headless Chrome. Run the build first, then the build again to copy it.
cd "$(dirname "$0")/../.." && google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --force-dark-mode --window-size=1500,788 --force-device-scale-factor=0.8 --screenshot=_src/assets/social.png file://$PWD/site/index.html
