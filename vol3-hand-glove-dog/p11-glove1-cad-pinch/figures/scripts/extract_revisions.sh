#!/bin/sh
# Extract the pinned glove1 revisions used by the tk2026p11 figures.
#
#   GLOVE1=<glove1 clone> P11_REV_ROOT=<empty folder> sh figures/scripts/extract_revisions.sh
#
# Each revision is a plain `git archive` of one commit (the clone is not
# modified). The `.sha` file is checked by p11common.use_revision().
set -eu
: "${GLOVE1:?set GLOVE1 to a glove1 clone}"
: "${P11_REV_ROOT:?set P11_REV_ROOT to an output folder}"
for pair in \
    r10:f1538f1e50cb9153cdbec9f66ffd6dfbfe0cb1fa \
    r11:3239eae86a50729f56b10dacf679a745a91454bd \
    r12:9564dd1256281814a8017023471710ed089365e1; do
  rev=${pair%%:*}
  sha=${pair#*:}
  mkdir -p "$P11_REV_ROOT/$rev"
  git -C "$GLOVE1" archive "$sha" | tar -x -C "$P11_REV_ROOT/$rev"
  printf '%s\n' "$sha" > "$P11_REV_ROOT/$rev/.sha"
done
