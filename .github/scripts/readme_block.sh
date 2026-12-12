#!/bin/bash
# Print the first fenced code block that follows a line in a Markdown file, with the
# fence's own indentation removed (so blocks nested in list items come out runnable).
#   readme_block.sh <file> <line, exactly as written>
# Exits non-zero if the line or its block is missing, so a renamed section fails CI
# instead of running nothing.
set -euo pipefail
file=${1:?markdown file}
heading=${2:?heading line}
awk -v h="$heading" '
    $0 == h                       { found = 1; next }
    found && !open && /^[ \t]*```/ { open = 1; match($0, /^[ \t]*/); indent = RLENGTH; next }
    open && /^[ \t]*```/          { done = 1; exit }
    open                          { print substr($0, indent + 1) }
    END                           { exit done ? 0 : 1 }
' "$file" || { echo "error: no code block under '$heading' in $file" >&2; exit 1; }
