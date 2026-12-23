---
name: ci-budget
description: Konventionen für GitHub-Actions-Verbrauch in CASOON-Repos — private Repos prüfen lokal (opi, `verify`-Script) und fahren CI nur bei Tags, öffentliche Repos dürfen CI nach Best Practice auf PR/Push fahren. Enthält ein Prüfskript, das Workflows eines oder aller Repos gegen die Regeln testet. Nutzen beim Anlegen/Ändern einer Workflow-Datei unter .github/workflows, beim Aufsetzen eines neuen Repos, wenn Actions-Minuten knapp werden oder wenn geprüft werden soll, ob Repos die CI-Konventionen einhalten.
---

# CI-Budget

Actions-Minuten kosten nur in **privaten** Repos (Pro: 3.000 Min./Monat inklusive).
macOS-Runner zählen **10×**, Windows **2×**, jeder Job wird auf volle Minuten
aufgerundet. Ein Tauri-Repo mit OS-Matrix auf jedem Push hat im September 2026
allein ~1.200 Min./Woche verbraucht — das Kontingent eines Monats in drei Tagen.

Daraus die Grundregel: **In privaten Repos ist die lokale Prüfung verbindlich, CI
ist der Release-Nachweis.** In öffentlichen Repos läuft CI kostenlos und darf
nach Best Practice auf jedem PR laufen.

## Private Repos

### Ablauf

| Wann | Was | Wo |
|---|---|---|
| vor dem Commit | `opi --check commit` (Lint, Format, Typen, Secrets — schnell) | lokal |
| vor dem Push | `opi verify` — spiegelt die Ubuntu-Jobs der CI | lokal |
| vor dem Release | `opi --check release` (alles + sauberer Tree + ungetaggte Version) und `opi verify` | lokal |
| Release | `git tag vX.Y.Z && git push origin vX.Y.Z` | CI: volle Matrix inkl. macOS/Windows |
| Bedarf dazwischen | `gh workflow run ci.yml` | CI, manuell |

### Regeln

1. **CI-Workflows triggern nur auf `push: tags` und `workflow_dispatch`** — kein
   `pull_request`, kein Push auf Branches.
   ```yaml
   on:
     push:
       tags: ["v*"]
     workflow_dispatch:
   ```
2. **macOS/Windows nur in Tag- oder Dispatch-Workflows.** Die OS-Matrix bleibt
   erhalten, sie läuft nur seltener.
3. **Keine Bot-Commit-Workflows auf Push** (z. B. `update-badges.yml`, das nach
   jedem Push README-Badges committet). Das Skript wird lokales Script
   (`"badges": "bash scripts/update-badges.sh"`) und der Workflow entfällt.
4. **Deploy-Workflows** (Name/Datei enthält deploy, pages, publish) dürfen auf
   Push nach `main` laufen — Deployment ist kein Test. Pflicht dann: `paths`-Filter,
   nur Ubuntu, `concurrency`.
5. **Automationen** (nur `schedule`/`workflow_dispatch`) sind erlaubt, `schedule`
   höchstens täglich.
6. **Jeder Job hat `timeout-minutes`** — der Default von 360 Minuten macht aus
   einem hängenden Test sechs Stunden Verbrauch.
7. **Lokales Gegenstück existiert:** `package.json` hat ein `verify`-Script mit
   Eintrag in `scripts-info`, damit opi es beschriftet listet. Reine Cargo-Repos
   ohne `package.json`: `scripts/verify.sh` (ein vorhandenes `check.sh` zählt auch).

### `verify`-Script

Es führt aus, was die Ubuntu-Jobs der CI prüfen — projekteigene Checks
(`cargo xtask validate`, `verify:no-mock`, E2E) eingeschlossen. Das gehört in
`verify`, weil `opi --check` nur die erkannten Standard-Werkzeuge (Biome, tsc,
cargo fmt/clippy/test, Secrets …) fährt, keine projekteigenen Scripts.

```json
{
  "scripts": {
    "verify": "cargo xtask validate && pnpm -r check && pnpm --filter app build && cargo clippy --workspace --all-targets && cargo test --workspace"
  },
  "scripts-info": {
    "verify": "Prüft lokal, was die CI beim Release prüft (vor jedem Push)"
  }
}
```

Nicht lokal abbildbar (Windows-/macOS-spezifisches Verhalten, MSRV mit anderer
Toolchain) bleibt dem Tag-Lauf überlassen. Das ist der bewusste Tausch.

Optional als harter Schutz: ein `pre-push`-Hook (`.githooks/pre-push` mit
`opi verify`, aktiviert per `git config core.hooksPath .githooks`). Nicht
Standard, weil er pro Clone eingerichtet werden muss.

## Öffentliche Repos

Minuten sind frei, also Best Practice:

- `pull_request` plus `push: branches: [main]` (nicht `push` ohne Filter — sonst
  läuft jeder PR-Commit doppelt).
- `concurrency` mit `cancel-in-progress: true` auf PR-/Push-Workflows.
- OS-Matrix auf PRs ist in Ordnung.
- `timeout-minutes` empfohlen.

## Prüfen

```bash
# lokale Checkouts (Sichtbarkeit wird per gh aus dem Remote gelesen)
python3 ~/.claude/skills/ci-budget/scripts/audit.py ~/GitHub/<repo-a> ~/GitHub/<repo-b>

# alle nicht archivierten Repos eines Owners, direkt über die GitHub-API
python3 ~/.claude/skills/ci-budget/scripts/audit.py --owner casoon
```

`ERROR` verletzt eine Regel oben, `WARN` ist eine Empfehlung. Exit-Code 1 bei
mindestens einem `ERROR`. Das Skript braucht `gh` (eingeloggt) und PyYAML.

Den tatsächlichen Verbrauch zeigt die Billing-Seite oder, ohne `user`-Scope,
eine Hochrechnung aus `repos/{r}/actions/runs/{id}/jobs` (Joblaufzeit
aufgerundet × OS-Faktor).

## Beim Umstellen eines Repos

- Kommentare in Workflows sind oft Begründungen (`plan/…`, ADRs) — erhalten.
- Release-/Installer-Workflows, die schon tag-getriggert sind, nicht anfassen.
- Test-Fixtures mit `paths`-Filter (z. B. ein Probe-Workflow, der PR-Checks
  erzeugen soll) bleiben auf `pull_request` — das Audit meldet sie nur als WARN.
- Wenn ein Repo seine Governance ausdrücklich auf CI stützt ("maschinelle
  Prüfung ersetzt Review"), erst nachfragen statt umstellen.
- Arbeitsbaum vorher prüfen: nur die Workflow-Dateien und `package.json`
  committen, fremde uncommittete Änderungen liegen lassen.
- Wird ein privates Repo aus einem öffentlichen Template erzeugt
  (astro-v7-template …), erbt es dessen PR-/Push-Trigger — direkt nach dem
  Scaffold umstellen.
