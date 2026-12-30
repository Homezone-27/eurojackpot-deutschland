# Eurojackpot Deutschland für Home Assistant

Gewinnzahlen, deutsche Quoten, Jackpot und automatischer Vergleich mit deinen eigenen Scheinen.

**Alle Angaben ohne Gewähr. Verbindlich ist ausschließlich das Ergebnis deiner Lottogesellschaft. Für falsche, fehlende oder verspätete Auswertungen und Meldungen wird keine Haftung übernommen.**

Dieses Projekt ist inoffiziell und steht in keiner Verbindung zu Eurojackpot oder LOTTO. Es gibt keine Tipps ab und meldet sich in keinem Lotto-Konto an. Teilnahme ab 18 Jahren. Glücksspiel kann süchtig machen, Hilfe: https://www.check-dein-spiel.de

![Seite Eurojackpot mit Demo-Daten](docs/seite.png)

## Installation
**Über HACS / Marketplace als eigenes Repository:** `https://github.com/Homezone-27/eurojackpot-deutschland` mit dem Typ **Integration** hinzufügen, herunterladen und Home Assistant neu starten. Danach weiter mit Schritt 3.

**Von Hand:**
1. Ordner `custom_components/eurojackpot_de` nach `/config/custom_components/` kopieren.
2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Eurojackpot Deutschland**.

In der Seitenleiste erscheint danach **Eurojackpot**. Der Eintrag lässt sich in den Optionen der Integration ausschalten.

## Aktualisieren
**Über HACS / Marketplace:** Neue Versionen werden dort angezeigt. Herunterladen, Home Assistant neu starten und das Dashboard im Browser mit **Strg + F5** neu laden. Eigene Repositorys werden nur etwa alle zwei Tage geprüft, über **Informationen aktualisieren** im Eintrag geht es sofort.

**Bisher von Hand installiert?** Das Repository wie oben hinzufügen und herunterladen. Der vorhandene Ordner wird überschrieben, danach neu starten.

Die Integration muss zum Aktualisieren nicht gelöscht werden. Scheine, Guthaben und Einstellungen bleiben erhalten.

Solange es auf GitHub keine Releases gibt, zeigt der Marketplace statt der Versionsnummer die Kurznummer des Commits, zum Beispiel `2426a46`. Die Versionsnummer steht in `custom_components/eurojackpot_de/manifest.json`.

## Schein von Lotto Hessen übernehmen
1. Auf der Seite **Eurojackpot** den Knopf **An Home Assistant senden** einmalig in die Lesezeichenleiste ziehen.
2. In Home Assistant auf **Lotto Hessen öffnen** klicken, dort selbst anmelden, **Spielscheine** öffnen und den Schein anklicken.
3. Das Lesezeichen anklicken, Reihen prüfen, speichern.

Wird Lotto Hessen über den Link auf der Seite oder in der Karte geöffnet, landen die Daten wieder im offenen Home-Assistant-Tab. Beim Start aus der Dashboard-Karte erscheint die Prüfung direkt in dieser Karte. Sonst öffnet sich Home Assistant im Lotto-Tab.

Übertragen werden Reihen, Laufzeit, Einsatz, Gebühr und das angezeigte Guthaben. Passwort, Kunden-, Auftrags- und Losnummer bleiben auf der Lotto-Seite. Am Handy lässt sich der Text des Scheins kopieren und einfügen. Andere Anbieter: Schein von Hand in der Dashboard-Karte eintragen, oder das Formular in den Optionen der Integration auch auf der Seite einblenden. Systemscheine werden nicht unterstützt.

Das Lesezeichen sendet immer an die Adresse samt Port, unter der Home Assistant beim Ziehen geöffnet war. Sie steht in Klammern im Namen. Wer mehrere Instanzen oder Adressen nutzt, zieht den Knopf in jeder einmal in die Leiste.

![Vorschau vor dem Speichern](docs/vorschau.png)

## Lotto-Guthaben
Der Sensor **Lotto-Guthaben** zeigt den Betrag, der beim letzten Klick auf das Lesezeichen auf der Lotto-Seite stand. Er aktualisiert sich nicht von selbst. Den Zeitpunkt enthält das Attribut `updated_at`. Jeder Benutzer dieses Home Assistant kann den Betrag sehen.

## Dashboard-Karte
<img src="docs/karte.png" alt="Karte mit Quoten und Demo-Scheinen" width="380"> <img src="docs/karte-klein.png" alt="Karte nur mit Jackpot und Gewinnzahlen" width="380">

Karte hinzufügen und nach **Eurojackpot** suchen. Alle Optionen lassen sich im Editor einstellen, die Karte kann in beliebig vielen Dashboards liegen.
```yaml
type: custom:eurojackpot-de-card
title: Eurojackpot
show_tickets: true   # eigene Scheine
show_prizes: true    # Quotentabelle
show_sums: true      # Einsatz, Gewinne, Guthaben
show_import: true    # Knopf "An Home Assistant senden"
show_form: true      # Schein von Hand eintragen
play_url: https://www.lotto-hessen.de/eurojackpot/normalschein
```

## Aktionen und Ereignisse
| Name | Zweck |
|---|---|
| `eurojackpot_de.add_ticket` | Schein eintragen |
| `eurojackpot_de.import_ticket` | Schein aus kopiertem Text übernehmen |
| `eurojackpot_de.delete_ticket` | Schein löschen |
| `eurojackpot_de.set_balance` | Lotto-Guthaben setzen |
| Ereignis `eurojackpot_de_draw` | Neue Gewinnzahlen (`date`, `numbers`, `euro_numbers`, `text`) |
| Ereignis `eurojackpot_de_ticket_result` | Ergebnis eines Scheins (`ticket`, `winning_rows`, `amount`, `prizes_pending`, `expired`, `message`) |

Hat ein Schein gewonnen, bevor die Quoten feststehen, kommen zwei Meldungen: erst die Treffer, dann der Betrag.

*Alle Bilder zeigen Demo-Daten.*

## Datenquellen
Gewinnzahlen und Quoten: eurojackpot.com. Kommender Jackpot: Allwyn (Griechenland). Beide Schnittstellen sind nicht offiziell dokumentiert und können sich ändern.
