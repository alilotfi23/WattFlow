[English](README.md) · **Deutsch**

# WattFlow

**Wie hängen Wind, Sonneneinstrahlung und Temperatur mit der Erzeugung von Strom aus erneuerbaren Energien und den Strompreisen in Deutschland zusammen?**

Stellen Sie sich einen sonnigen Samstag vor. In ganz Deutschland liefern Solaranlagen Strom, während viele Fabriken weniger Strom verbrauchen als an einem Werktag. Was passiert dann mit dem Strompreis? WattFlow ordnet Wetter, Stromerzeugung, Verbrauch und Großhandelspreise auf einer gemeinsamen Zeitachse an. So lässt sich diese Frage Stunde für Stunde untersuchen.

## Was die Beispielwoche zeigt

Vom **10. bis 16. Juni 2024 nach UTC** erzeugte Deutschland **4.406 GWh** Strom aus Wind und Sonne. Der Day-Ahead-Preis für Deutschland–Luxemburg lag im Mittel bei **63,94 €/MWh** und war in **20 von 168 Stunden** negativ. In Stunden mit höherer Wind- und Solarstromerzeugung waren die Preise tendenziell niedriger.

Die Tabelle vergleicht Werte derselben Lieferstunde. Eine Pearson-Korrelation nahe +1 bedeutet, dass beide Größen meist gemeinsam steigen. Nahe −1 bewegen sie sich meist in entgegengesetzte Richtungen. Ein Wert nahe null weist auf einen schwachen linearen Zusammenhang hin.

| Stundenvergleich | Korrelation |
| --- | ---: |
| Sonneneinstrahlung und Solarstrom | +0,974 |
| Windgeschwindigkeit und Windstrom an Land | +0,602 |
| Temperatur und Netzlast | +0,178 |
| Sonneneinstrahlung und Preis | −0,395 |
| Windgeschwindigkeit und Preis | −0,515 |
| Temperatur und Preis | −0,305 |
| Gesamterzeugung aus Wind und Sonne und Preis | −0,649 |

Der Tagesrhythmus erklärt einen Teil des starken Zusammenhangs mit der Sonneneinstrahlung. Nachts gehen sowohl die Einstrahlung als auch die Solarstromerzeugung gegen null. Eine einzelne Juniwoche erlaubt keine Aussage über den Winterverbrauch oder die genaue Preiswirkung einer Windänderung. Hamburg, Berlin und München gehen gleich gewichtet in die Wetterwerte ein. Die landesweite Stromerzeugung hängt von den Standorten der Anlagen ab.

Nach dem Start von Compose können Sie die Tabelle mit der [Referenzabfrage](sql/reference_week.sql) nachrechnen. Die Datumsgrenzen bleiben auch nach weiteren Airflow-Importen gleich. Datenanbieter können historische Werte nachträglich korrigieren.

```sh
docker compose cp sql/reference_week.sql postgres:/tmp/reference_week.sql
docker compose exec -T postgres psql -U grafana_reader -d wattflow -f /tmp/reference_week.sql
```

## Schnellstart mit Docker Compose

Installieren Sie Git, Python ab 3.11 und Docker mit dem Compose-Plugin ab Version 2. Verwenden Sie Linux-Container. Beim ersten Start werden Images und eine Woche echter öffentlicher Daten geladen. Halten Sie die lokalen Ports 3000 und 8080 frei.

```sh
git clone https://github.com/alilotfi23/WattFlow.git
cd WattFlow
python scripts/setup_env.py
docker compose up --build --wait --wait-timeout 600
```

Das [Einrichtungsskript](scripts/setup_env.py) erzeugt zufällige Passwörter in der lokalen Datei `.env` und behält eine vorhandene Datei bei. Bewahren Sie die Datei mit den Datenvolumes auf. Eine Änderung in der Datei allein aktualisiert kein Passwort in einer bereits initialisierten Datenbank.

