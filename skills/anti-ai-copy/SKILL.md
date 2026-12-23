---
name: anti-ai-copy
description: Überarbeitet Text jeder Art – Kunden-Copy, Blogartikel, Doku, interne Texte –, damit er nicht „nach ChatGPT klingt": spezifisch, menschlich, mit Belegen. Nutzen, wenn Text zu glatt/generisch/SaaS-ig wirkt, „nach AI" klingt oder entschärft werden soll – bei jeder Texterstellung relevant, schon beim Schreiben und als Nachbearbeitungsschritt, nicht nur bei Marketing-Copy. Enthält einen Verdachts-Scan für ganze Blogs/Repos. NICHT für reine Rechtschreib-/Grammatik-Korrektur, juristische/regulatorische Texte oder wenn ausdrücklich konventioneller Corporate-Ton gewünscht ist.
---
# Anti-AI-Copy

Macht Text menschlich und spezifisch – nicht quirky. Ziel ist nicht, AI-Detektoren zu täuschen (die sind unzuverlässig), sondern besseren Text: konkrete Aussagen statt Broschüren-Glätte.

## Gotcha zuerst
Der häufigste Fehler ist **Synonym-Tausch**: „Potenzial ausschöpfen" → „Möglichkeiten entfalten". Das klingt weiter nach AI. Stattdessen den Satz **um konkrete Bedeutung/Belege umschreiben**.
- Schlecht: „schöpfe dein Potenzial aus" → „entfalte dein Potenzial"
- Gut: „schöpfe dein Potenzial aus" → „Issue, Diff und Terminal an einem Ort"

Weitere Fallen:
- **Marke/Tonalität des Kunden bewahren.** Nicht in einen fremden Haus-Stil glätten.
- **Nicht ins Gegenteil kippen.** Gewollt-schroff, Fake-Slang und zufällige Satzfragmente sind heute selbst AI-Verräter.
- **Fakten nicht erfinden.** „Spezifischer machen" heißt: vorhandene Belege nennen – keine Zahlen, Namen oder Studien halluzinieren.

## Beim Schreiben gar nicht erst verwenden
Die Checkliste unten ist zum Nachbearbeiten. Diese Muster kommen beim Schreiben gar nicht erst in den Text, weil sie die häufigsten und am leichtesten vermeidbaren sind:
- **Kein Geviertstrich (—).** Im Deutschen ist der Gedankenstrich der Halbgeviertstrich mit Leerzeichen („ – “). Und auch den nur sparsam: Wo ein Komma, ein Doppelpunkt, eine Klammer oder ein neuer Satz reicht, steht das. Den Glyphen zu tauschen, beseitigt nur das Zeichen, nicht die Häufung.
- **Keine korrektive Rahmung** als Standard-Satzbau: etwas über das definieren, was es nicht ist („nicht einfach X“, „ist als X zu verstehen, nicht als Y“, „X statt Y“). Laut Graphite-Studie (Oktober 2026) der stärkste Verräter aktueller Modelle.
- **Keine Wichtigkeits-Begründung** („Das ist wichtig, weil …“, „Das zählt, denn …“, „Genau das macht den Unterschied“). Wenn etwas wichtig ist, zeigt das die Sache selbst.
- **Kein „mehr als ein X“** und kein „nicht nur X, sondern auch Y“.
- **Keine Slogan-Überschriften.** Eine Überschrift sagt, was im Abschnitt steht („Was ein automatischer Test findet“), keine Pointe aus Zahl und Punkt („Sechs findet das Werkzeug. Acht brauchen einen Menschen.“, „Sieben Stufen. Fangen Sie bei der ersten an.“). Die Zahl gehört in einen ganzen Satz darunter. Dreimal dieselbe Form auf einer Seite ist ein Schema, auch wenn jede einzelne Überschrift ginge.

