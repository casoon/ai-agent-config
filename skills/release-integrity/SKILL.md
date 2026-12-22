---
name: release-integrity
description: Konvention für überprüfbare Releases in CASOON-Repos — Rust-CLIs per dist (cargo-dist) mit Shell-/PowerShell-Installer für macOS, Linux und Windows, sonst Binaries (Rust, Tauri, Go) mit SHA256SUMS und signierter Build-Provenance-Attestation aus GitHub Actions, README-Abschnitt "Download verifizieren", npm-Pakete mit Provenance bzw. Trusted Publishing, crates.io per Trusted Publishing. Nutzen beim Anlegen oder Ändern eines Release-Workflows, beim Veröffentlichen von Binaries/npm-Paketen/Crates, beim Aufsetzen eines neuen Repos mit Release-Artefakten und beim Nachziehen alter Repos. NICHT für Actions-Verbrauch (→ ci-budget) und nicht für Changelog (→ keep-a-changelog).
---

# Release-Integrität

Ziel: Wer ein Binary oder Paket von CASOON lädt, kann prüfen, dass es aus dem
öffentlichen Quellstand auf GitHub gebaut wurde — nicht von einem lokalen Rechner.
Eine `.sha256` im selben Release schützt nur vor Übertragungsfehlern; wer das
Release manipulieren kann, tauscht auch den Hash. Erst die **Attestation**
(Sigstore, an den Workflow-Lauf gebunden) beweist die Herkunft.

Referenzimplementierung für Rust-CLIs: `broom` (`dist-workspace.toml`, `.github/workflows/publish-crates.yml`, README → Quick start). Alles andere mit Binaries: `opi`.

## Baukasten je nach Ausprägung

| Das Repo veröffentlicht … | Pflicht |
|---|---|
| Rust-CLI (Binary für Endnutzer) | **dist**, siehe „Rust-CLI mit dist“ — ersetzt eigenen Release-Workflow und eigenes `install.sh` |
| Binaries (GitHub Release), sonstige | Build in Actions, je Archiv `.sha256`, kombinierte `SHA256SUMS`, `actions/attest-build-provenance`, README-Abschnitt |
| Install-Skript (`install.sh`) | prüft den SHA-256 **vor** dem Installieren; bricht bei Abweichung ab |
| Crate | crates.io Trusted Publishing (`rust-lang/crates-io-auth-action`), Environment `crates-io` mit Required Reviewer |
| npm-Paket (öffentliches Repo) | Provenance (siehe unten) |
| npm-Paket mit nachgeladenem Binary | Downloader prüft SHA-256 gegen `SHA256SUMS` des gleichen Release-Tags |
| nichts davon (Webseite, Template) | nichts davon nötig |

## Rust-CLI mit dist

**Standard für jedes Rust-Repo, das ein Binary an Endnutzer ausliefert.** Wer ein Tool nutzen
will, soll kein Rust installieren müssen: ein Befehl für macOS/Linux, einer für Windows, beide
prüfen die Prüfsumme. dist (früher cargo-dist, `brew install cargo-dist`) erzeugt Workflow,
Installer, Prüfsummen und Attestation; der Workflow wird nicht von Hand gepflegt.

Nicht mit dist: Tauri-/Desktop-Apps (devmark, etasks), napi-Bibliotheken (runemark), Pakete mit
eigenem npm-Downloader (astro-post-audit). Die bleiben beim Abschnitt „Binaries“.


### Ablauf je Repo

1. Bestand lesen: `release.yml`, `install.sh`, README-Install, Doku (`docs/`, Projektseite
   `site/`), Stellen mit `install.sh`/`INSTALL_DIR` per `grep -rn` finden.
2. `dist-workspace.toml` anlegen (Vorlage unten), in `Cargo.toml` das Profil ergänzen
   (`[profile.dist]` mit `inherits = "release"`), dann `dist generate`. Das überschreibt
   `.github/workflows/release.yml`. **Ohne das Profil scheitert jeder Build-Job** mit
   „profile `dist` is not defined“ — nur `dist init` legt es an, `dist generate` nicht, und
   `dist plan` merkt es nicht (broom v0.2.2, erster Lauf).
