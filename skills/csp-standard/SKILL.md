---
name: csp-standard
description: Einheitliche Content-Security-Policy für CASOON-Websites — eine Policy, klare Aufteilung zwischen `<meta>` und Header, verbindliche Baseline-Direktiven, und die Cloudflare-Zoneneinstellungen, die eine korrekte Policy sonst von außen brechen (JavaScript Detections, Bot Fight Mode, Rocket Loader). Enthält ein Prüfskript für ausgelieferte Policies und Zoneneinstellungen. Nutzen beim Einrichten oder Ändern einer CSP (Astro `security.csp`, `_headers`, Worker-Header), beim Onboarding einer neuen Zone, bei CSP-Konsolenfehlern auf einer Live-Seite ("Refused to execute inline script") und wenn geprüft werden soll, ob Domains den Standard einhalten. NICHT für Turnstile/WAF-Regeln (→ turnstile-spin, cloudflare-one) und nicht für das Setzen sonstiger Security-Header ohne CSP-Bezug.
---

# CSP-Standard

Die CSP ist der einzige Security-Header, der von **zwei Seiten** gebrochen wird: vom
Repo und von der Zone. Am 2026-12-09 hatten 4 von 30 Zonen Cloudflare
**JavaScript Detections** an. Das injiziert pro HTML-Antwort ein Inline-Skript mit
wechselndem Hash — auf 50 Hosts injiziert, auf **21 davon von der eigenen CSP
geblockt**, obwohl an keinem Repo etwas falsch war. Die Konsolenfehler sahen aus wie
ein Build-Problem.

Daraus die Grundregel: **Eine CSP ist erst eingerichtet, wenn Repo-Seite und
Zonen-Seite geprüft sind.** Beides steht hier, und das Prüfskript fährt beides.

## Gotchas

- **`<meta>` ignoriert `frame-ancestors`, `report-uri`/`report-to` und `sandbox`.**
  Die stehen nur per Header. Astros `security.csp` liefert ausschließlich `<meta>` —
  wer `frame-ancestors` dort hineinschreibt, hat keinen Clickjacking-Schutz und
  merkt es nie, weil der Browser die Direktive still verwirft.
- **Header und `<meta>` gleichzeitig = Schnittmenge**, nicht Ersetzung. Beide
  Policies gelten, jede Einschränkung addiert sich. 10 von 102 Hosts lieferten
  beides aus; wenn eine davon strenger ist als gedacht, ist der Fehler kaum
  nachvollziehbar. Pro Direktive genau eine Quelle.
- **JavaScript Detections (`enable_js`) ist nie allowlistbar.** Der injizierte
  Inline-Block (`/cdn-cgi/challenge-platform/scripts/jsd/main.js?ray=…`) wechselt
  pro Request, sein Hash also auch. Entweder die Einstellung ist aus, oder
  `script-src` braucht `'unsafe-inline'` — es gibt keinen dritten Weg.
- **Bot Fight Mode setzt JS Detections voraus.** `PUT bot_management
  {enable_js: false}` scheitert mit HTTP 400 und
  `cannot enable Fight_Mode while EnableJS is disabled`, solange Fight Mode an ist.
  Reihenfolge: erst `fight_mode: false`, dann `enable_js: false`. Praktisch heißt
  das: **strenge CSP und Bot Fight Mode schließen sich auf einer Zone aus.**
- **Rocket Loader injiziert ebenfalls inline** und muss aus bleiben. Email
  Obfuscation darf an bleiben — ihr Skript ist same-origin, `script-src 'self'`
  deckt es ab.
- **Propagation dauert.** Nach dem Abschalten liefert die Kante noch ~30 s lang
  die Injektion. Eine Prüfung direkt nach dem `PUT` sagt nichts.
- **`unsafe-inline` nicht im ganzen Policy-String suchen.** Fast jede Seite hat
  `style-src 'unsafe-inline'`; ein `grep unsafe-inline` über die gesamte Policy
  hält deshalb auch kaputte Seiten für gesund. Erst die relevante Direktive
  isolieren (`script-src-elem` → `script-src` → `default-src`), dann prüfen.
  Dieser Fehler hat die Zahl der betroffenen Hosts von 5 auf 21 verschoben.