1. Öffnen Sie [WattFlow in Grafana](http://127.0.0.1:3000/d/wattflow). Melden Sie sich als `admin` mit `GRAFANA_PASSWORD` aus `.env` an. Das Dashboard zeigt zunächst den 10. bis 16. Juni 2024 in UTC. Drei Kennzahlen zeigen Energie, Durchschnittspreis und Stunden mit negativen Preisen. Vier Diagramme vergleichen Erzeugung und Preise, Einstrahlung und Solarstrom, Wind und Windstrom an Land sowie Temperatur und Verbrauch. Wählen Sie über den Zeitraum eine andere geladene Woche aus.
2. Öffnen Sie [Airflow](http://127.0.0.1:8080) und prüfen Sie `wattflow_daily`. Lesen Sie die lokalen Zugangsdaten vertraulich mit `docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated` aus. Die Zeitplanung läuft unabhängig vom ersten Import. Der Container `bootstrap` endet nach erfolgreichem Import und Prüfung mit Code 0.
3. Prüfen Sie alle sieben Panels mit `python scripts/check_dashboard.py`. Bei Startproblemen helfen `docker compose ps -a` und `docker compose logs bootstrap`. Wiederholen Sie nach der Korrektur den Startbefehl. Mit `docker compose down` beenden Sie die Dienste und behalten die benannten Volumes.

[Compose](docker-compose.yml) betreibt PostgreSQL im internen Netzwerk. Grafana liest das Analyseschema mit einer eigenen Rolle. Airflow läuft lokal im Standalone-Modus mit einem eigenen Volume für Metadaten. Der [CI-Workflow](.github/workflows/ci.yml) prüft Python und dbt bei Pull Requests und startet bei Pushes zusätzlich den gesamten Aufbau. Die [Dashboard-Definition](grafana/dashboards/wattflow.json) wird automatisch eingelesen. Die folgenden Einzelanleitungen dienen dem direkten Betrieb einzelner Komponenten.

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
    A["Airflow · täglicher Lauf oder Nachladen"] --> P
    B["Compose · Beispielwoche"] --> P
    S["SMARD: Strom und Preise"] --> P["Python: Daten abrufen"]
    W["Open-Meteo: Wetter"] --> P
    P --> R[("PostgreSQL: Originaldaten")]
    R --> Q{"Rohdatenprüfung bestanden?"}
    Q -->|Ja| D["dbt: Zeiten und Einheiten vereinheitlichen"]
    Q -->|Nein| F["Lauf als fehlgeschlagen melden"]
    D --> H[("Stundentabellen")]
    H --> T["dbt: Modelle prüfen"]
    T -->|Fehler| F
    H --> G["Grafana: Stundenwerte lesen"]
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

## Echte Daten in PostgreSQL laden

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
ruff check wattflow tests
```

Setzen Sie für den PostgreSQL-Test `TEST_DATABASE_URL` auf eine separate Testdatenbank ohne Schema `raw`. Der Test macht seine Änderungen rückgängig und wird bei fehlender Variable übersprungen. Geprüft werden Wiederholungen, Korrekturen und das Zurückrollen nach einem absichtlich ausgelösten Schreibfehler. [Import](wattflow/ingest.py) · [Datenquellen](wattflow/sources.py) · [HTTP-Wiederholungen](wattflow/http.py) · [Tests](tests/test_ingest.py)

## Stundentabellen mit dbt erstellen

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

## Datenqualität prüfen

Verwenden Sie `dbt build` für einen geprüften Lauf. Ein fehlgeschlagener Test liefert einen Fehlercode. Verwenden Sie die Ergebnisse erst nach erfolgreichem Abschluss des gesamten Befehls. dbt kann einzelne Tabellen bereits speichern, bevor eine spätere Prüfung fehlschlägt. Korrigieren oder laden Sie die betroffenen Daten erneut und wiederholen Sie den Lauf.

- [Quellprüfungen](dbt/models/staging/sources.yml) erkennen fehlende Werte, unbekannte Städte, Datenreihen und Zeitauflösungen. Negative Strompreise und Temperaturen sind zulässig. Negative Windgeschwindigkeiten und Einstrahlungswerte führen zu einem Fehler.
- [Tabellenprüfungen](dbt/models/marts/models.yml) kontrollieren eindeutige Schlüssel und die Zuordnung von Messwerten zu Stunden und Städten. [Eigene SQL-Prüfungen](dbt/tests/) kontrollieren vollständige Liefertage, drei Städte je Stunde, die Berliner Zeitumstellung und die Übereinstimmung der nationalen Summen mit den Quelldaten.
- [Offline-Tests in Python](tests/test_quality.py) simulieren fehlende, doppelte und ungültige Werte. Ein Berliner Kalendertag kann 92 oder 100 Viertelstunden umfassen. Ein vollständiger UTC-Tag hat immer 96.

Standardmäßig wird jeder in den Quellen vorhandene UTC-Tag geprüft. Geben Sie für einen zusammenhängenden Zeitraum beide Grenzen an, damit auch vollständig fehlende Tage auffallen. Das Enddatum zählt nicht mit. Das Beispiel erwartet ausschließlich den 15. Juni.

```sh
python -m pytest -q tests/test_quality.py
dbt build --project-dir dbt --profiles-dir dbt --vars "{quality_start: '2024-06-15', quality_end: '2024-06-16'}"
```

**Einen Fehler ohne Datenänderung ausprobieren.** Erweitern Sie in einer Datenbank mit ausschließlich dem Juni-Beispiel das erwartete Ende auf den 17. Juni. Die folgende reine Leseprüfung sollte 24 fehlende Stunden am 16. Juni melden und mit Code 1 enden. Falls dieser Tag bereits geladen wurde, wählen Sie ein anderes fehlendes Datum.

```sh
dbt test --project-dir dbt --profiles-dir dbt --select assert_delivery_coverage --vars "{quality_start: '2024-06-15', quality_end: '2024-06-17'}"
```

## Tägliche Importe planen und eine Woche erneut laden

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

## Das Beispiel überprüfen

Installieren Sie Python ab Version 3.11 und öffnen Sie ein Terminal im Ordner dieser README-Datei. Die Prüfungen lesen die mitgelieferten Beispieldaten ohne Internetzugang und benötigen nur die Python-Standardbibliothek.

```sh
python -B -m unittest discover -s tests -v
```

Erwarten Sie drei Prüfungen und die Meldung `OK`. Geprüft werden Zeitstempel und Stromwerte, die Solarstromsumme und der negative Preis sowie die Wetterwerte aus dem Beispiel. Eine Fehlermeldung zeigt, welcher Teil des Beispiels von den gespeicherten Dateien abweicht. Die Prüfungen beziehen sich auf die Beispieldaten.

[Quellen, Feldbeschreibungen und direkte Abfragen](docs/phase-1/README.de.md) · [Beispieldateien](docs/phase-1/samples/) · [Testcode](tests/test_phase1_samples.py)

## Versionierung und Veröffentlichungen

Unter [GitHub Releases](https://github.com/alilotfi23/WattFlow/releases) stehen die Versions-Tags und automatisch erzeugten Hinweise. Der [Release-Job](.github/workflows/ci.yml) läuft auf `main`, sobald beide CI-Jobs erfolgreich sind. [semantic-release](.releaserc.json) wertet die Commits seit dem letzten Tag aus. Beim Zusammenfassen von Commits zählt der endgültige Commit-Titel.

| Commit-Beispiel | Versionswechsel ausgehend von v1.2.3 |
| --- | --- |
| `fix: correct a delivery timestamp` | Patch → v1.2.4 |
| `feat: add offshore wind metrics` | Minor → v1.3.0 |
| `feat(api)!: rename the delivery key` | Major → v2.0.0 |

Auch ein Absatz mit `BREAKING CHANGE:` am Ende der Commit-Nachricht kennzeichnet eine inkompatible Änderung. Die größte zutreffende Änderung bestimmt den Versionssprung. Reine Dokumentationsänderungen wie `docs: explain units` lassen die Version unverändert. Tag und GitHub Release dokumentieren die Version der gesamten Anwendung.

## Mögliche Erweiterungen

- Jahreszeiten und Wochentage über ein ganzes Jahr vergleichen. Die Korrelation für Solarstrom auf Tageslichtstunden beschränken, um den gemeinsamen Tag-Nacht-Rhythmus zu berücksichtigen.
- Wetterwerte mit der installierten Leistung gewichten und Standorte auf See ergänzen, um die Windschätzung zu verbessern.
- Vor der Auktion verfügbare Wetterprognosen mit dem tatsächlichen Wetter vergleichen, um den Zusammenhang zwischen Prognosefehlern und Preisbildung zu untersuchen.

## Quellen und Nutzung

Die Stromdaten stammen von **Bundesnetzagentur | SMARD.de**. Hinweise zur Quellenangabe und zu Großhandelspreisen finden Sie bei [SMARD zur Datennutzung](https://www.smard.de/home/datennutzung). Die Wetterwerte stammen von [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) auf Grundlage von ERA5 des ECMWF über Copernicus, mit Quellenangabe gemäß [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). WattFlow hat Zeiträume ausgewählt, Zeitangaben abgeglichen und Stundensummen berechnet. Für die eigenen Beiträge des Projekts gilt die [Lizenz des Repositorys](LICENSE).
