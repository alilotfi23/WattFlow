[English](README.md) · **Deutsch**

# WattFlow

**Wie kann der Strompreis unter null fallen?**

WattFlow zeigt Wetter, Wind- und Solarstrom, Stromverbrauch und Großhandelspreise auf einer gemeinsamen Zeitachse. Wählen Sie eine Stunde aus. Dann sehen Sie, wie viel Strom Deutschland aus Wind und Sonne erzeugte, wie viel Strom das Land insgesamt verbrauchte und welchen Preis Käufer für die Lieferung in dieser Stunde zahlten.

[Funktionsweise](#woher-die-zahlen-kommen) · [Dashboard starten](#dashboard-starten) · [Airflow](#was-automatisch-abläuft) · [Wochenergebnisse](#was-die-woche-zeigt) · [Projektstruktur](#projektstruktur) · [Technik](#technische-anleitung)

[![Grafana-Dashboard mit Wind- und Solarstrom, Strompreisen, Wetter und Stromverbrauch in Deutschland vom 10. bis 16. Juni 2024](docs/images/grafana.png)](docs/images/grafana.png)

**Grafana · 10.–16. Juni 2024.** Suchen Sie im ersten breiten Diagramm den Samstag (`06/15`). Gegen Mittag erreicht die grüne Linie (Wind- und Solarstrom, linke Skala) fast ihren Höchststand. Gleichzeitig fällt die violette Linie (Strompreis, rechte Skala) unter null. 12 Uhr UTC im Diagramm entsprach an diesem Tag 14 Uhr in Deutschland. Ein Klick vergrößert das Bild.

## Drei Stunden am selben Samstag

Am **15. Juni 2024** lag der Preis für die Lieferung am Nachmittag unter null. Am späten Abend war er wieder positiv. Hier sind drei Stunden desselben Tages in deutscher Ortszeit.

| Deutsche Ortszeit | Strom aus Wind und Sonne | Großhandelspreis je MWh |
| --- | ---: | ---: |
| 02:00–03:00 | 19.462,75 MWh | 29,97 € |
| **14:00–15:00** | **45.564,75 MWh** | **−80,01 €** |
| 22:00–23:00 | 17.012,00 MWh | 64,30 € |

**Was bedeutet ein negativer Preis?** Strom wird im Voraus gehandelt. Bei der Day-Ahead-Auktion vereinbaren Käufer und Verkäufer heute die Preise für morgen. Bei −80,01 € zahlte der Verkäufer dem Käufer 80,01 € für die Abnahme einer Megawattstunde (MWh) in dieser Stunde. Eine MWh entspricht 1.000 Kilowattstunden, der Einheit auf Ihrer Stromrechnung. Für Ihre eigene Rechnung gilt Ihr Vertrag.

Am Nachmittag lieferten Wind und Sonne in einer Stunde mehr als doppelt so viel Strom wie am späten Abend. Wie häufig gingen hohe Erzeugung und niedrige Preise zusammen? Dafür können Sie alle 168 Stunden der Woche vergleichen. Auch die Nachfrage, andere Kraftwerke und die Wettervorhersage zum Zeitpunkt der Auktion spielen eine Rolle.

## Woher die Zahlen kommen

**SMARD** liefert Zahlen zur Stromerzeugung und zum Verbrauch in Deutschland sowie den vereinbarten Preis je Lieferzeitraum im Marktgebiet Deutschland–Luxemburg. **Open-Meteo** liefert Wetterdaten aus dem Modell ERA5. Drei Punkte bei Hamburg, Berlin und München stehen für den Norden, Osten und Süden.

Python ruft beide Datenreihen ab. PostgreSQL speichert sie in zwei Tabellen derselben Datenbank. Das Programm dbt ordnet die Werte beider Quellen nach Stunden. Grafana zeichnet die Diagramme aus der gemeinsamen Tabelle.

**Wie passen die Uhrzeiten zusammen?** Beide Quellen erhalten eine gemeinsame Zeitbasis, die Weltzeit UTC. Sie kennt keine Sommerzeit. Am 15. Juni war Berlin zwei Stunden voraus. 14 Uhr in der ersten Tabelle und 12 Uhr UTC in der Rechnung unten bezeichnen also denselben Zeitpunkt.

```mermaid
flowchart TB
    S["SMARD<br/>Strom und Preise"] -->|Python| E[("PostgreSQL<br/>Stromdaten")]
    W["Open-Meteo<br/>Wetter an drei Orten"] -->|Python| M[("PostgreSQL<br/>Wetterdaten")]
    E --> A["dbt · Strommenge und<br/>Preis je Stunde"]
    M --> B["dbt · Mittelwerte<br/>der drei Orte je Stunde"]
    A --> J["UTC-Stunde abgleichen<br/>Eine Zeile je Stunde"]
    B --> J
    J --> G["Grafana<br/>Kurven vergleichen"]
    classDef source fill:#e0f2fe,stroke:#0369a1,color:#0c4a6e
    classDef result fill:#ccfbf1,stroke:#0f766e,color:#134e4a
    class S,W source
    class J,G result
```

**Warum zuerst die Ortswerte mitteln?** Stellen Sie sich eine Tabelle mit einer Zeile pro Stadt vor. Wenn in jeder Zeile die gesamte deutsche Stromerzeugung steht, ergibt die Spaltensumme das Dreifache. WattFlow bildet zuerst für jede Wettergröße den Mittelwert der drei Orte und trägt die deutsche Strommenge nur einmal ein.

### Wie entstehen die 45.564,75 MWh?

Nehmen wir die Nachmittagsstunde aus der ersten Tabelle. SMARD liefert für diese Stunde vier einzelne Solarstrommengen. Addiert ergeben sie den Solarstrom der ganzen Stunde.

| Zeit in UTC | Solarstrom in Deutschland |
| --- | ---: |
| 12:00–12:15 | 8.003,00 MWh |
| 12:15–12:30 | 7.933,50 MWh |
| 12:30–12:45 | 7.867,00 MWh |
| 12:45–13:00 | 7.717,75 MWh |
| **Ganze Stunde** | **31.521,25 MWh** |

Dazu kommen **12.282,25 MWh** [Windstrom an Land](docs/data-sources/samples/smard-4067.json) und **1.761,25 MWh** [Windstrom auf See](docs/data-sources/samples/smard-1225.json). Zusammen mit dem Solarstrom ergibt das **45.564,75 MWh**. Der Preis für diese Lieferstunde war bereits je Megawattstunde angegeben.

Beim Wetter bilden wir einen Mittelwert. Die Sonneneinstrahlung wird in Watt pro Quadratmeter (W/m²) angegeben. Aus den drei Ortswerten ergibt sich **(583 + 599 + 321) ÷ 3 = 501 W/m²**.

| Ort | Lufttemperatur um 12 Uhr UTC | Wind um 12 Uhr UTC | Mittlere Sonneneinstrahlung von 12 bis 13 Uhr UTC |
| --- | ---: | ---: | ---: |
| Hamburg | 16,3 °C | 23,2 km/h | 583 W/m² |
| Berlin | 19,6 °C | 21,1 km/h | 599 W/m² |
| München | 17,3 °C | 15,8 km/h | 321 W/m² |

**Warum brauchen wir zwei Zeitangaben für das Wetter?** Temperatur und Wind sind Momentwerte. Dafür verwenden wir den Stundenbeginn. Die Sonneneinstrahlung ist ein Mittelwert über die vorangegangene Stunde. Der Eintrag um 13 Uhr beschreibt also den Zeitraum von 12 bis 13 Uhr. Wer für Hamburg den Wert um 12 Uhr abliest, erhält 708 W/m² statt der passenden 583 W/m².

<details>
<summary>Originaldateien im Browser prüfen</summary>

Ein Browser genügt. Die Dateien verwenden das Textformat **JSON**. Darin stehen unter einem Namen einzelne Werte oder Listen in eckigen Klammern. Dezimalzahlen verwenden in diesen Dateien einen Punkt.

1. Öffnen Sie die [Datei zur Solarstromerzeugung](docs/data-sources/samples/smard-4068.json) und suchen Sie nach `1718452800000`. Diese Zahl gibt den Stundenbeginn in Millisekunden seit dem 1. Januar 1970 um 0 Uhr UTC an. Jedes Zahlenpaar unter `series` enthält die Anfangszeit und die erzeugte Energie der folgenden 15 Minuten.
2. Addieren Sie den Wert dieses Zahlenpaars und die drei folgenden Werte. Zusammen ergeben sie für 60 Minuten 31.521,25 MWh.
3. Suchen Sie in der [Preisdatei](docs/data-sources/samples/smard-4169.json) nach demselben Zeitstempel. Der Wert daneben gilt bereits für die ganze Stunde.
4. Öffnen Sie die [Wetterdatei](docs/data-sources/samples/open-meteo.json). Die drei Gruppen stehen der Reihe nach für Hamburg, Berlin und München. Jede Liste unter `hourly` entspricht einer Tabellenspalte. Einträge an derselben Position gehören zum selben Zeitpunkt.

[Quellen, Feldbeschreibungen und direkte Abfragen](docs/data-sources/README.de.md) · [Beispieldateien](docs/data-sources/samples/) · [Testcode](tests/test_phase1_samples.py)

</details>

## Was die Woche zeigt

Vom **10. bis 16. Juni 2024 nach UTC** erzeugte Deutschland **4.406 Gigawattstunden** (GWh, je 1.000 MWh) Strom aus Wind und Sonne. Der Day-Ahead-Preis für Deutschland–Luxemburg lag im Mittel bei **63,94 €/MWh** und war in **20 von 168 Stunden** negativ. In Stunden mit höherer Wind- und Solarstromerzeugung waren die Preise tendenziell niedriger.

Mehr Sonne ging meist mit mehr Solarstrom einher. Auch die Windgeschwindigkeit an Land und die Windstromerzeugung hingen zusammen, allerdings weniger eng. Zwischen Temperatur und Stromverbrauch war der Zusammenhang schwach. Die Werte beschreiben eine einzelne Woche. Zum Zeitpunkt der Auktion stand das tatsächliche Wetter noch nicht fest.

<details>
<summary>Alle sieben Korrelationen anzeigen und nachrechnen</summary>

Die Tabelle vergleicht Werte derselben Lieferstunde. Eine Pearson-Korrelation nahe +1 bedeutet, dass beide Größen meist gemeinsam steigen. Nahe −1 bewegen sie sich meist in entgegengesetzte Richtungen. Ein Wert nahe null weist auf einen schwachen linearen Zusammenhang hin.

| Stundenvergleich | Korrelation |
| --- | ---: |
| Sonneneinstrahlung und Solarstrom | +0,974 |
| Windgeschwindigkeit und Windstrom an Land | +0,602 |
| Temperatur und Netzlast | +0,178 |
| Sonneneinstrahlung und Preis | −0,395 |
| Windgeschwindigkeit und Preis | −0,515 |
| Temperatur und Preis | −0,305 |
| Preis und gesamte Wind- und Solarstromerzeugung | −0,649 |

Der Tagesrhythmus erklärt einen Teil des starken Zusammenhangs mit der Sonneneinstrahlung. Nachts gehen sowohl die Einstrahlung als auch die Solarstromerzeugung gegen null. Eine einzelne Juniwoche erlaubt keine Aussage über den Winterverbrauch oder die genaue Preiswirkung einer Windänderung. Hamburg, Berlin und München gehen gleich gewichtet in die Wetterwerte ein. Die landesweite Stromerzeugung hängt von den Standorten der Anlagen ab.

Nach dem Start von Compose können Sie die Tabelle mit der [Referenzabfrage](sql/reference_week.sql) nachrechnen. Die Datumsgrenzen bleiben auch nach weiteren Airflow-Importen gleich. Datenanbieter können historische Werte nachträglich korrigieren.

```sh
docker compose cp sql/reference_week.sql postgres:/tmp/reference_week.sql
docker compose exec -T postgres psql -U grafana_reader -d wattflow -f /tmp/reference_week.sql
```

</details>

## Dashboard starten

Alle Beispiele auf dieser Seite lassen sich ohne Installation nachvollziehen. Für die interaktiven Diagramme brauchen Sie einen Computer mit Internetzugang und drei Programme.

| Programm | Aufgabe | Prüfung im Terminal |
| --- | --- | --- |
| [Git](https://git-scm.com/downloads) | Kopiert das Projekt auf Ihren Computer | `git --version` |
| [Python](https://www.python.org/downloads/) ab 3.11 | Erstellt lokale Passwörter | `python --version` |
| [Docker Compose](https://docs.docker.com/compose/install/) ab v2 | Startet Datenbank, Zeitplanung und Diagramme gemeinsam | `docker compose version` |

### 1. Projekt herunterladen

Starten Sie Docker mit Linux-Containern. Öffnen Sie unter Windows PowerShell, unter macOS oder Linux das Terminal. Führen Sie die Zeilen einzeln aus. Die erste lädt WattFlow herunter. Die zweite wechselt in den neuen Ordner, in dem Sie alle weiteren Befehle ausführen.

```sh
git clone https://github.com/alilotfi23/WattFlow.git
cd WattFlow
```

### 2. Passwörter erstellen und Dienste starten

```sh
python scripts/setup_env.py
docker compose up --build --wait --wait-timeout 600
```

Falls Python bei Ihnen über `python3` oder `py` startet, ersetzen Sie `python` im ersten Befehl entsprechend. Das [Einrichtungsskript](scripts/setup_env.py) erstellt im Projektordner eine private Datei namens `.env`. Bewahren Sie sie für spätere Starts auf. Docker lädt dann die Programme und die Daten vom 10. bis 16. Juni 2024 und prüft die Berechnungen. Der erste Start kann mehrere Minuten dauern.

### 3. Den negativen Preis finden

1. Öffnen Sie [Grafana](http://127.0.0.1:3000/d/wattflow) auf demselben Computer. Der Benutzername lautet `admin`. Öffnen Sie `.env` in einem Texteditor und kopieren Sie nur den Wert hinter `GRAFANA_PASSWORD=` als Passwort.
2. Die obere Reihe zeigt die Strommenge aus Wind und Sonne, den Durchschnittspreis und die Zahl der Stunden mit negativem Preis. In der Beispielwoche sind es **20 Stunden**.
3. Bewegen Sie im Diagramm **Renewable generation and market price** die Maus auf den **15. Juni um 12:00 UTC**. Sie sehen die Tabellenzeile für 14 Uhr. Links steht die Strommenge, rechts der Preis. Erwarten Sie etwa **45,56 GWh** und **−80,01 €/MWh**.
4. Vergleichen Sie dieselbe Stunde in den drei unteren Diagrammen. Sie zeigen Sonneneinstrahlung und Solarstrom, Windgeschwindigkeit und Windstrom an Land sowie Temperatur und Verbrauch. Über die Datumsauswahl können Sie weitere geladene Wochen ansehen.

### Stoppen und neu starten

Mit `docker compose down` stoppen Sie die Dienste. Docker behält die Datenbank in benannten Speicherbereichen. Führen Sie beim nächsten Mal im WattFlow-Ordner erneut `docker compose up --build --wait --wait-timeout 600` aus. Eine erneut geladene Stunde wird nur einmal gezählt.

<details>
<summary>Was tun, wenn die Seite leer bleibt oder der Start abbricht?</summary>

| Problem | Prüfschritt |
| --- | --- |
| Docker verbindet sich nicht | Starten Sie Docker und warten Sie, bis `docker info` einen Server anzeigt. |
| Ein Port ist belegt | Prüfen Sie, welches Programm 3000 oder 8080 verwendet. |
| Der erste Import bricht ab | Prüfen Sie `docker compose ps -a`. Für den einmaligen Import `bootstrap` bedeutet `Exited (0)` Erfolg. Bei einem anderen Code lesen Sie `docker compose logs bootstrap` und wiederholen den Start nach der Korrektur. |
| Grafana zeigt keine Daten | Wählen Sie den 10. bis 16. Juni 2024 in UTC. Mit `python scripts/check_dashboard.py` prüfen Sie alle sieben Anzeigen. |

</details>

## Was automatisch abläuft

**Beim ersten Start** startet Docker Compose die Datenbank PostgreSQL. Der einmalige Auftrag `bootstrap` lädt und prüft die Beispielwoche. Nach erfolgreichem Abschluss können Grafana und Airflow starten. Grafana liest die Ergebnisse über ein Konto mit reinem Lesezugriff auf die Berichtstabellen.

**Jeden Tag um 06:00 UTC** startet Airflow die folgenden vier Aufgaben. Die Zeitplanung lässt sieben Tage für die Bereitstellung der Wetterdaten. Am 8. Januar verarbeitet das Programm zum Beispiel den 1. Januar. Manuell können Sie bis zu sieben ältere Tage auf einmal laden.

```mermaid
flowchart TD
    A["Zeitraum wählen<br/>resolve_window"] --> B["Beide Quellen speichern<br/>ingest"]
    B --> C{"Sind die Quelldaten gültig?<br/>check_raw"}
    C -->|Ja| D["Tabellenbau und Tests<br/>build"]
    C -->|Nein| F["Abbrechen und Fehler melden"]
    D -->|Prüfung bestanden| E["Lauf erfolgreich"]
    D -->|Fehler| F
    style E fill:#ccfbf1,stroke:#0f766e,color:#134e4a
    style F fill:#ffe4e6,stroke:#be123c,color:#881337
```

[![Airflow zeigt den erfolgreichen Lauf von wattflow_daily von der Wahl des Zeitraums bis zum Aufbau der Berichtstabellen](docs/images/airflow.png)](docs/images/airflow.png)

**Airflow · Ein erfolgreicher Durchlauf.** Die vier grünen Häkchen zeigen, dass alle vier Aufgaben erfolgreich waren. Die zusätzlichen Linien von `resolve_window` zeigen, dass jede Aufgabe denselben Zeitraum erhält. Rechts sehen Sie, wann `ci_week` ausgeführt wurde. Unter **Conf** steht, welche Tage verarbeitet wurden. Der Zeitraum beginnt am 10. Juni und endet unmittelbar vor dem 17. Juni.

Bei einem fehlgeschlagenen Abruf kann Airflow den Import zweimal wiederholen. Fehlt eine Viertelstunde, stoppt die Quellenprüfung den Lauf vor dem Neuaufbau der Tabellen. Eine spätere Modellprüfung kann fehlschlagen, nachdem einzelne Tabellen bereits aktualisiert wurden. Prüfen Sie deshalb das Ergebnis des Laufs, bevor Sie einen neuen Bericht verwenden.

<details>
<summary>Airflow öffnen und eine weitere Woche laden</summary>

Öffnen Sie [Airflow](http://127.0.0.1:8080). Der erste Befehl zeigt die lokalen Anmeldedaten an. Behandeln Sie die Ausgabe vertraulich. Der zweite Befehl lädt den 24. bis 30. Oktober 2024. Das Enddatum ist der erste Tag außerhalb des Zeitraums.

```sh
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
docker compose exec airflow airflow dags trigger wattflow_daily --conf '{"start":"2024-10-24","end":"2024-10-31"}'
```

Öffnen Sie `wattflow_daily`, warten Sie auf den Erfolg aller vier Aufgaben und wählen Sie danach den Zeitraum in Grafana aus. Am 27. Oktober stellte Deutschland die Uhren auf Winterzeit um.

</details>

## Projektstruktur

`WattFlow/` ist der Ordner, den Sie beim Klonen des Projekts erhalten. Die Einrückung zeigt, welche Dateien zu welchem Ordner gehören. Die Übersicht zeigt die wichtigsten Dateien und fasst Tests und Beispieldaten nach Ordnern zusammen.

```text
WattFlow/
├── README.md                     Englische Anleitung
├── README.de.md                  Deutsche Anleitung
├── docker-compose.yml            Startet alle Dienste gemeinsam
├── Dockerfile                    Erstellt die Python- und Airflow-Umgebungen
├── docker/
│   └── init.sql                  Richtet Datenbankrollen und Rechte ein
├── scripts/
│   ├── setup_env.py              Erstellt lokale Passwörter in .env
│   └── check_dashboard.py        Prüft alle sieben Grafana-Anzeigen
├── wattflow/
│   ├── bootstrap.py              Lädt beim Start die Beispielwoche
│   ├── sources.py                Liest Strom- und Wetterdaten
│   ├── http.py                   Wiederholt unterbrochene Abrufe
│   ├── ingest.py                 Speichert die Werte in PostgreSQL
│   └── orchestration.py          Bestimmt den Zeitraum und führt die Schritte aus
├── sql/
│   ├── raw.sql                   Definiert die Tabellen für Rohdaten
│   └── reference_week.sql        Berechnet die Zahlen dieser Anleitung
├── dbt/
│   ├── dbt_project.yml           Konfiguriert die Datenmodelle
│   ├── profiles.yml              Liest die Datenbankeinstellungen aus der Umgebung
│   ├── models/
│   │   ├── staging/              Vereinheitlicht Feldnamen und Zeitangaben
│   │   └── marts/                Erstellt Tabellen für Stundenvergleiche
│   ├── tests/                    Prüft die Daten in PostgreSQL
│   └── analyses/                 Berechnet Korrelationen über geladene Stunden
├── dags/
│   └── wattflow_daily.py         Plant Aufgaben und legt ihre Reihenfolge fest
├── grafana/
│   ├── dashboards/wattflow.json  Definiert Diagramme und Abfragen
│   └── provisioning/             Verbindet Grafana mit PostgreSQL und lädt das Dashboard
├── tests/                        Prüft Python-Code und ausgewählte Datenbankergebnisse
├── docs/
│   ├── images/                   Grafana- und Airflow-Screenshots für beide Anleitungen
│   └── data-sources/samples/     Echte Beispiele aus beiden Datenquellen
├── .github/workflows/ci.yml      Prüft Änderungen und veröffentlicht Versionen
└── .releaserc.json               Legt die Regeln für Versionsnummern fest
```

**Eine Zahl durch das Projekt verfolgen.** Öffnen Sie diese Dateien der Reihe nach, um nachzuvollziehen, wie die Solarstrommenge ins Dashboard gelangt.

1. Die [Solarstromdaten](docs/data-sources/samples/smard-4068.json) zeigen die ursprünglichen Viertelstundenwerte. Der [Quellenleitfaden](docs/data-sources/README.de.md) erklärt die Zahlen jedes Wertepaars.
2. Das [Strommodell](dbt/models/marts/fct_electricity_hourly.sql) addiert vier Werte zum Stundenwert `solar_mwh`.
3. Die [gemeinsame Tabelle](dbt/models/marts/energy_weather_hourly.sql) stellt die Summe neben Wetter und Preis derselben Stunde.
4. Suchen Sie in der [Dashboard-Datei](grafana/dashboards/wattflow.json) nach `solar_mwh`. Die Division durch 1.000 rechnet die Stundensumme für das Diagramm von MWh in GWh um.

<details>
<summary>Welche requirements-Datei brauche ich?</summary>

Docker installiert die Pakete beim Erstellen der Images. Bei manueller Installation enthält [requirements.txt](requirements.txt) die Pakete für den Datenabruf, [requirements-dbt.txt](requirements-dbt.txt) die Pakete für die Modelle und [requirements-dev.txt](requirements-dev.txt) zusätzliche Testwerkzeuge. [requirements-airflow.txt](requirements-airflow.txt) gehört in die separate Umgebung für die Zeitplanung.

</details>

## Technische Anleitung

Für die Nutzung von WattFlow genügt die Docker-Anleitung oben. Öffnen Sie einen Abschnitt, um einen Baustein genauer anzusehen, einzeln zu starten oder eine Berechnung zu prüfen.

<details>
<summary>Welches Werkzeug übernimmt welche Aufgabe?</summary>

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

Die [Compose-Datei](docker-compose.yml) startet vier Dienste. Das [Dashboard](grafana/dashboards/wattflow.json) gehört zum Projekt. [GitHub Actions](.github/workflows/ci.yml) prüft Pull Requests und testet bei Pushes das Zusammenspiel der Dienste.

</details>

<details>
<summary>Entscheidungen, die das Ergebnis beeinflussen</summary>

- **Energiequellen.** Wir untersuchen Solarstrom sowie Windstrom an Land und auf See. Wasserkraft und Biomasse sind in dieser Summe nicht enthalten. Wind in zehn Metern Höhe an Land ist nur ein grober Anhaltspunkt für den Wind auf Nabenhöhe oder auf See.
- **Gemeinsame Uhrzeit.** In Deutschland kann ein Tag 23, 24 oder 25 Stunden haben. In UTC bleiben die beiden gleich benannten Stunden im Herbst unterscheidbar. Für die Anzeige rechnen wir in Berliner Ortszeit um.
- **Null und fehlende Werte.** Nachts sind null Megawattstunden Solarstrom plausibel. Auch negative Preise sind möglich. Fehlt eine Viertelstunde, ist die Energiesumme der Stunde unvollständig.
- **Passende Rechenart.** Energiemengen werden addiert. Für den zeitlichen Durchschnittspreis einer Stunde bilden wir den Mittelwert von vier gleich langen Preisintervallen. Seit dem 1. Oktober 2025 wird am Day-Ahead-Markt in Viertelstunden gehandelt.

</details>

<details>
<summary>Das Beispiel überprüfen</summary>

Installieren Sie Python ab Version 3.11 und öffnen Sie ein Terminal im Ordner dieser README-Datei. Die Prüfungen lesen die mitgelieferten Beispieldaten ohne Internetzugang und benötigen nur die Python-Standardbibliothek.

```sh
python -B -m unittest discover -s tests -p "test_phase1_samples.py" -v
```

Erwarten Sie drei Prüfungen und die Meldung `OK`. Geprüft werden Zeitstempel und Stromwerte, die Solarstromsumme und der negative Preis sowie die Wetterwerte aus dem Beispiel. Eine Fehlermeldung zeigt, welcher Teil des Beispiels von den gespeicherten Dateien abweicht. Die Prüfungen beziehen sich auf die Beispieldaten.

[Quellen, Feldbeschreibungen und direkte Abfragen](docs/data-sources/README.de.md) · [Beispieldateien](docs/data-sources/samples/) · [Testcode](tests/test_phase1_samples.py)

</details>

<details>
<summary>Echte Daten in PostgreSQL laden</summary>

Sie benötigen Python ab 3.11 und eine PostgreSQL-Datenbank (getestet mit PostgreSQL 17). Die Datenbankrolle muss das Schema `raw` und Tabellen anlegen dürfen. Öffnen Sie den Projektordner im Terminal und richten Sie eine virtuelle Umgebung ein.

```sh
python -m venv .venv
```

Aktivieren Sie die Umgebung in PowerShell mit `.venv\Scripts\Activate.ps1` oder in Bash mit `source .venv/bin/activate`. Setzen Sie die Umgebungsvariable `DATABASE_URL` über Ihre Geheimnisverwaltung im Format `postgresql://USER:PASSWORD@HOST:PORT/DATABASE`. Das Programm liest die Umgebungsvariablen direkt. Zugangsdaten gehören nicht ins Git-Repository.

```sh
python -m pip install -r requirements.txt
python -m wattflow.ingest --start 2024-06-15 --end 2024-06-16
```

Die Angaben gelten in UTC. Der Anfang zählt mit, das Ende ist ausgeschlossen. Wählen Sie 1 bis 366 Tage pro Lauf und für ERA5 mindestens sieben Tage Abstand zum heutigen Tag. Das Programm lädt beide Quellen zunächst in den Arbeitsspeicher. Es [erstellt die Tabellen](sql/raw.sql) automatisch und speichert beide Datenquellen in einer gemeinsamen Transaktion. Bei einer unvollständigen Antwort oder einem Schreibfehler endet der Lauf mit einem Fehlercode. Bei vorübergehenden HTTP-Fehlern erfolgen bis zu drei Wiederholungen. Verlangt der Server über zwei Minuten Wartezeit, starten Sie den Lauf später erneut.

In einer leeren Datenbank schreibt das Beispiel 408 Zeilen in `raw.smard` und 75 in `raw.weather`. Pro Stadt sind das 24 Stundenwerte sowie der folgende Mitternachtswert für die Einstrahlung. Benachbarte Läufe teilen diesen Grenzwert. Wiederholen Sie den Befehl bei unveränderten Daten und Metadaten. Die Ausgabe enthält dann `smard_changed=0 weather_changed=0`. Korrekturen aktualisieren vorhandene Schlüssel. Änderungen allein an der Verarbeitungsdauer der Wetter-API werden ignoriert.

### Datenimport testen

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check wattflow dags scripts tests
```

Setzen Sie für den PostgreSQL-Test `TEST_DATABASE_URL` auf eine separate Testdatenbank ohne Schema `raw`. Der Test macht seine Änderungen rückgängig und wird bei fehlender Variable übersprungen. Geprüft werden Wiederholungen, Korrekturen und das Zurückrollen nach einem absichtlich ausgelösten Schreibfehler. [Import](wattflow/ingest.py) · [Datenquellen](wattflow/sources.py) · [HTTP-Wiederholungen](wattflow/http.py) · [Tests](tests/test_ingest.py)

</details>

<details>
<summary>Stundentabellen mit dbt erstellen</summary>

Installieren Sie nach dem Import die separat festgelegten dbt-Versionen in Ihrer aktiven Umgebung. Verwenden Sie für beide Schritte dieselbe PostgreSQL-Datenbank. dbt liest die einzelnen Verbindungsdaten über das [Profil](dbt/profiles.yml) aus der Umgebung.

| Variable | Wert |
| --- | --- |
| `PGHOST`, `PGPORT` | Server und Port (Standard 5432) |
| `PGDATABASE`, `PGUSER` | Datenbank und Rolle mit Lesezugriff auf `raw` und Berechtigung zum Erstellen und Verwalten von `analytics` |
| `DBT_ENV_SECRET_PGPASSWORD` | Datenbankpasswort aus der Geheimnisverwaltung |
| `PGSSLMODE` | Sicherheitsmodus der Verbindung (Standard `prefer`) |

Führen Sie diese Befehle im Hauptordner des Repositorys aus. Aktualisieren Sie die Tabellen nach jedem Import durch einen erneuten Aufruf von `dbt build`.

```sh
python -m pip install -r requirements-dbt.txt
dbt parse --project-dir dbt --profiles-dir dbt
dbt compile --project-dir dbt --profiles-dir dbt
dbt build --project-dir dbt --profiles-dir dbt
```

Die beiden [Staging-Views](dbt/models/staging/) vereinheitlichen die Spalten der Quellen. Die [Auswertungstabellen](dbt/models/marts/) unterscheiden sich in ihrem Detailgrad.

| Tabelle in `analytics` | Bedeutung einer Zeile |
| --- | --- |
| `dim_hour` | Eine in SMARD vorhandene Stunde mit Berliner Ortszeit und UTC-Versatz |
| `dim_location` | Eine angefragte Stadt mit Koordinaten |
| `fct_electricity_hourly` | Eine Stunde mit landesweiter Erzeugung, Netzlast und Marktpreis |
| `fct_weather_hourly` | Eine Stadt in einer Lieferstunde |
| `energy_weather_hourly` | Eine Lieferstunde mit nationalen Werten und Wettermitteln über drei Städte |

Fehlt eine Viertelstunde, bleibt der entsprechende Energiewert leer. Bei unvollständigen Ortsdaten bleibt das jeweilige Wettermittel leer. Der Mitternachtswert liefert die letzte Einstrahlung, ohne eine weitere Lieferstunde zu erzeugen. Führen Sie die folgende Abfrage in einem PostgreSQL-Client aus. Die explizite Umrechnung in UTC macht die Anzeige unabhängig von Ihrer lokalen Zeitzone.

```sql
select hour_utc at time zone 'UTC' as delivery_utc,
       mean_radiation_w_m2, mean_wind_speed_kmh, mean_temperature_c,
       solar_mwh, wind_onshore_mwh, wind_offshore_mwh,
       grid_load_mwh, day_ahead_eur_per_mwh
from analytics.energy_weather_hourly
where hour_utc = timestamptz '2024-06-15 12:00:00+00';
```

Das Ergebnis sollte eine Zeile mit 501 W/m², 31.521,25 MWh Solarstrom und einem Preis von −80,01 €/MWh enthalten. Für Korrelationen über alle geladenen Stunden führen Sie nach dem Kompilieren die aus [weather_relationships.sql](dbt/analyses/weather_relationships.sql) erzeugte Datei `dbt/target/compiled/wattflow/analyses/weather_relationships.sql` aus. Ein Wert nahe +1 bedeutet, dass beide Größen meist gemeinsam steigen. Ein Wert nahe −1 weist auf gegenläufige Entwicklungen hin. Die Auswahl der Tage beeinflusst das Ergebnis.

### Referenzprüfungen wiederholen

Laden Sie zusätzlich zum Juni-Beispiel die folgenden beiden Zeiträume. Installieren Sie die oben genannten Testabhängigkeiten und setzen Sie `MODEL_TEST_DATABASE_URL` auf die Datenbank mit den Modellen. Die [nur lesenden Prüfungen](tests/test_models.py) kontrollieren das Juni-Beispiel, die doppelte Stunde im Oktober und die ersten vier Viertelstundenpreise nach der Marktumstellung. Historische Korrekturen können die Referenzwerte ändern.

```sh
python -m wattflow.ingest --start 2024-10-26 --end 2024-10-28
python -m wattflow.ingest --start 2025-09-30 --end 2025-10-02
dbt build --project-dir dbt --profiles-dir dbt
python -m pytest tests/test_models.py -q
```

</details>

<details>
<summary>Datenqualität prüfen</summary>

Verwenden Sie `dbt build` für einen geprüften Lauf. Ein fehlgeschlagener Test liefert einen Fehlercode. Verwenden Sie die Ergebnisse erst nach erfolgreichem Abschluss des gesamten Befehls. dbt kann einzelne Tabellen bereits speichern, bevor eine spätere Prüfung fehlschlägt. Korrigieren oder laden Sie die betroffenen Daten erneut und wiederholen Sie den Lauf.

- [Quellprüfungen](dbt/models/staging/sources.yml) erkennen fehlende Werte, unbekannte Städte, Datenreihen und Zeitauflösungen. Negative Strompreise und Temperaturen sind zulässig. Negative Windgeschwindigkeiten und Einstrahlungswerte führen zu einem Fehler.
- [Tabellenprüfungen](dbt/models/marts/models.yml) kontrollieren eindeutige Schlüssel und die Zuordnung von Messwerten zu Stunden und Städten. [Eigene SQL-Prüfungen](dbt/tests/) kontrollieren vollständige Liefertage, drei Städte je Stunde, die Berliner Zeitumstellung und die Übereinstimmung der nationalen Summen mit den Quelldaten.
- [Offline-Tests in Python](tests/test_quality.py) simulieren fehlende, doppelte und ungültige Werte. Ein Berliner Kalendertag kann 92 oder 100 Viertelstunden umfassen. Ein vollständiger UTC-Tag hat immer 96.

Standardmäßig wird jeder in den Quellen vorhandene UTC-Tag geprüft. Geben Sie für einen zusammenhängenden Zeitraum beide Grenzen an, damit auch vollständig fehlende Tage auffallen. Das Enddatum zählt nicht mit. Das Beispiel erwartet ausschließlich den 15. Juni.

```sh
python -m pytest -q tests/test_quality.py
dbt build --project-dir dbt --profiles-dir dbt --vars "{quality_start: '2024-06-15', quality_end: '2024-06-16'}"
```

**Einen Fehler ohne Datenänderung ausprobieren.** Wenn Sie nur den 15. Juni importiert haben, verlangt der folgende Test zusätzlich den 16. Juni. Er sollte 24 fehlende Stunden melden und mit Code 1 enden. Das Docker-Beispiel enthält den 16. Juni bereits. Setzen Sie dort das Ende auf `2024-06-18`, um den fehlenden 17. Juni zu erkennen.

```sh
dbt test --project-dir dbt --profiles-dir dbt --select assert_delivery_coverage --vars "{quality_start: '2024-06-15', quality_end: '2024-06-17'}"
```

</details>

<details>
<summary>Tägliche Importe planen und eine Woche erneut laden</summary>

Der [Airflow-DAG](dags/wattflow_daily.py) startet **täglich um 06:00 UTC**. Am 8. Januar lädt er den 1. Januar. So bleiben ERA5 sieben Kalendertage für die Veröffentlichung. Der ursprüngliche Ausführungszeitpunkt bestimmt den Zeitraum auch bei Wiederholungen nach Mitternacht. Airflow führt die Läufe nacheinander aus, da sie dieselben Auswertungstabellen verwenden. Verpasste Läufe werden mit expliziten Daten nachgeholt.

| Aufgabe | Funktion |
| --- | --- |
| `resolve_window` | Einen UTC-Tag auswählen oder eine manuelle Spanne von 1–7 Tagen prüfen. Nur die Datumsgrenzen werden weitergegeben. |
| `ingest` | Beide Quellen in einer Transaktion laden. Zwei weitere Versuche mit exponentiell wachsender Wartezeit ab fünf Minuten. |
| `check_raw` | Quelldaten für den gewünschten Zeitraum prüfen. Bei einem Fehler wird der Modellaufbau blockiert. |
| `build` | dbt-Modelle und Qualitätsprüfungen ausführen. Fehler vor einem erneuten Lauf untersuchen. |

### Airflow lokal einrichten

Die folgenden Befehle setzen Linux und Python 3.11 voraus. Verwenden Sie unter Windows eine Linux-Umgebung wie WSL2. Erstellen Sie dort zuerst die oben beschriebene Datenumgebung. Die Variablen für Import und dbt müssen auf dieselbe Datenbank zeigen. Airflow erhält wegen seiner Abhängigkeiten eine eigene virtuelle Umgebung. Führen Sie die Befehle in Bash im Hauptordner aus.

```bash
python3.11 -m venv .airflow-venv
.airflow-venv/bin/python -m pip install -r requirements-airflow.txt \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.11.txt

export AIRFLOW_HOME="$PWD/.airflow-home"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__API__HOST=127.0.0.1
export PYTHONPATH="$PWD"
export WATTFLOW_BIN="$PWD/.venv/bin"
.airflow-venv/bin/airflow standalone
```

Öffnen Sie [Airflow lokal](http://127.0.0.1:8080), melden Sie sich nach den lokalen Anweisungen an und aktivieren Sie `wattflow_daily`. Öffnen Sie für einen manuellen Lauf ein zweites Terminal im gleichen Ordner und wiederholen Sie die export-Befehle. Die Datenbankzugangsdaten bleiben in der Worker-Umgebung. Der Standalone-Modus dient der lokalen Entwicklung. [Airflow einrichten](https://airflow.apache.org/docs/apache-airflow/stable/start.html) · [Installation](https://airflow.apache.org/docs/apache-airflow/stable/installation/installing-from-pypi.html)

```bash
.airflow-venv/bin/airflow dags trigger wattflow_daily \
  --conf '{"start":"2024-10-24","end":"2024-10-31"}'
```

Dieser Lauf umfasst den 24. bis einschließlich 30. Oktober und damit die Herbstzeitumstellung. Warten Sie auf den Erfolg aller vier Aufgaben. Lösen Sie denselben Lauf zur Kontrolle erneut aus. In einer anfangs leeren Datenbank erwarten Sie 2.856 Stromwerte, 507 Wetterzeilen einschließlich der abschließenden Mitternacht, 504 Stadtstunden und 168 nationale Stundenwerte. Bei unveränderten Quellen meldet der zweite Import beide Änderungszähler mit null. Für längere Zeiträume dient das Ende eines Abschnitts als Beginn des nächsten.

Führen Sie `python -m pytest -q tests/test_orchestration.py` in der Entwicklungsumgebung aus. Der Test des Aufgabengraphen benötigt zusätzlich das Airflow SDK. Installieren Sie dafür pytest in der Airflow-Umgebung mit denselben Versionsvorgaben und starten Sie `.airflow-venv/bin/python -m pytest -q tests/test_orchestration.py`. [Worker-Befehle](wattflow/orchestration.py) · [Tests](tests/test_orchestration.py)

</details>

<details>
<summary>Versionierung und Veröffentlichungen</summary>

Unter [GitHub Releases](https://github.com/alilotfi23/WattFlow/releases) stehen die Versions-Tags und automatisch erzeugten Hinweise. Der [Release-Job](.github/workflows/ci.yml) läuft auf `main`, sobald beide CI-Jobs erfolgreich sind. [semantic-release](.releaserc.json) wertet die Commits seit dem letzten Tag aus. Beim Zusammenfassen von Commits zählt der endgültige Commit-Titel.

| Commit-Beispiel | Versionswechsel ausgehend von v1.2.3 |
| --- | --- |
| `fix: correct a delivery timestamp` | Patch → v1.2.4 |
| `feat: add offshore wind metrics` | Minor → v1.3.0 |
| `feat(api)!: rename the delivery key` | Major → v2.0.0 |

Auch ein Absatz mit `BREAKING CHANGE:` am Ende der Commit-Nachricht kennzeichnet eine inkompatible Änderung. Die größte zutreffende Änderung bestimmt den Versionssprung. Reine Dokumentationsänderungen wie `docs: explain units` lassen die Version unverändert. Tag und GitHub Release dokumentieren die Version der gesamten Anwendung.

</details>

## Mögliche Erweiterungen

- Jahreszeiten und Wochentage über ein ganzes Jahr vergleichen. Die Korrelation für Solarstrom auf Tageslichtstunden beschränken, um den gemeinsamen Tag-Nacht-Rhythmus zu berücksichtigen.
- Wetterwerte mit der installierten Leistung gewichten und Standorte auf See ergänzen, um die Windschätzung zu verbessern.
- Vor der Auktion verfügbare Wetterprognosen mit dem tatsächlichen Wetter vergleichen, um den Zusammenhang zwischen Prognosefehlern und Preisbildung zu untersuchen.

## Quellen und Nutzung

Die Stromdaten stammen von **Bundesnetzagentur | SMARD.de**. Hinweise zur Quellenangabe und zu Großhandelspreisen finden Sie bei [SMARD zur Datennutzung](https://www.smard.de/home/datennutzung). Die Wetterwerte stammen von [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) auf Grundlage von ERA5 des ECMWF über Copernicus, mit Quellenangabe gemäß [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). WattFlow hat Zeiträume ausgewählt, Zeitangaben abgeglichen und Stundensummen berechnet. Für die eigenen Beiträge des Projekts gilt die [Lizenz des Repositorys](LICENSE).