3. crates.io-Publish aus dem alten Workflow in `.github/workflows/publish-crates.yml`
   verschieben (eigener Workflow auf `push: tags: ["v*"]`, Environment `crates-io`,
   `id-token: write`, Tag-gegen-Version-Prüfung). **Nicht** als dist-`publish-jobs`: der
   generierte Workflow vergibt oben nur `contents: write`, ein aufgerufener Workflow bekommt
   dann kein OIDC-Token.
4. Gab es ein `install.sh`, wird es zum Weiterleiter auf den Release-Installer (Vorlage
   unten), damit alte Links funktionieren.
5. README, Doku, Projektseite (alle Sprachen) auf die neuen Befehle umstellen, Zielverzeichnis
   und Umgebungsvariable korrigieren. CHANGELOG-Eintrag (**Install:**) mit Hinweis auf
   geändertes Zielverzeichnis.
6. Prüfen: `dist plan`, `dist build --artifacts=local --target aarch64-apple-darwin` (echter
   Build wie in CI), `cargo build --locked`, Seitenbuild, Changelog-Check.
7. Version anheben, Abschnitt im CHANGELOG, **Commit und Tag zusammen pushen** — die
   Installer-URLs zeigen auf `releases/latest`; bis das neue Release steht, laufen sie ins Leere.
8. Nach dem Lauf real prüfen: Installer ausführen (mit `<APP>_UNMANAGED_INSTALL` in ein
   temporäres Verzeichnis), Binary `--version`, `gh attestation verify` für ein Archiv. Erst
   dann im Tracking-Issue abhaken.
9. Scheitert der Lauf, bevor etwas veröffentlicht ist (kein GitHub-Release, crates.io-Job noch
   in der Freigabe): wartenden `Publish crate`-Lauf abbrechen, Fix committen, Tag löschen und
   auf den Fix neu setzen (`git push origin :refs/tags/vX.Y.Z`, `git tag -f`, Tag pushen).
   Ist schon etwas veröffentlicht, neue Patch-Version statt Tag verschieben.

### Vorlage `dist-workspace.toml`

```toml
[workspace]
members = ["cargo:."]

[dist]
cargo-dist-version = "0.34.0"   # aktuelle Version: dist --version
ci = "github"
installers = ["shell", "powershell"]
# gleiche Archivnamen wie bisher (<bin>-<target>.tar.gz)
unix-archive = ".tar.gz"
targets = [
    "aarch64-apple-darwin",
    "x86_64-apple-darwin",
    "aarch64-unknown-linux-musl",
    "x86_64-unknown-linux-musl",
    "aarch64-pc-windows-msvc",
    "x86_64-pc-windows-msvc",
]
install-path = "CARGO_HOME"     # nur für cargo-Subcommands, sonst siehe unten
install-updater = false
github-attestations = true

[dist.github-custom-runners]
aarch64-unknown-linux-musl = "ubuntu-24.04-arm"
# nativ statt cargo-xwin auf Linux: dort scheitert jeder C-Code (ring, libwebp, …)
aarch64-pc-windows-msvc = "windows-11-arm"
```

- **Zielverzeichnis:** `CARGO_HOME` (`~/.cargo/bin`) nur für `cargo-*`-Subcommands. Für alle
  anderen Tools `install-path = ["$XDG_BIN_HOME/", "~/.local/bin"]` — Nutzer ohne Rust haben
  kein `~/.cargo`.
- **Workspace:** `members` zeigt auf das Workspace-Root; Crates ohne auszulieferndes Binary
  bekommen `[package.metadata.dist] dist = false`.
- **Plattform fällt weg** (z. B. macfly nur macOS): Targets entsprechend kürzen und im README
  sagen, warum.
- **Nur Unix** (opi: `compile_error!` auf Nicht-Unix): Windows-Targets streichen und
  `installers = ["shell"]`, sonst bricht der Release-Lauf ab.
- **SBOM und `cargo auditable`:** `cargo-cyclonedx = true` und `cargo-auditable = true` statt
  eigener Schritte. Das SBOM (`<bin>.cdx.xml`) entsteht in einem globalen Job und wird bei der
  Standard-Attestation nicht erfasst; `github-attestations-phase = "host"` attestiert alle
  Release-Dateien (Archive, Installer, SBOM). Eine eigene SBOM-Attestation (`attest-sbom`, Prädikat
  CycloneDX) gibt es mit dist nicht mehr — Doku entsprechend anpassen.
- **`[package.metadata.binstall]`** in `Cargo.toml` auf die neuen Namen ziehen
  (`{ name }-{ target }{ archive-suffix }`, `bin-dir = "{ name }-{ target }/{ bin }{ binary-ext }"`).
