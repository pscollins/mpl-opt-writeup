#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LATEX_DIR="$SCRIPT_DIR/latex"
OUTPUT_DIR="$SCRIPT_DIR/outputs"
OUTPUT_PDF="$OUTPUT_DIR/thesis.pdf"

make -C "$LATEX_DIR" clean
make -C "$LATEX_DIR"

mkdir -p "$OUTPUT_DIR"
cp "$LATEX_DIR/solution.pdf" "$OUTPUT_PDF"

echo "Published $OUTPUT_PDF"