**Vorbilder statt Verbotslisten.** Beim Generieren zwei, drei echte, von Menschen geschriebene Absätze derselben Website als Muster mitgeben und positiv sagen, wie geschrieben wird. Eine Verbotsliste im Prompt lenkt den Blick auf die Muster; geprüft wird nach dem Schreiben mit dem Scan unten. Erst die Fakten sammeln, dann formulieren: Floskeln füllen Lücken, wo Inhalt fehlt. Für die Endfassung wichtiger Seiten das stärkste verfügbare Modell mit hohem Effort nehmen; das senkt die Floskeldichte messbar, aber wenig, und ersetzt weder Vorbilder noch Scan noch Gegenlesen.

## Kern-Technik
Bei jeder vagen Wertaussage fragen: *Was genau? Woran merkt man das? Welcher Beleg?* Die Antwort ersetzt die Floskel. Substantive, Beispiele, Grenzen, Zahlen, Namen schlagen jedes glatte Adjektiv.

## Klischee überwinden: Vektor statt Zufall
Die erste Formulierung ist die statistische Mitte – genau deshalb klingt sie nach AI. Nicht zufällig „kreativer" werden (das kippt in Quirk), sondern **gerichtet**: die Funktion des Satzes festhalten, dann in eine spezifischere Richtung weitertreiben. Test: Ist die neue Version zur Floskel **orthogonal** (andere Konkretion) oder nur ein Nachbar-Synonym? Nur Orthogonales zählt.

## Critique-and-revise statt „mach's besser"
Der Doppelpass unten wirkt nur mit sauberer Rollentrennung:
1. **Kritiker** benennt NUR Probleme (die Verräter unten), schlägt keine Fixes vor.
2. **Revisor** adressiert **genau diese benannten** Stellen – „fix these", nicht „verbessere den Text". Verhindert Scope-Drift.

Gotcha: Selbst-Refinement ohne konkrete Kritikpunkte driftet – das Modell halluziniert Probleme, zieht neue Glätte ein, Qualität sinkt. Immer an der benannten Liste entlang.

