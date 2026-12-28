[English](README.md) · **Deutsch** · [WattFlow](../../README.de.md)

# Datenquellen und Feldbeschreibungen

## Analysezeitraum

Der Zeitraum beginnt am `2024-01-01T00:00Z` und endet unmittelbar vor `2025-01-01T00:00Z`. Die erste Grenze zählt mit, die zweite gehört zum nächsten Zeitraum. Dieses Schaltjahr umfasst vier Jahreszeiten und beide Zeitumstellungen. Für das ganze Jahr erwarten wir 8.784 Stunden, 35.136 Viertelstunden je Energiereihe, 8.784 Preise und 26.352 stündliche Wetterdatensätze über drei Orte. Die Dateien unten enthalten kleinere Ausschnitte.

Für die Zuordnung gilt UTC, für lokale Kalendertage `Europe/Berlin`. Die [Frühlingswoche](https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1711321200000.json) enthält am 31. März 2024 nach Berliner Ortszeit 92 verschiedene Zeitstempel für Solarstrom, die [Herbstwoche](https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1729461600000.json) am 27. Oktober 100. Gezählt wird von einer lokalen Mitternacht bis zur nächsten. Ein gewöhnlicher Tag hat 96 Viertelstunden.

## SMARD · Bundesnetzagentur