- **`default-src https:` ist keine Policy.** `https:` erlaubt jede fremde Domain.
  Zusammen mit `'unsafe-inline'` ist der Header nur Dekoration.
- **Astro: kein `<ClientRouter />` bei hash-basierter CSP.** Die View-Transition-Runtime
  ist ein Inline-Skript, das nicht gehasht wird. Native View Transitions per
  `@view-transition` in CSS plus Prefetching ersetzen sie.

## Der Standard

### 1. Eine Policy, zwei Transportwege — nur wo technisch nötig

| Direktive | Wo |
|---|---|
| `script-src`, `style-src`, `img-src`, `font-src`, `connect-src` | dort, wo die Hashes entstehen: Astro `security.csp` (`<meta>`) bzw. Header bei SSR-Seiten ohne Hashing |
| `default-src`, `base-uri`, `form-action`, `object-src`, `upgrade-insecure-requests` | dieselbe Quelle wie oben |
| `frame-ancestors`, `report-to`/`report-uri`, `sandbox` | **nur** Header (`_headers`, Worker, Pages) |

Keine Direktive in beiden Quellen. Der Header einer Astro-Seite enthält also
nichts außer `frame-ancestors` und Reporting.

### 2. Baseline, die jede Seite trägt

```
default-src 'self';
base-uri 'self';
form-action 'self';
object-src 'none';
script-src 'self' <sha256-Hashes>;
style-src 'self' <sha256-Hashes>;
img-src 'self' data:;
upgrade-insecure-requests
```

Dazu im Header: `frame-ancestors 'none'` (bzw. `'self'`, wenn die Seite sich selbst
einbettet).

Harte Regeln:

1. **`script-src` nie mit `'unsafe-inline'` oder `'unsafe-eval'`.** Inline-Skripte
   werden gehasht; braucht eine Bibliothek `eval`, wird die Bibliothek getauscht.
2. **Keine Schema-Quellen in `script-src`** (`https:`, `data:`). Nur `'self'`,
   Hashes und namentlich genannte Hosts.
3. **Jede Direktive begründet.** Ein `connect-src` mit einer fremden Domain
   bekommt einen Kommentar in der Config, welcher Dienst das ist.
4. **Report-Only ist der Einstieg, nicht der Zustand.** Eine Seite, die seit
   Wochen nur `-Report-Only` liefert, ist ungeschützt.

### 3. Die Zonen-Seite gehört zum Standard

| Einstellung | Soll | Warum |
|---|---|---|
| Bot Management → `enable_js` (JavaScript Detections) | **aus** | injiziert Inline-Skript mit wechselndem Hash |
| Bot Management → `fight_mode` (Bot Fight Mode) | **aus** | erzwingt `enable_js` |
| Speed → Rocket Loader | **aus** | injiziert Inline-Skript |
| Scrape Shield → Email Obfuscation | an ist ok | same-origin, von `'self'` gedeckt |

Eine neue Zone wird direkt nach dem Anlegen auf diese vier Werte gesetzt — sonst
bricht sie die Policy des ersten Projekts, das dort deployt wird. Die übrige
Zone-Baseline (SSL, HSTS, Firewall-Rule, DNSSEC) und das Prüfskript dazu stehen im
Skill `cloudflare-zone-onboarding`.

## Astro-Umsetzung

```js
// astro.config.mjs
export default defineConfig({
  security: {
    csp: {
      directives: [
        "default-src 'self'",
        "base-uri 'self'",
        "form-action 'self'",
        "object-src 'none'",
        "img-src 'self' data:",
        "upgrade-insecure-requests",
      ],
      // script-src/style-src baut Astro aus den Hashes der Seite
    },
  },
});
```