## Checkliste: AI-Verräter-Muster
Entwurf gegen diese Liste scannen. Jeweils Kurz-Fix:
- **Dreierregel** („schnell, sicher, skalierbar") → auf ein oder zwei echte Punkte kürzen.
- **„nicht nur X, sondern Y"** / „mehr als nur X" → als schlichte Aussage schreiben.
- **Nachgestellte Negation** („kein Rätselraten", „ohne Umwege") → in einen echten Satz auflösen: was passiert stattdessen.
- **Falsche Ranges** („von der Idee bis zum Launch", „vom Start-up bis zum Konzern") → nur nennen, was wirklich gemeint ist.
- **Copula-Vermeidung** („fungiert als", „bietet", „stellt dar") → „ist"/„hat" verwenden.
- **Signposting/Meta-Sätze** („Lass uns eintauchen", „Das musst du wissen") → direkt die Sache sagen.
- **Gedankenstrich-Manie**: Geviertstrich (—) gehört nicht in deutschen Text → durch Halbgeviertstrich (–) ersetzen. Bei Häufung zusätzlich in Komma, Punkt, Doppelpunkt oder Klammer auflösen.
- **Korrektive Rahmung** („nicht einfach X“, „eher X als Y“, „sollte als X verstanden werden, nicht als Y“, „bedeutet nicht, dass …“) → sagen, was es ist.
- **Wichtigkeits-Begründung** („Das ist wichtig, weil …“, „Warum das zählt: …“) → streichen, Fakt stehen lassen.
- **Lieblingswort-Dichte**: modellabhängige Vorzugswörter in Häufung (Claude: „zuverlässig“; GPT: „eine weitere Dimension“; älter: „entscheidend“, „unterstreicht“, „vielschichtig“) → ein Wort allein ist schwacher Befund, mehrere pro Absatz ein starker. Die Listen wandern mit jeder Modellgeneration.
- **Vage Verbindung** („steht im Zusammenhang mit“, „ist eng verknüpft mit“) → die konkrete Beziehung nennen (verursacht, ersetzt, baut auf).
- **Absatz-Echo**: Absatz endet mit einem Satz, der ihn nur zusammenfasst („Kurz gesagt: …“) → streichen.
- **Leere Superlative** („bahnbrechend", „revolutionär", „einzigartig") → streichen oder mit konkretem Beleg belegen.
- **-ende-Anhängsel** („optimierend", „gewährleistend", „unterstreichend") → in einen eigenen Satz mit Aussage umbauen.
- **Vage Autoritäten** („Experten sagen", „Studien zeigen") → Quelle nennen oder Aussage streichen.
- **Bedeutungs-Aufblähung** („markiert einen Wendepunkt", „im Herzen von", „ein Geflecht/Mosaik aus", „eine Reise durch") → weglassen, Fakt behalten.
- **Adjektiv-Stapel** („nahtlos, leistungsstark, intuitiv") → durch eine konkrete Fähigkeit ersetzen.
- **Filler/Hedging** („in der Lage sein zu", „es ist wichtig zu beachten", „könnte möglicherweise") → direkt sagen.
- **Generischer Positiv-Schluss** („Die Zukunft ist rosig", „Spannende Zeiten") → durch nächsten konkreten Schritt ersetzen.
- **Chatbot-Reste** („Gerne!", „Ich hoffe, das hilft", „Natürlich!") → ersatzlos raus.
- **Header-Doppelung**: Überschrift, die der erste Satz nur wiederholt → ersten Satz streichen.
- **Zahl-plus-Pointe-Überschrift** („Fünf Arten, an einer Seite zu scheitern.“, „{n} Stufen. Fangen Sie bei der ersten an.“) → Überschrift sagt den Inhalt des Abschnitts, die Zahl steht im Satz darunter.
- **Stakkato-Überschrift**: zwei kurze Sätze als Überschrift („Klein anfangen. Groß denken.“) → eine Aussage. Ausgenommen sind nachgestellte Meldungen in Vorführungen („Sitzung abgelaufen. Alle Eingaben sind weg.“), die zitieren, was ein System sagt.
- **Telegrammstil**: Partizipien ohne Subjekt und Verb („Vierzehn Barrieren eingebaut, ein Werkzeug darübergeschickt“) → als Satz schreiben, wer was getan hat.
- **„Was X wirklich Y"-Titel** („Was KI wirklich bedeutet", „Was diese Technologie verändert") → durch eine sachliche Aussage ersetzen (was es tut, nicht was es „wirklich" bedeutet).
- **Gleichförmiger Rhythmus**: alle Sätze gleich lang → bewusst variieren, kurzen Satz stehen lassen.
- **Falsche Handlungsträger** („Das Labor zeigt …“, „Die Daten sprechen eine klare Sprache“, „Die Studie warnt“) → sagen, wer etwas tut oder woran man es sieht: „Auf dieser Seite finden Sie …“, „An den Zahlen sieht man …“.
- **Anrede-Wechsel**: dieselbe Seite spricht mal mit „ich“ („Wie finde ich das?“), mal mit „Sie“ („Wo fangen Sie an?“) → eine Anrede durchhalten, auch in Überschriften und Linktexten.
- **Namens-/Bezugswechsel**: dieselbe Person/Sache wird durchgehend umbenannt („der Protagonist... die Hauptfigur... der Held...") → einen Namen konsequent verwenden.
- **Wiederholte Satzanfänge**: mehrere Sätze in Folge starten mit demselben Subjekt („Sie prüfte... Sie notierte... Sie meldete...") → zusammenziehen oder Subjekt wechseln. Bewusste Anapher als Stilmittel ist davon ausgenommen.
- **Passiv ohne Akteur** („Es wird empfohlen...", „wurde umgesetzt") → wo es Klarheit bringt, den Akteur benennen.
- **Fett-Mini-Überschriften in Listen** („**Performance:** wurde verbessert...") → als Fließtext schreiben, wenn die Liste keinen echten Mehrwert hat.
- **Fettdruck-Inflation**: Schlüsselbegriffe mechanisch fett, „Key Takeaways“-Stil → Fett nur für das eine, was der Leser beim Überfliegen finden muss.
- **Mini-Tabellen**: kleine, dünn besetzte Tabelle für zwei, drei Fakten → als Satz schreiben.
- **Emoji-Dekoration** in Überschriften/Listenpunkten (🚀 💡 ✅) → ersatzlos streichen.
- **Platzhalter-Reste** („[Name einfügen]“, „2025-xx-xx“, „falls verfügbar“) → füllen oder streichen.
- **Quellen-Artefakte**: `utm_source=chatgpt.com` u. ä. in Links, Links ins Leere, Quelle belegt die Aussage nicht → Parameter entfernen, jede Quelle öffnen und prüfen.
- **Übertriebene Zustimmung** („Gute Frage!", „Du hast völlig recht!") → direkt antworten.
- **Bindestrich-Inflation** bei Komposita („cross-funktional, daten-getrieben, kunden-orientiert" in jedem Satz) → Bindestrich nur setzen, wo Grammatik ihn verlangt.
- **Falsche Tiefe** („Im Kern geht es eigentlich um...", „die eigentliche Frage ist...") → die Aussage direkt formulieren.
- **Formelhafte Sprüche** („X ist die Sprache von Y", „X wird zur Falle") → durch die konkrete Behauptung ersetzen.
- **Fake-Ehrlichkeit als Einstieg** („Ehrlich gesagt...", „Mal ehrlich...") vor einer gewöhnlichen Aussage → Aussage direkt bringen.
- **Einwand beantworten, den niemand gestellt hat** („Hier geht es nicht in erster Linie um...", „Nicht, dass...") → nur streichen, wenn kein echter Einwand im Text vorkommt; sonst die Kernaussage direkt formulieren.
- **Verworfene Scheinalternative** („Man könnte versucht sein, X zu tun, aber...") ohne dass X je wieder vorkommt → Scheinoption streichen, echte Randbedingung direkt nennen.
- **Formelhafter Ausblick-Absatz** („Trotz dieser Herausforderungen... auf einem guten Weg") → Fakten behalten, Sales-Ausblick streichen.
- **Wissens-Disclaimer/Rateversuch** („Informationen sind öffentlich nicht verfügbar, vermutlich...") → entweder klar sagen, was unbekannt ist, oder Satz streichen. Keine Vermutung als Fakt ausgeben.

## Verdachts-Scan bei mehreren Artikeln/Dateien
Bei Batch-Prüfungen (ganzer Blog, ganzes Repo) zuerst mechanisch vorfiltern, dann lesen. `scripts/slop_scan.py` zählt die grep-fähigen Muster dieses Skills und sortiert die Dateien nach Dichte. Das Ergebnis ist eine Leseliste, über die Herkunft eines Textes sagt es nichts.

```bash
python3 ~/.claude/skills/anti-ai-copy/scripts/slop_scan.py PFAD... [--ext md,mdx] [--top 20]
python3 ~/.claude/skills/anti-ai-copy/scripts/slop_scan.py DATEI --details   # jeder Befund mit Zeile
```

- **HART** sind Hausregeln und Fehler, die immer weg müssen: Geviertstrich in deutschem Text, `utm_source=chatgpt.com`, Chatbot-Reste, Platzhalter, „Fazit“-Überschrift, „Was X wirklich/bedeutet/zeigt“-Überschrift (nicht als echte Frage), Checklisten, Emoji in Überschriften und Listen, Zahl-plus-Pointe-Überschrift (`zahl-pointe`: beginnt mit Zahl, Zahlwort oder Platzhalter wie `{count}` und endet mit Punkt) und drei oder mehr Überschriften einer Seite, die mit einer Zahl beginnen (`zahl-serie`). `--fail-on-hard` gibt dann Exit 1 (für Pre-commit oder `verify`).
- **WEICH** wird pro 1000 Wörter gezählt: korrektive Rahmung, „nicht nur … sondern“, „mehr als ein“, Wichtigkeits-Begründung, Signposting, Aufblähungs-Wörter, „Kurz gesagt“, Listen mit fetten Inline-Headern, Stakkato-Überschrift, Telegrammstil (nur Deutsch).
- **Überschriften** erkennt der Scan in Markdown (`#`), im Frontmatter (`title`, `subtitle`), als `<h1>`–`<h6>` in einer Zeile und in Wörterbüchern an Schlüsseln, die auf `title`, `heading`, `headline`, `kicker`, `eyebrow`, `tagline` oder `h1`–`h6` enden. Ein Markenzusatz („… — BarrierLab“) wird vorher abgeschnitten. Einzelne Treffer sind normale Sprache. Erst eine hohe Dichte oder ein auffälliger Rang macht die Datei zum Kandidaten zum Lesen.
- **–/1000** weist die Halbgeviertstrich-Dichte separat aus, weil der Strich korrekt ist und nur die Häufung auffällt. Über 8 pro 1000 Wörter ersetzt er meist Komma, Doppelpunkt und Klammer.
- Code-Blöcke, Inline-Code, `.astro`-Frontmatter und Frontmatter-Felder außer Text (`title`, `description` …) werden übersprungen. Die Sprache wird je Datei geschätzt: In englischem Text ist der Geviertstrich korrekt und zählt nur weich.
- Für Content außerhalb von Markdown `--ext` erweitern (z. B. `md,mdx,astro`). **Wörterbücher** (`.ts`, `.js`, `.mjs`, `.json`, etwa `src/i18n/de.ts`) am besten direkt als Datei übergeben: Das Skript liest dann nur die Werte der Schlüssel-Wert-Paare, die nach Text aussehen, und zählt eine Serie von Zahl-Überschriften je Seite (erstes Glied des Schlüssels, `home.scan.title` → `home`).

Dreierregel, Adjektiv-Stapel und gleichförmiger Rhythmus sind nicht grep-fähig, dafür bleibt das Lesen. Der Scan legt nur die Reihenfolge fest.

## Was NICHT flaggen (False Positives)
Nicht jedes Muster ist für sich ein Beweis. Erst bei Häufung handeln:
- **Saubere Grammatik/Stil** ist kein Beweis für AI – viele Autoren sind geübt oder lektoriert.
- **Ein einzelner Halbgeviertstrich** (–) beweist nichts, erst die Häufung (siehe Schnell-Scan). Der Geviertstrich (—) wird trotzdem immer ersetzt, weil er im Deutschen typografisch falsch ist.
- **Typografische Anführungszeichen** („…“) sind im Deutschen korrekt, kein Verräter (im Englischen gelten geschwungene Quotes bei ChatGPT/DeepSeek als schwaches Signal).
- **Verschwundene Verräter**: Neuere Modelle haben einzelne Muster abtrainiert (Geviertstrich, „Zusammenfassend lässt sich sagen“), dafür tauchen neue auf. Fehlen alter Muster ist kein Beleg für menschlichen Text.
- **Fachbegriffe im Fachkontext** nicht künstlich vereinfachen – §7-Wortlisten gelten für Floskel-Wörter, nicht für notwendige Fachsprache.
- **Anrede/Grußformel** in E-Mails ist älter als ChatGPT – nicht anfassen.
- **Bewusste Anapher** (wiederholter Satzanfang als Stilmittel) nur ändern, wenn die Wiederholung nichts trägt.
- **Echte Einschränkungen/Disclaimer** (rechtlich, sicherheitsrelevant, tatsächlich im Text begründet) behalten – nur die unbegründete Rückversicherung ist der Verräter.
- **Reale Alternativen**, die ein Leser ernsthaft abwägen könnte, bleiben stehen; nur die Scheinalternative ohne Substanz fliegt raus.

## Menschliche Details behalten
Entfernen ist nur die halbe Arbeit – am Ende muss noch eine Person durchklingen:
- Konkrete, ungewöhnliche Details (echte Zahl, echtes Zitat, eine Eigenheit) stehen lassen statt zu verallgemeinern.
- Uneindeutige oder gemischte Einschätzungen nicht glattbügeln – „funktioniert gut, außer bei X" ist stärker als ein glattes Lob.
- Uneinheitliche Satzlänge ist ein Qualitätsmerkmal, kein Fehler – AI-Text tendiert zu gleichmäßigem Mittelmaß.

## Deutsche Besonderheiten
- **Anglizismen-Floskeln**: „nahtlos", „ganzheitlich", „innovativ", „state of the art", „Game-Changer", „next level", „Potenzial entfesseln"/„freisetzen" (unleash), „Komplexität meistern/navigieren" (navigate complexity) → durch konkrete Aussage ersetzen.
- **Nominalstil** („die Bereitstellung erfolgt", „zur Optimierung der Prozesse") → in aktive Verben auflösen.
- **Denglisch-Marketing** („empowern", „aligned", „seamless experience") → deutsche, konkrete Formulierung.

## Workflow: Selbstkritik-Doppelpass
1. **Entwurf** schreiben oder übernehmen.
2. **Selbstkritik**: „Was macht diesen Text offensichtlich als AI erkennbar?" – kurz die verbleibenden Verräter benennen (Liste oben).
3. **Gezielt fixen**: nur die benannten Stellen, ohne neue Glätte einzuziehen.
4. **Final** ausgeben. Bei Datei-Edits: geänderte Stelle zeigen, nicht still überschreiben.

## Verhältnis zu anderen Skills
- Nach `landingpage-from-briefing`: dieser Skill schärft die fertige Copy nach.
- `content-clarity-a11y-check` prüft Verständlichkeit/Barrierefreiheit – ergänzend, nicht ersetzend. Beide zusammen: erst spezifisch machen, dann Klarheit/a11y prüfen.
- **Fremde Skills, am 23.12.2026 an derselben Vorlage getestet** (Startseite mit Slogan-Überschriften): stop-slop, stop-slop-de, no-ai-slop, the-antislop, anti-slop-writing, rotstift, remove-slop-skill und slop-lint. Keiner hat eine Regel für Überschriften; die drei Scanner (rotstift, remove-slop-skill, slop-lint) meldeten nur Gedankenstriche und Dreierreihen, rotstift gab der Vorlage volle Punktzahl. Übernommen sind daraus die Muster „Falsche Handlungsträger“ (stop-slop, MIT) und „Anrede-Wechsel“ (stop-slop-de, MIT). Die Dreierreihen-Erkennung von remove-slop-skill ist nicht übernommen: Sie meldet auch sachliche Aufzählungen wie „wahrnehmen, bedienen und verstehen“.
- `brand-voice-dna` liefert die Ziel-Stimme eines Kunden aus Bestandstexten – bei Stimmen-Matching zuerst dort die Voice-DNA ziehen, dann mit diesem Skill glätten, ohne die Stimme zu verlieren.

## Nicht verwenden
- Reine Rechtschreib-/Grammatik-Korrektur ohne Stil-Auftrag.
- Juristische, medizinische oder regulatorische Texte, wo Konvention vor Stimme geht.
- Wenn der Kunde ausdrücklich konventionellen Corporate-Ton will.

## Quelle
Musterliste basiert auf Wikipedia [„Signs of AI writing"](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) (WikiProject AI Cleanup; deutsch: [„Anzeichen für KI-generierte Inhalte"](https://de.wikipedia.org/wiki/Wikipedia:Anzeichen_f%C3%BCr_KI-generierte_Inhalte)), ergänzt und für deutschsprachige, technisch-nüchterne Texte angepasst nach dem Skill [blader/humanizer](https://github.com/blader/humanizer) (MIT). Aktuelle Modell-Verräter (korrektive Rahmung, Wichtigkeits-Begründung, Lieblingswörter, Rückgang des Geviertstrichs) nach der Graphite-Studie, Oktober 2026, zusammengefasst bei [t3n](https://t3n.de/news/ki-texte-erkennen-phrasen-chatgpt-claude-1766310/).