- **Prüfschritte vor dem Release** (eigene Gates wie QA-Nachweise, Freigabe-Checks) lassen sich
  nicht ohne Weiteres in den generierten Workflow hängen: aufgerufene Workflows bekommen nur
  `contents: write`. Repos mit solchen Gates (auditmysite) zuerst einzeln entscheiden.
- Der Installer ändert `PATH` in der Shell-Konfiguration, wenn das Verzeichnis fehlt.
  `<APP>_UNMANAGED_INSTALL=<dir>` (App-Name groß, `-` → `_`) installiert woandershin, ohne
  `PATH` anzufassen; `<APP>_NO_MODIFY_PATH=1` lässt nur `PATH` in Ruhe.
- Die gemeinsame Prüfsummendatei heißt bei dist `sha256.sum`, nicht `SHA256SUMS`; die
  `.sha256` je Archiv bleiben. dists `.sha256` endet mit einer Leerzeile: `shasum -a 256 -c` meldet „1 line is
  improperly formatted“, sagt aber `OK` und prüft korrekt. `gh attestation verify` gibt ohne
  Terminal nichts aus; Erfolg ist Exit-Code 0 (oder `--format json`).
- dists Archive enthalten einen Ordner `<bin>-<target>/` mit Binary, README, LICENSE und
  CHANGELOG — Doku, die manuelles Entpacken beschreibt (`tar xzf … && mv <bin> …`), auf
  `mv <bin>-<target>/<bin> …` umstellen. Tabellen mit Archivnamen auf die neuen Targets
  (musl, Windows) bringen.
- **Windows arm64 immer auf `windows-11-arm`.** Ohne Eintrag baut dist das Target per
  cargo-xwin im Linux-Container; sobald eine Abhängigkeit C kompiliert (ring über rustls,
  libwebp), scheitert der Build mit `clang: error: no such file or directory: '/imsvc'`
  (imgen v0.4.3, erster Lauf). Reiner Rust-Code baut dort, darauf nicht verlassen.
- Windows lässt sich lokal per `cargo check --target x86_64-pc-windows-msvc` nicht prüfen,
  sobald C-Code dabei ist (ring, libwebp): es fehlen die MSVC-Header. Das klärt erst der
  Tag-Lauf; scheitert ein Windows-Target, wird nichts veröffentlicht (dist legt das Release
  erst an, wenn alle Builds durch sind) — Target streichen oder fixen, Tag neu setzen.
- Release-Notes holt dist aus dem CHANGELOG-Abschnitt der Version (Keep a Changelog passt).
- `release.yml` nie von Hand ändern: der Plan-Job bricht ab, wenn die Datei nicht mehr zu
  `dist generate` passt. Änderungen immer über `dist-workspace.toml`. Ein dist-Update heißt
  `cargo-dist-version` anheben und `dist generate`.
- Der Workflow läuft zusätzlich auf `pull_request` (nur der Plan-Job). In öffentlichen Repos in
  Ordnung; in **privaten** Repos `pr-run-mode = "skip"` setzen (→ ci-budget). Attestations
  brauchen in privaten Repos einen passenden Plan.

### README-Block

```markdown
Install a prebuilt binary on macOS or Linux (arm64 and x86_64):

    curl --proto '=https' --tlsv1.2 -LsSf https://github.com/casoon/<repo>/releases/latest/download/<bin>-installer.sh | sh

On Windows (x64 and arm64), in PowerShell:

    powershell -ExecutionPolicy Bypass -c "irm https://github.com/casoon/<repo>/releases/latest/download/<bin>-installer.ps1 | iex"

Both installers verify the SHA-256 checksum and put `<bin>` into `<dir>`, adding that
directory to `PATH` if it is missing. Set `<APP>_UNMANAGED_INSTALL=<dir>` to install into
another directory without touching `PATH`. To pin a release, replace `latest/download`
with `download/vX.Y.Z`.
```

Darunter wie bisher `cargo install` und der Absatz „Official binaries come only from …“ mit
`shasum -a 256 -c` und `gh attestation verify`.

### Vorlage Weiterleiter `install.sh`

