#!/usr/bin/env bash
# Abre un issue si el último commit tiene 45 días o más: a los 60 sin actividad, GitHub
# desactiva la actualización diaria. Un solo aviso por cada periodo de inactividad.
set -euo pipefail

LIMIT=45
last=$(git log -1 --format=%ct)
days=$(( ($(date +%s) - last) / 86400 ))
echo "Días desde el último commit: $days"
[ "$days" -ge "$LIMIT" ] || exit 0

title="La actualización diaria del blog se va a desactivar por inactividad"
since=$(date -u -d "@$last" +%Y-%m-%d)
found=$(gh issue list --repo "$GITHUB_REPOSITORY" --state all --search "created:>=$since" \
  --json title --jq "[.[] | select(.title == \"$title\")] | length")
if [ "$found" -gt 0 ]; then
  echo "Ya se avisó"
  exit 0
fi

gh issue create --repo "$GITHUB_REPOSITORY" --assignee "$GITHUB_REPOSITORY_OWNER" --title "$title" \
  --body "Han pasado $days días desde el último commit. A los 60 sin actividad, GitHub desactiva las tareas programadas y los artículos del blog dejarán de actualizarse.

Para evitarlo basta con subir cualquier commit. Si ya se ha desactivado, se reactiva en Actions > Actualizar desde el blog > Enable workflow."