```
# public/_headers  (Cloudflare Pages/Worker) — nur das, was <meta> nicht kann
/*
  Content-Security-Policy: frame-ancestors 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
```

`build.inlineStylesheets: 'auto'` und hash-basierte CSP arbeiten zusammen: Astro
hasht das inlinete CSS selbst. Wer stattdessen von Hand ein `<style>` einfügt,
muss es hashen lassen oder auslagern.

## Prüfen

```bash
python3 ~/.claude/skills/csp-standard/scripts/audit.py example.com casoon.de
```

```bash
python3 ~/.claude/skills/csp-standard/scripts/audit.py --zones --hosts-from-cf
```

`--zones` prüft die Zoneneinstellungen, `--hosts-from-cf` holt alle proxied
Hostnames aus den Zonen und probt sie. `--strict` macht aus den Baseline-WARNs
Fehler. Exit-Code 1 bei mindestens einem `ERROR`.

Stufen:

- **ERROR** — aktiv kaputt oder aktiv gefährlich: Injektion wird von der CSP
  geblockt, `script-src` mit `'unsafe-inline'`/`'unsafe-eval'`, Schema-Quelle in
  `script-src`, Zone mit `enable_js`/`fight_mode`/Rocket Loader an.
- **WARN** — entspricht dem Standard noch nicht: keine CSP, fehlende
  Baseline-Direktive, Header und `<meta>` gleichzeitig, `frame-ancestors` nur im
  `<meta>` (wirkungslos), nur Report-Only.

Die Zonen-Modi brauchen `CLOUDFLARE_API_TOKEN` mit **Zone:Read**, **DNS:Read** und
**Zone Settings:Read** (zum Korrigieren zusätzlich **Zone Settings:Edit** und
**Bot Management:Edit**). Ein Token sieht nur die Accounts, für die es ausgestellt ist —
bei mehreren Accounts also eines je Account oder den MCP-Weg. Ohne Token geht es über den
Cloudflare-MCP-Server:

```js
// mcp__plugin_cloudflare_cloudflare-api__execute, account_id setzen
async () => {
  const zs = await (await fetch('https://api.cloudflare.com/client/v4/zones?per_page=50')).json();
  const out = [];
  for (const z of zs.result) {
    const bm = await (await fetch(`https://api.cloudflare.com/client/v4/zones/${z.id}/bot_management`)).json();
    if (bm.result?.enable_js || bm.result?.fight_mode) out.push({ zone: z.name, ...bm.result });
  }
  return out;
}
```

Abschalten dann in dieser Reihenfolge, je Zone:

```js
async () => {
  const id = '<zone-id>';
  const put = (b) => fetch(`https://api.cloudflare.com/client/v4/zones/${id}/bot_management`,
    { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify(b) })
    .then(r => r.json());
  await put({ fight_mode: false });   // erst Fight Mode
  return put({ enable_js: false });   // dann JS Detections
}
```

Zoneneinstellungen sind Account-Settings: **vor jedem `PUT` die Zustimmung des
Nutzers einholen**, pro Zone und pro Einstellung, auch wenn eine andere Zone schon
freigegeben war.

## Beim Umstellen eines Bestandsprojekts

- Erst proben, dann ändern — `audit.py <host>` sagt, ob die Seite überhaupt eine
  CSP ausliefert und woher.
- Liefert eine Seite Header **und** `<meta>`, zuerst entscheiden, welche Quelle
  bleibt, und die andere auf `frame-ancestors`/Reporting reduzieren. Nicht beide
  parallel „korrigieren".
- Eine Seite mit `script-src 'unsafe-inline'` wird nicht in einem Schritt streng.
  Reihenfolge: Inline-Skripte auslagern oder hashen → `'unsafe-inline'` raus →
  Baseline ergänzen.
- Zonenseite vor dem Deploy prüfen. Eine strenge Policy auf eine Zone mit
  `enable_js` zu deployen produziert Konsolenfehler, die nach einem Bug im Repo
  aussehen.
- Nach jeder Zonenänderung ~30 s warten, dann erneut proben.