```sh
#!/bin/sh
# Kept so older links keep working. Runs the installer that each release ships.
# <APP>_VERSION pins a release, e.g. v1.2.3 (default: latest).
set -eu
version="${<APP>_VERSION:-latest}"
if [ "$version" = "latest" ]; then
  url="https://github.com/casoon/<repo>/releases/latest/download/<bin>-installer.sh"
else
  url="https://github.com/casoon/<repo>/releases/download/${version}/<bin>-installer.sh"
fi
curl --proto '=https' --tlsv1.2 -LsSf "$url" | sh
```

## Binaries

Im Build-Job (pro Matrix-Target), nur bei Tags:

```yaml
permissions:
  contents: read
  id-token: write
  attestations: write
steps:
  # … Archiv bauen, "<name>.tar.gz" + "<name>.tar.gz.sha256" nach dist/ …
  - name: Attest build provenance
    if: startsWith(github.ref, 'refs/tags/')
    uses: actions/attest-build-provenance@v3
    with:
      subject-path: dist/*.tar.gz
```

Im Release-Job vor dem Upload: `cat ./*.tar.gz.sha256 > SHA256SUMS`.

- Eine kombinierte `SHA256SUMS` im Release-Job genügt, wenn alle Artefakte in einem Release-Job zusammenlaufen (Muster: auditmyvisitors, site-scraper). Laden getrennte OS-Jobs direkt ins Release (Tauri, Muster: etasks), liegt je Datei eine `.sha256` daneben — eine gemeinsame Datei würde sich überschreiben.
- Das Job-`permissions`-Feld ersetzt das Top-Level-Feld — `contents: read` nicht vergessen.
- `.sha256` im Format `hash  dateiname` (zwei Leerzeichen), damit `shasum -a 256 -c` funktioniert.
- Linux-Binaries als musl bauen, damit eines überall läuft.
- Die Zeile `--locked` bei `cargo build` bleibt Pflicht.
- Attestations in **privaten** Repos setzen einen passenden GitHub-Plan voraus; im Zweifel nur öffentliche Repos.

## README-Abschnitt (unter Install)

Kurz, englisch wie der Rest des READMEs, ohne Angstmache:

> Official binaries come only from the GitHub releases of `casoon/<repo>` — built
> there by the release workflow, never on a developer machine. To verify a
> download by hand, check the hash and the signed build provenance:
>
> ```bash
> shasum -a 256 -c <name>.tar.gz.sha256
> gh attestation verify <name>.tar.gz --repo casoon/<repo>
> ```

README beschreibt den Ist-Stand; das "Neu" gehört in den CHANGELOG
(→ keep-a-changelog), Eintrag unter `[Unreleased]` im selben Commit.

## npm

Fakten, auf denen die Regeln beruhen:

- **Provenance gibt es nur aus unterstützter CI** (GitHub Actions mit OIDC) und nur für **öffentliche** Repos. Ein `npm publish` vom eigenen Rechner kann keine Provenance erzeugen — egal ob mit Token oder OTP.
- **Trusted Publishing** (OIDC) braucht kein gespeichertes Token: auf npmjs.com beim Paket unter Settings → Trusted Publisher Repo, Workflow-Dateiname und optional Environment eintragen. Der Workflow braucht `id-token: write`, ein aktuelles npm (≥ 11.5) und `npm publish` — Provenance entsteht dann automatisch.
- Für Tokens gilt: nur granulare Tokens, kurze Laufzeit, nur das eine Paket, 2FA am Account.

### Regel für CASOON

