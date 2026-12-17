#!/usr/bin/env bash
# Windows only: make `python3` work in Git Bash, which every script and command in this project uses.
#
# A fresh Windows has a Microsoft Store placeholder called python3 that prints "Python was not found"
# instead of running Python, even after Python is installed from python.org. This writes a two-line
# helper, ~/bin/python3, that runs the real Python through the py launcher the python.org installer
# adds. Git Bash puts ~/bin first on its PATH, so the helper wins. Safe to run more than once; it does
# nothing when python3 already works or when this is not Windows.
set -e
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) ;;
  *) echo "Not Windows: nothing to do."; exit 0 ;;
esac

if python3 -c "import sys; assert sys.version_info >= (3, 10)" >/dev/null 2>&1; then
  echo "python3 already works: $(python3 --version 2>&1)"; exit 0
fi
if ! command -v py >/dev/null 2>&1; then
  echo "Python is not installed yet (no py launcher found)."
  echo "Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
  exit 1
fi
if ! py -3 -c "import sys; assert sys.version_info >= (3, 10)" >/dev/null 2>&1; then
  echo "Python 3.10 or newer is needed. Install the latest from https://www.python.org/downloads/ and run this again."
  exit 1
fi

mkdir -p "$HOME/bin"
printf '#!/usr/bin/env bash\nexec py -3 "$@"\n' > "$HOME/bin/python3"
chmod +x "$HOME/bin/python3"
hash -r
echo "Done: python3 now runs $("$HOME/bin/python3" --version 2>&1) via the py launcher ($HOME/bin/python3)."
echo "Restart Claude (or open a new Git Bash window) so it picks this up."
