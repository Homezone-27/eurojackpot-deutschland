# Eurojackpot Deutschland für Home Assistant

**Inoffizielles, privates Projekt.** Zeigt Gewinnzahlen, deutsche Quoten und den Jackpot und vergleicht sie mit deinen eigenen, bereits gespielten Scheinen.

> [!WARNING]
> **Teilnahme ab 18 Jahren. Glücksspiel kann süchtig machen.**
> Hilfe: https://www.check-dein-spiel.de oder 0800 1372700 (kostenlos und anonym, Beratungstelefon des BIÖG).

> [!IMPORTANT]
> **Alle Angaben ohne Gewähr.** Verbindlich ist ausschließlich das Ergebnis deiner Lottogesellschaft. Prüfe jeden Schein dort selbst und wirf nie einen Schein nur wegen einer Anzeige in Home Assistant weg.

Bitte lies vor der Nutzung die [rechtlichen Hinweise](#rechtliche-hinweise).

![Seite Eurojackpot mit Demo-Daten](docs/seite.png)

## Was läuft automatisch?
**Automatisch:** Gewinnzahlen, Quoten und Jackpot abrufen, eigene Scheine vergleichen, Meldungen senden.

**Von Hand:** Jeder neue Schein wird einmal übernommen, per Lesezeichen, kopiertem Text oder Formular. Ein Schein über mehrere Ziehungen oder ein Dauerschein wird danach bei jeder Ziehung automatisch verglichen. Ein automatischer Abruf aus dem Lotto-Konto ist nicht möglich.

## Installation
**Über HACS / Marketplace als eigenes Repository:** `https://github.com/Homezone-27/eurojackpot-deutschland` mit dem Typ **Integration** hinzufügen, herunterladen und Home Assistant neu starten. Danach weiter mit Schritt 3.

**Von Hand:**
1. Ordner `custom_components/eurojackpot_de` nach `/config/custom_components/` kopieren.
2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Eurojackpot Deutschland**.
4. Hinweise bestätigen und Bundesland auswählen. Aus dem Bundesland ergeben sich die Lotto-Seite und der Annahmeschluss, beides lässt sich später in den Optionen ändern.

<img src="docs/bundesland.png" alt="Hinweise bestätigen und Bundesland auswählen" width="420">

In der Seitenleiste erscheint danach **Eurojackpot**. Der Eintrag lässt sich in den Optionen der Integration ausschalten.

## Aktualisieren
**Über HACS / Marketplace:** Neue Versionen werden dort angezeigt. Herunterladen, Home Assistant neu starten und das Dashboard im Browser mit **Strg + F5** neu laden. Eigene Repositorys werden nur etwa alle zwei Tage geprüft, über **Informationen aktualisieren** im Eintrag geht es sofort.

**Bisher von Hand installiert?** Das Repository wie oben hinzufügen und herunterladen. Der vorhandene Ordner wird überschrieben, danach neu starten.

Die Integration muss zum Aktualisieren nicht gelöscht werden. Scheine, Guthaben und Einstellungen bleiben erhalten.

Solange es auf GitHub keine Releases gibt, zeigt der Marketplace statt der Versionsnummer die Kurznummer des Commits, zum Beispiel `2426a46`. Die Versionsnummer steht in `custom_components/eurojackpot_de/manifest.json`.

## Bundesländer
| Funktion | Bundesweit |
|---|---|
| Gewinnzahlen, Quoten, Jackpot, Vergleich, Meldungen | ja |
| Schein von Hand eintragen | ja |
| Schein per Lesezeichen oder kopiertem Text | **Hessen geprüft**, andere Bundesländer **experimentell** |
| Guthaben auslesen | nur Hessen |

Außerhalb von Hessen sucht die Integration im Text der Lotto-Seite nach Reihen aus 5 Zahlen und 2 Eurozahlen. Alles erscheint zuerst in einer Vorschau, in der sich Reihen, Datum, Laufzeit und Gebühr ändern lassen. Zeigt eine Seite die Zahlen nur als Grafik oder als angekreuztes Zahlenfeld, bleibt die Eingabe von Hand.

**Dein Bundesland klappt nicht richtig?** Kopierter Text eines Scheins hilft beim Anpassen, gern als Issue. **Vorher unbedingt Name, Kunden-, Auftrags- und Losnummer entfernen.**

Der voreingestellte Annahmeschluss ist der für das Online-Spiel laut lotto.de. In der Annahmestelle kann er früher sein.

## Schein von der Lotto-Seite übernehmen
1. Auf der Seite **Eurojackpot** den Knopf **An Home Assistant senden** einmalig in die Lesezeichenleiste ziehen.
2. In Home Assistant auf **… öffnen** klicken, bei deiner Lottogesellschaft selbst anmelden und den gespielten Schein öffnen.
3. Das Lesezeichen anklicken, Reihen prüfen, speichern.

Wird die Lotto-Seite über den Link auf der Seite oder in der Karte geöffnet, landen die Daten wieder im offenen Home-Assistant-Tab. Beim Start aus der Dashboard-Karte erscheint die Prüfung direkt in dieser Karte. Sonst öffnet sich Home Assistant im Lotto-Tab.

Das Lesezeichen schickt den Text des Scheins nur an dein eigenes Home Assistant. Passwort, lange Nummern (Kunden-, Auftrags- und Losnummer), IBAN und E-Mail-Adressen lässt es weg. Gespeichert werden Reihen, Laufzeit und Gebühr. Am Handy lässt sich der Text des Scheins kopieren und einfügen. Das Formular für die Eingabe von Hand gibt es in der Dashboard-Karte und über die Optionen auch auf der Seite. Systemscheine werden nicht unterstützt.

Das Lesezeichen sendet immer an die Adresse samt Port, unter der Home Assistant beim Ziehen geöffnet war. Sie steht in Klammern im Namen. Wer mehrere Instanzen oder Adressen nutzt, zieht den Knopf in jeder einmal in die Leiste. Wer von einer Version vor 1.5.0 kommt und nicht in Hessen spielt, zieht ihn einmal neu.

**Hessen:** Der Schein wird vollständig erkannt.

![Vorschau mit Lotto Hessen](docs/vorschau.png)

**Andere Bundesländer:** Die Vorschau lässt sich ändern, nicht erkannte Angaben werden genannt. Beispiel mit erfundenem Text.

![Änderbare Vorschau für andere Bundesländer](docs/vorschau-andere.png)

## Lotto-Guthaben
Nur mit Lotto Hessen. Der Sensor **Lotto-Guthaben** zeigt den Betrag, der beim letzten Klick auf das Lesezeichen auf der Lotto-Seite stand. Er aktualisiert sich nicht von selbst. Den Zeitpunkt enthält das Attribut `updated_at`. Jeder Benutzer dieses Home Assistant kann den Betrag sehen.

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
play_url: https://www.lotto-hessen.de/eurojackpot/normalschein   # optional, sonst die Seite deines Bundeslands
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

## Rechtliche Hinweise
**Keine Verbindung zu den Anbietern.** Das Projekt wird weder von Eurojackpot, LOTTO oder den Landeslotteriegesellschaften betrieben noch von ihnen unterstützt oder geprüft. Eurojackpot, LOTTO und andere Namen und Marken gehören ihren jeweiligen Inhabern. Sie werden nur genannt, um zu beschreiben, wofür die Integration gedacht ist. Offizielle Logos werden nicht verwendet.

**Kein Glücksspielangebot und keine Werbung.** Die Integration veranstaltet und vermittelt kein Glücksspiel, gibt keine Tipps ab, nimmt keine Einsätze an und zahlt keine Gewinne aus. Sie meldet sich in keinem Lotto-Konto an. Links zu Lotto-Seiten führen zur jeweiligen Landeslotteriegesellschaft. Es gibt dafür keine Provision, keine Partnerlinks und keine Werbung. Das Projekt soll niemanden zum Spielen auffordern.

**Teilnahme ab 18 Jahren.** Die Integration richtet sich nur an Erwachsene. Die Gewinnchance auf den Hauptgewinn liegt bei etwa 1 zu 140 Millionen. Vergangene Ziehungen und die Zufallsreihe im Eingabeformular verbessern diese Chance nicht.

**Hilfe bei Spielsucht.** Beratungstelefon des BIÖG (früher BZgA): 0800 1372700, kostenlos und anonym. Selbsttest und Online-Beratung: https://www.check-dein-spiel.de

**Ohne Gewähr.** Gewinnzahlen, Quoten, Jackpot, Annahmeschluss, Vergleich und Meldungen können falsch, unvollständig oder verspätet sein oder ausfallen. Verbindlich ist ausschließlich die Auskunft deiner Lottogesellschaft. Achte selbst auf Fristen für Abgabe und Gewinnabholung.

**Haftung.** Die Software wird kostenlos und ohne Garantie bereitgestellt, siehe [LICENSE](LICENSE). Soweit gesetzlich zulässig, wird keine Haftung für Schäden übernommen, etwa für entgangene Gewinne, verpasste Fristen oder Einsätze.

**Datenschutz.** Scheine und Guthaben bleiben in deinem Home Assistant. Der Entwickler erhält keine Daten. Beim Abruf der Ziehungen sehen die Datenquellen wie bei jedem Seitenaufruf deine IP-Adresse. Beachte beim Lesezeichen auch die Nutzungsbedingungen deiner Lottogesellschaft.

**Rechteinhaber:** Bei Bedenken bitte ein [Issue](https://github.com/Homezone-27/eurojackpot-deutschland/issues) eröffnen.
