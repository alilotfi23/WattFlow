[English](README.md) · **Deutsch**

# WattFlow

**Wie hängen Wind, Sonneneinstrahlung und Temperatur mit der Erzeugung von Strom aus erneuerbaren Energien und den Strompreisen in Deutschland zusammen?**

Stellen Sie sich einen sonnigen Samstag vor. In ganz Deutschland liefern Solaranlagen Strom, während viele Fabriken weniger Strom verbrauchen als an einem Werktag. Was passiert dann mit dem Strompreis? WattFlow ordnet Wetter, Stromerzeugung, Verbrauch und Großhandelspreise auf einer gemeinsamen Zeitachse an. So lässt sich diese Frage Stunde für Stunde untersuchen.

## Eine Stunde in Deutschland

Am **15. Juni 2024 zwischen 14 und 15 Uhr deutscher Sommerzeit** (12 bis 13 Uhr UTC) erzeugten Solaranlagen in Deutschland **31.521,25 Megawattstunden** Strom. Für dieselbe Lieferstunde lag der Day-Ahead-Preis in der Gebotszone Deutschland–Luxemburg bei **−80,01 Euro je Megawattstunde**.

- Eine **Megawattstunde (MWh)** ist eine Energiemenge. Eine Maschine, die eine Stunde lang ein Megawatt Leistung aufnimmt, verbraucht eine Megawattstunde. Das entspricht 1.000 Kilowattstunden.
- Den **Day-Ahead-Preis** vereinbaren die Marktteilnehmer am Vortag der Lieferung. Bei einem negativen Großhandelspreis bezahlen Verkäufer die Käufer dafür, dass sie den Strom abnehmen. Was Haushalte zahlen, hängt von ihrem Vertrag ab.
- **UTC** ist eine gemeinsame Weltzeit ohne Sommerzeitumstellung. In Berlin war es an diesem Tag zwei Stunden später als nach UTC.

Das Wetter unterschied sich von Ort zu Ort. Die folgenden Schätzwerte stammen aus dem Wettermodell ERA5 und wurden über Open-Meteo abgerufen.

| Ort | Lufttemperatur um 12 Uhr UTC | Wind um 12 Uhr UTC | Mittlere Sonneneinstrahlung von 12 bis 13 Uhr UTC |
| --- | ---: | ---: | ---: |
| Hamburg | 16,3 °C | 23,2 km/h | 583 W/m² |
| Berlin | 19,6 °C | 21,1 km/h | 599 W/m² |
| München | 17,3 °C | 15,8 km/h | 321 W/m² |

In dieser Stunde fielen eine hohe Solarstromerzeugung und ein negativer Preis zusammen. Wie häufig das vorkommt, lässt sich durch den Vergleich vieler Stunden mit ähnlichem Verbrauch, ähnlicher Tageszeit und Jahreszeit untersuchen. Die Auktion fand bereits am Vortag statt. Aus dem Zusammenhang mit dem späteren Wetter allein lässt sich daher keine Ursache ableiten.

## Die Zahlen selbst nachvollziehen

Ein Browser genügt. Die Dateien verwenden das Textformat **JSON**. Darin stehen unter einem Namen einzelne Werte oder Listen in eckigen Klammern. Dezimalzahlen verwenden in diesen Dateien einen Punkt.

1. Öffnen Sie die [Datei zur Solarstromerzeugung](docs/phase-1/samples/smard-4068.json) und suchen Sie nach `1718452800000`. Diese Zahl gibt den Stundenbeginn in Millisekunden seit dem 1. Januar 1970 um 0 Uhr UTC an. Jedes Zahlenpaar unter `series` enthält die Anfangszeit und die erzeugte Energie der folgenden 15 Minuten.
2. Addieren Sie die vier Werte in der Tabelle. Jeder Wert beschreibt einen eigenen Teil der Stunde.
3. Suchen Sie in der [Preisdatei](docs/phase-1/samples/smard-4169.json) nach demselben Zeitstempel. Der Wert daneben gilt bereits für die ganze Stunde.
4. Öffnen Sie die [Wetterdatei](docs/phase-1/samples/open-meteo.json). Die drei Gruppen stehen der Reihe nach für Hamburg, Berlin und München. Jede Liste unter `hourly` entspricht einer Tabellenspalte. Einträge an derselben Position gehören zum selben Zeitpunkt.

| Zeit in UTC | Solarstrom in Deutschland |
| --- | ---: |
| 12:00–12:15 | 8.003,00 MWh |
| 12:15–12:30 | 7.933,50 MWh |
| 12:30–12:45 | 7.867,00 MWh |
| 12:45–13:00 | 7.717,75 MWh |
| **Ganze Stunde** | **31.521,25 MWh** |

**Warum brauchen wir zwei Zeitangaben für das Wetter?** Temperatur und Wind sind Momentwerte. Dafür verwenden wir den Stundenbeginn. Die Sonneneinstrahlung ist ein Mittelwert über die vorangegangene Stunde. Der Eintrag um 13 Uhr beschreibt also den Zeitraum von 12 bis 13 Uhr. Wer für Hamburg den Wert um 12 Uhr abliest, erhält 708 W/m² statt der passenden 583 W/m².

## Der Weg der Daten durch WattFlow