1. **Öffentliche Repos, Pakete mit Binary-Nachladen oder größerer Nutzerschaft:** Publish aus CI per Trusted Publishing. Die Kontrolle bleibt manuell, ohne Token: Der Publish-Job läuft in einem **Environment mit Required Reviewer** (wie `crates-io` bei opi) oder per `workflow_dispatch`. Der Ablauf ist: Tag pushen → Build läuft → im GitHub-UI "Approve" klicken. Das sind die gleichen ~20 Sekunden wie das Token-Holen, nur ohne Token und mit Provenance.
2. **Kleine/private Pakete:** lokales Publish mit kurzlebigem granularem Token ist in Ordnung (`npm publish --access public`, OTP wenn gefragt). Dann gilt: kein Provenance-Badge, und das README behauptet nichts dazu. Token nach dem Publish löschen oder ablaufen lassen, nie in Dateien oder Shell-History.
3. **Nie** ein Paket lokal publishen, dessen Binaries lokal gebaut wurden. Binaries kommen aus dem GitHub Release des gleichen Tags und werden gegen `SHA256SUMS` geprüft (Muster: `runemark/packages/runemark/scripts/release-binaries.mjs`).
   Stolpersteine (alle bei runemark real aufgetreten):
   - Beim Anlegen des Trusted Publishers erlaubt npm standardmäßig nur `npm stage publish`. Für direktes `npm publish` im Workflow bei der Verbindung **Edit → "Allow npm publish"** anhaken (nicht dist-tag); beides verlangt 2FA im Browser. Ohne das scheitert der Publish mit `403 OIDC permission denied`, obwohl die Provenance schon signiert wurde.
   - Die Konfiguration bleibt "Pending validation", bis ein erster Publish aus dem Workflow durchläuft (Frist steht auf der Seite, ca. 2 Tage). Version, Tag und Environment vorher bereitstellen.
   - Repository, Workflow-Dateiname und Environment sind nach dem Speichern nicht mehr änderbar; der Workflow-Dateiname muss exakt stimmen.
   - Der Publish-Job sieht nur den Checkout: generierte, nicht eingecheckte Dateien (z. B. `native.cjs` bei napi, `dist/`) müssen aus dem Build-Job als Artefakt kommen oder von `prepublishOnly` erzeugt werden.
   - Publish-Job: `needs` auf den Release-Job, `environment: npm`, `permissions: id-token: write`, `npm install -g npm@latest`; bei Paketen mit postinstall-Download `npm ci --ignore-scripts`.
   - Wird ein Tarball veröffentlicht, den Pfad mit `./` oder absolut angeben (`npm publish "./dist/$file"`, `"$RUNNER_TEMP/$file"`). Mit `npm install -g npm@latest` (npm 12) liest `npm publish dist/x.tgz` den Pfad als GitHub-Repo `dist/x.tgz` (`EALLOWGIT`) und veröffentlicht nichts (opengrid). `npm publish` ohne Argument im Paketverzeichnis ist unkritisch.
   - Ein fehlgeschlagener Publish-Job lässt sich nach Fix des Workflows mit `gh run rerun <id> --failed` wiederholen, ohne neuen Tag — der Rerun nutzt aber den Workflow des getaggten Commits. Heißt: Fix liegt dann nur durch Tag-Verschieben oder neue Version im Lauf; lieber vorher per `workflow_dispatch`-Dry-Run alles bis kurz vor dem Publish prüfen.
4. **Tarball vor jedem npm-Release prüfen, bei neuen Paketen besonders gründlich** (nicht erst nach dem Publish — eine veröffentlichte Version lässt sich nicht ersetzen): nach dem echten Build `npm pack --dry-run` im Paketverzeichnis lesen. Es muss enthalten sein: alles, was zur Laufzeit gebraucht wird (WASM, `dist/`, generierte Dateien), `README.md`, `LICENSE`, `package.json` mit `repository` (inkl. `directory` im Monorepo), `homepage`, `bugs`, `keywords`. **`repository.url` muss auf das GitHub-Repo zeigen**, sonst lehnt npm die Provenance mit `422 … "repository.url" is ""` ab — der Publish scheitert dann erst im Workflow (trackr). Nichts darf fehlen, was in `files` steht. Bekannte Fallen: verschachtelte `.gitignore`/`.npmignore` (wasm-pack legt `pkg/.gitignore` mit `*` an → das WASM fehlt im Paket, obwohl `files` es nennt); `LICENSE` liegt nur im Repo-Wurzelverzeichnis; die README ist ein Repo-README ohne Install-Abschnitt. Zusätzlich das gepackte Tarball in ein leeres Projekt installieren und importieren. Das Ergebnis gehört in die Rückmeldung an den Nutzer.
5. Ist Trusted Publishing eingerichtet, auf npmjs.com zusätzlich Token-Publishing für das Paket sperren ("Require two-factor authentication and disallow tokens").

## Nachziehen alter Repos

Reihenfolge nach Risiko: (1) veröffentlichen Binaries **ohne** jeden Hash, (2) npm-Pakete mit Binary-Download, (3) Rest. Pro Repo: Workflow ergänzen → README-Abschnitt → CHANGELOG → beim nächsten regulären Release `gh attestation verify` einmal real prüfen. Kein Release nur für diese Änderung.

Bestandsaufnahme: `grep -L attest .github/workflows/release*.yml` über die Repos zeigt, wo noch nichts attestiert wird.
