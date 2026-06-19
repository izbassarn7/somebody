#!/usr/bin/env bash
# Downloads the factual data sources. Run from the project root.
set -euo pipefail
mkdir -p bot/data

echo "makemeahanzi (character breakdown + etymology)..."
curl -sL "https://raw.githubusercontent.com/skishore/makemeahanzi/master/dictionary.txt" \
  -o bot/data/mmah.txt

echo "CC-CEDICT (dictionary)..."
# Primary source: https://www.mdbg.net/chinese/dictionary?page=cc-cedict (cedict_ts.u8)
# If unavailable, a mirror bundles it:
git clone --depth 1 https://github.com/johnheroy/node-cc-cedict.git /tmp/_cedict
cp /tmp/_cedict/src/cc-cedict.txt bot/data/cedict.u8
rm -rf /tmp/_cedict

echo
echo "Tatoeba example sentences (download manually, not scriptable here):"
echo "  https://tatoeba.org/en/downloads  ->  Mandarin Chinese - English pairs"
echo "  save the tab-delimited file as bot/data/tatoeba_cmn_eng.tsv"
echo
echo "HSK 1-4 word lists: grab an open list from GitHub and load by level."
echo "Done (except Tatoeba + HSK lists)."