Beide Diagrammschnittstellen lieferten JSON über HTTPS ohne Anmeldung. Die Schnittstellen der Website können sich ändern. Die geprüften öffentlichen Hinweise nennen für diese Pfade keine feste Abfragerate. Wir planen höchstens eine Anfrage pro Sekunde, ohne parallele Abrufe, mit Wiederverwendung des Index und Beachtung von `Retry-After`. Die Grenze von zwei Jahren pro Datei gilt für das [Downloadcenter](https://www.smard.de/en/downloadcenter/download-market-data/).

```text
GET https://www.smard.de/app/chart_data/{id}/DE/index_{resolution}.json
GET https://www.smard.de/app/chart_data/{id}/DE/{id}_DE_{resolution}_{start_ms}.json
```

1. Lesen Sie den [Index](https://www.smard.de/app/chart_data/4068/DE/index_quarterhour.json) je Reihe und Auflösung. Nehmen Sie den letzten Dateibeginn vor oder genau am gewünschten Anfang und alle folgenden Dateianfänge vor dem Ende. Fehlt die erste Datei, ist die Abdeckung unvollständig.
2. Setzen Sie jeden Dateibeginn als `start_ms` ein und behalten Sie nur Werte im Zeitraum. Die [Beispielwoche](https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1717970400000.json) beginnt am 10. Juni um Mitternacht in Berlin, also am 9. Juni um 22 Uhr UTC. Verwenden Sie bei Zeitumstellungen die tatsächlichen Indexwerte, da eine Woche von 168 Stunden abweichen kann.

| Feld | Typ, Bedeutung und Verwendung |
| --- | --- |
| `id`, `DE`, `resolution` | URL-Parameter für Datenreihe, Gebiet und Intervalllänge |
| `timestamps[]`, `start_ms` | Ganze Millisekunden seit Unix-Zeitbeginn zur Auswahl der Quelldateien |
| `meta_data.version` | Ganzzahlige Dateiversion zum Erkennen von Formatänderungen |
| `meta_data.created` | Erstellungszeit der Datei in Unix-Millisekunden zum Nachvollziehen von Änderungen |
| `series[][0]` | Beginn des Lieferintervalls in Unix-Millisekunden zur zeitlichen Zuordnung |
| `series[][1]` | Zahlenwert mit der unten angegebenen Einheit. Nullwert im Sinne von JSON-null bedeutet fehlende Angabe |

| ID | Feld | Zweck |
| --- | --- | --- |
| [4068](samples/smard-4068.json) | `solar_mwh` | Solarstrom im Vergleich zur Einstrahlung |
| [4067](samples/smard-4067.json) | `wind_onshore_mwh` | Windstrom an Land im Vergleich zur Windgeschwindigkeit |
| [1225](samples/smard-1225.json) | `wind_offshore_mwh` | Separate Windstromerzeugung auf See für geografische Vergleiche |
| [410](samples/smard-410.json) | `grid_load_mwh` | [Netzlast](https://www.smard.de/page/en/wiki-article/6078/6036/electricity-consumption) als Nachfrageindikator. Eigenverbrauch außerhalb des Netzes bleibt unberücksichtigt |
| [4169](samples/smard-4169.json) | `day_ahead_eur_per_mwh` | Lieferpreis für Deutschland–Luxemburg einschließlich negativer Werte |

Reihe, Gebiet, Auflösung und Intervallbeginn kennzeichnen eine Beobachtung. Die Erstellungszeit kann sich bei Korrekturen ändern. Je Energiereihe werden vier vollständige Werte der Auflösung `quarterhour` in MWh zur Stundensumme addiert.

Preisindizes waren für `quarterhour`, `hour`, `day`, `week`, `month` und `year` abrufbar. Für 2024 gilt `hour`. Teilen Sie Zeiträume am Übergang `2025-09-30T22:00Z`. Ab diesem Zeitpunkt gilt `quarterhour`. Vier vollständige Preise in €/MWh ergeben gleich gewichtet den zeitlichen Mittelwert unabhängig vom Handelsvolumen. [Marktumstellung](https://www.smard.de/en/15-minute-wholesale-prices-available-218078) · [Woche der Umstellung](https://www.smard.de/app/chart_data/4169/DE/4169_DE_quarterhour_1759096800000.json)

## Open-Meteo · ERA5

[Direkte Abfrage](https://archive-api.open-meteo.com/v1/archive?latitude=53.55,52.52,48.14&longitude=9.99,13.41,11.58&start_date=2024-06-15&end_date=2024-06-16&hourly=temperature_2m,wind_speed_10m,shortwave_radiation&models=era5&timezone=GMT&wind_speed_unit=kmh&temperature_unit=celsius&timeformat=iso8601) · [Vollständige Antwort](samples/open-meteo.json) · [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)

```text
GET https://archive-api.open-meteo.com/v1/archive
```

Für den kostenlosen nichtkommerziellen Zugang ist kein Schlüssel erforderlich. Bleiben Sie unter 600 Aufrufen pro Minute, 5.000 pro Stunde und 10.000 pro Tag. Das angegebene Monatskontingent beträgt 300.000. Umfang und Anzahl der Orte sind bei der Planung zu berücksichtigen. [Bedingungen](https://open-meteo.com/en/terms) · [Kontingente](https://open-meteo.com/en/pricing)

- Mit `models=era5` erhalten wir ab 1940 eine einheitliche stündliche Reanalyse im 0,25°-Raster (etwa 25 km). Eine Reanalyse kombiniert Beobachtungen mit einem Wettermodell. Für tägliche Abrufe planen wir sieben Tage Abstand ein, da ERA5 gewöhnlich fünf Tage verzögert ist und die letzte Stunde den nächsten Mitternachtswert benötigt.
- Verwenden Sie `start_date` und `end_date` (YYYY-MM-DD) vom Monatsersten bis einschließlich des nächsten Monatsersten. Vom zusätzlichen Tag wird nur die Einstrahlung um Mitternacht für die letzte Stunde des Vormonats benötigt. Bei `timezone=GMT` und `timeformat=iso8601` gelten Zeitangaben ohne expliziten Versatz als UTC.
- Fordern Sie die drei unten genannten `hourly`-Variablen mit `temperature_unit=celsius` und `wind_speed_unit=kmh` an. Tageswerte verlieren den für Stromvergleiche benötigten Stundenbezug.

| Ort | Angefragte Breite, Länge | Gitterpunkt der Antwort | Gegend |
| --- | --- | --- | --- |
| `hamburg` | 53.55, 9.99 | 53.5, 10.0 | Norden, küstennah |
| `berlin` | 52.52, 13.41 | 52.5, 13.5 | Östliches Binnenland |
| `munich` | 48.14, 11.58 | 48.25, 11.5 | Süden |

Senden Sie die WGS84-Listen `latitude` und `longitude` paarweise in dieser Reihenfolge. Ein Ort liefert ein Objekt, mehrere Orte liefern eine Liste von Objekten. Prüfen Sie die Position anhand des erwarteten Gitterpunkts. Ortskennung, Modell und UTC-Zeit kennzeichnen einen Datensatz. Bilden Sie je Wettergröße den ungewichteten Mittelwert nur bei vollständigen Angaben für alle drei Orte.

| Antwortfeld | Bedeutung und Zweck |
| --- | --- |
| `latitude`, `longitude` | Modellkoordinaten in Grad zur Zuordnung der Stadt |
| `elevation` | Höhe in Metern zur Einordnung lokaler Temperaturunterschiede |
| `timezone`, `timezone_abbreviation`, `utc_offset_seconds` | Zeitzone, Kürzel und Abweichung in Sekunden. Erwartet werden GMT und null Sekunden |
| `generationtime_ms` | Verarbeitungsdauer des Servers in Millisekunden für die Fehlersuche |
| `hourly_units` | Format und Einheit je Liste zur Prüfung vor der Berechnung |
| `hourly.time[]` | ISO-8601-Zeitangaben für dieselbe Position in allen Listen |
| `hourly.temperature_2m[]` | Lufttemperatur in 2 m Höhe in °C zu Stundenbeginn für den Vergleich mit der Nachfrage |
| `hourly.wind_speed_10m[]` | Windgeschwindigkeit in 10 m Höhe in km/h zu Stundenbeginn für den Vergleich mit Windstrom |
| `hourly.shortwave_radiation[]` | Mittlere Einstrahlung auf eine horizontale Fläche in W/m² über die vergangene Stunde für den Vergleich mit Solarstrom |

## Rohdatenbeispiele und Prüfung

Der [Indexauszug](samples/smard-index.json) enthält drei Dateianfänge. Die Solardatei enthält alle 672 Intervalle der Woche. Wind-, Last- und Preisbeispiele enthalten die ursprünglichen Metadaten und die Stunde ab dem 15. Juni 2024 um 12 Uhr UTC. Die Wetterantwort umfasst alle 432 Werte für drei Städte, drei Variablen und 48 Stunden am 15. und 16. Juni. Es folgen Auszüge aus der Windstromreihe an Land und dem Objekt `hourly` für Hamburg.

```json
{
  "meta_data": {"version": 1, "created": 1742246632051},
  "series": [[1718452800000, 3096.25], [1718453700000, 3007.5]]
}
```

```json
{
  "time": ["2024-06-15T12:00", "2024-06-15T13:00"],
  "temperature_2m": [16.3, 16.9],
  "wind_speed_10m": [23.2, 24.3],
  "shortwave_radiation": [708, 583]
}
```

Führen Sie den Befehl im Hauptordner des Repositorys mit Python ab Version 3.11 aus. Die drei Offline-Prüfungen verwenden die gespeicherten Dateien. Live-Werte können sich nach Korrekturen ändern. Die Verarbeitungsdauer hängt von der Anfrage ab.

```sh
python -B -m unittest discover -s tests -v
```

[Bundesnetzagentur | SMARD.de](https://www.smard.de/en/datennutzung) · [Open-Meteo](https://open-meteo.com/) · ECMWF ERA5 / Copernicus · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