Eine Datenpipeline ist eine wiederholbare Abfolge von Arbeitsschritten. Stellen Sie sich vor, Sie heben Belege auf, tragen die Beträge in eine Tabelle ein, prüfen die Summen und zeichnen ein Diagramm. In diesem Fall sind die Belege Messwerte und Schätzungen aus zwei öffentlichen Datenquellen.

```mermaid
flowchart TD
    S["SMARD: Strom und Preise"] --> P["Python: Daten abrufen"]
    W["Open-Meteo: Wetter"] --> P
    P --> R[("PostgreSQL: Originaldaten")]
    R --> D["dbt: Zeiten und Einheiten vereinheitlichen"]
    D --> Q{"Qualitätsprüfung bestanden?"}
    Q -->|Ja| H[("Stundentabellen")]
    Q -->|Nein| F["Veröffentlichung stoppen und Fehler melden"]
    H --> G["Grafana: Verläufe vergleichen"]
```

| Baustein | Aufgabe im Gesamtkonzept |
| --- | --- |
| Python | Ruft für einen Zeitraum Daten von beiden Diensten ab und kennzeichnet ihre Herkunft. |
| PostgreSQL | Bewahrt die Originalwerte im Bereich `raw` auf. So kann man ein Ergebnis bis zur Quelle zurückverfolgen. |
| dbt Core | Vereinheitlicht Feldnamen, Einheiten und Zeitangaben. Faktentabellen enthalten Mengen und Preise. Dimensionstabellen beschreiben Orte und Stunden. |
| dbt-Tests | Prüfen Tabellen auf fehlende Werte, doppelte Einträge und unerwartete Zeitlücken. |
| pytest | Prüft, wie der Python-Code etwa mit einer unvollständigen Antwort oder einer Zeitumstellung umgeht. |
| Apache Airflow | Koordiniert die täglichen Aufgaben, wiederholt unterbrochene Abrufe und plant die erneute Verarbeitung vergangener Wochen. |
| Docker Compose | Legt fest, wie die Dienste auf verschiedenen Rechnern mit einheitlichen Einstellungen zusammen starten. |
| GitHub Actions | Führt bei Änderungen automatische Prüfungen aus, damit Fehler vor der Veröffentlichung auffallen. |
| Grafana | Zeigt Wetter, Erzeugung, Verbrauch und Preise auf einer gemeinsamen Zeitachse. |

## Entscheidungen, die das Ergebnis beeinflussen

- **Geografische Zuordnung.** Erzeugung und Netzlast beziehen sich auf Deutschland, der Preis auf Deutschland und Luxemburg. Das Wetter stammt von drei Modellgitterpunkten. Für den landesweiten Vergleich mitteln wir zuerst je Wettergröße die drei Ortswerte. Würden wir die nationale Erzeugung für jede Stadt einzeln mitzählen, wäre die Summe dreimal so hoch.
- **Energiequellen.** Wir untersuchen Solarstrom sowie Windstrom an Land und auf See. Wasserkraft und Biomasse sind in dieser Summe nicht enthalten. Wind in zehn Metern Höhe an Land ist nur ein grober Anhaltspunkt für den Wind auf Nabenhöhe oder auf See.
- **Gemeinsame Uhrzeit.** In Deutschland kann ein Tag 23, 24 oder 25 Stunden haben. In UTC bleiben die beiden gleich benannten Stunden im Herbst unterscheidbar. Für die Anzeige rechnen wir in Berliner Ortszeit um.
- **Null und fehlende Werte.** Nachts sind null Megawattstunden Solarstrom plausibel. Auch negative Preise sind möglich. Fehlt eine Viertelstunde, ist die Energiesumme der Stunde unvollständig.
- **Passende Rechenart.** Energiemengen werden addiert. Für den zeitlichen Durchschnittspreis einer Stunde bilden wir den Mittelwert von vier gleich langen Preisintervallen. Seit dem 1. Oktober 2025 wird am Day-Ahead-Markt in Viertelstunden gehandelt.

## Das Beispiel überprüfen

Installieren Sie Python ab Version 3.11 und öffnen Sie ein Terminal im Ordner dieser README-Datei. Die Prüfungen lesen die mitgelieferten Beispieldaten ohne Internetzugang und benötigen nur die Python-Standardbibliothek.

```sh
python -B -m unittest discover -s tests -v
```

Erwarten Sie drei Prüfungen und die Meldung `OK`. Geprüft werden Zeitstempel und Stromwerte, die Solarstromsumme und der negative Preis sowie die Wetterwerte aus dem Beispiel. Eine Fehlermeldung zeigt, welcher Teil des Beispiels von den gespeicherten Dateien abweicht. Die Prüfungen beziehen sich auf die Beispieldaten.

[Quellen, Feldbeschreibungen und direkte Abfragen](docs/phase-1/README.de.md) · [Beispieldateien](docs/phase-1/samples/) · [Testcode](tests/test_phase1_samples.py)

## Quellen und Nutzung

Die Stromdaten stammen von **Bundesnetzagentur | SMARD.de**. Hinweise zur Quellenangabe und zu Großhandelspreisen finden Sie bei [SMARD zur Datennutzung](https://www.smard.de/home/datennutzung). Die Wetterwerte stammen von [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) auf Grundlage von ERA5 des ECMWF über Copernicus, mit Quellenangabe gemäß [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). WattFlow hat Zeiträume ausgewählt, Zeitangaben abgeglichen und Stundensummen berechnet. Für die eigenen Beiträge des Projekts gilt die [Lizenz des Repositorys](LICENSE).
