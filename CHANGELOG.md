# Changelog

Alle nennenswerten Änderungen an PM Ring Intercom.

Ab 2026.12.1 zählt PM Ring Intercom Versionen als Kalenderversion `JJJJ.MM.N` (Tag `vJJJJ.MM.N`), wie die übrigen
Produkte von PM Networks. Home Assistant und HACS erkennen 2026.12.1 als neuer als 1.0.5.

## 2026.12.2 – 2026-12-30

Stellt das Gegensprechen unter Home Assistant 2026.12.3 wieder her. Inhaltlich gleich mit der Beta 2026.12.2.b1.

### Behoben

- **Gespräche brachen unter Home Assistant 2026.12.3 sofort ab.** Betroffen war jede Sprechverbindung, die über diese
  Integration läuft: der Knopf *Sprechen* der Karte und des Wandpanels sowie Ansagen und Anrufbeantworter von
  PM Panel Studio. Die Verbindung schien zustande zu kommen und endete nach etwa einer Sekunde, an der Tür war nichts
  zu hören. Im Protokoll stand `AttributeError: 'str' object has no attribute 'type'`.
  Ursache: Home Assistant 2026.12.3 bringt die Bibliothek `ring-doorbell` 0.11.1 mit (vorher 0.9.14). Sie führt die
  Verbindung zu Ring mit einer anderen Technik, die Integration öffnete sie noch auf dem alten Weg. Die Integration
  überlässt das Öffnen jetzt der Bibliothek. Ältere Fassungen von Home Assistant funktionieren unverändert weiter.
- **Integration startet auch ohne das Paket `websockets`.** Die neue Ring-Bibliothek bringt es nicht mehr mit. In einer
  Umgebung, in der es fehlt, hätte sich die Integration gar nicht laden lassen.
- **Push-Verbindung wurde als verbunden angezeigt, obwohl die Anmeldung gescheitert war.** Die neue Bibliothek meldet sich
  auch dann als gestartet, wenn die Anmeldung beim Push-Dienst fehlschlug. Der Sensor der Push-Verbindung zeigt in diesem
  Fall jetzt „getrennt“, und die Überwachung startet den Empfang nach drei Minuten neu. Klingeln wird in dieser Zeit wie
  bisher über die Abfrage erkannt.

### Geändert

- **Beta-Versionen.** Versionen wie `2026.12.2.b1` erscheinen auf GitHub als Vorabversion. Wer keine Vorabversionen
  eingeschaltet hat, bekommt sie nicht angeboten.

### Hinweise zum Update

- In HACS die Version `2026.12.2` laden und Home Assistant neu starten. Ohne Neustart bleibt die alte Fassung aktiv.
- Wer die Beta `2026.12.2.b1` geladen hat, bekommt mit dieser Version keine Funktionsänderung.
- Einstellungen, Entitäten und die Anmeldung bei Ring bleiben unverändert.
- Zurück zur vorigen Fassung: in HACS `2026.12.1` erneut laden und neu starten. Unter Home Assistant 2026.12.3 ist das
  Gegensprechen damit wieder gestört.

### Bekannte Einschränkungen

- Geprüft mit der alten und der neuen Ring-Bibliothek gegen einen nachgebauten Ring-Server. Mit echtem Klingeln an einer
  Ring Intercom ist diese Version bei der Veröffentlichung noch nicht geprüft.

## 2026.12.1 – 2026-12-01

### Neu

- **Lizenz.** Das Repository enthält jetzt eine `LICENSE`: proprietär, © 2026 PM Networks, alle Rechte vorbehalten
  (wie PM Panel Studio). Die Installation über HACS zur eigenen, privaten Nutzung bleibt vorgesehen. Bisher fehlte
  eine Lizenzangabe; damit war die Nutzung rechtlich nicht geregelt. Dazu `AGENTS.md` mit den Regeln für
  KI-Assistenten.
- **CHANGELOG.** Änderungen werden ab dieser Version hier festgehalten.

### Geändert

- **Kalenderversion.** `manifest.json` trägt `2026.12.1` statt `1.0.5`, die Karte meldet in der Browser-Konsole ebenfalls
  `2026.12.1` statt `1.0.0`. Die Integration selbst arbeitet wie in 1.0.5.
- **Karte `pm-intercom-card`: Vorschlag aus der eigenen Installation.** Beim Hinzufügen über den Karten-Dialog von
  Home Assistant schlug die Karte bisher feste Entitäten (`binary_sensor.haustur_klingelt`,
  `button.haustur_tur_offnen`) vor. Sie sucht jetzt in der Entitäts-Registry nach dem Klingel-Sensor und dem
  Türöffner dieser Integration, unabhängig davon, wie die Intercom in Ring heißt. Wird nichts gefunden, bleiben die
  Felder leer und die Karte zeigt keinen Türöffner. Bestehende Karten mit eingetragenen Entitäten ändern sich nicht.
- **Prüfungen und Releases auf GitHub.** Neue GitHub Actions: `ci.yml` prüft jeden PR (Python, Karte, hassfest,
  HACS-Validierung, Version und Changelog); `release.yml` legt beim Merge einer neuen Version auf `main` Tag und
  Release selbst an, mit dem passenden Abschnitt dieses Changelogs als Text.
- **README.** Abschnitt „Automationen auf das Klingeln“ statt eines Abschnitts zur Umstellung einer bestimmten
  Automation; Hinweis, dass die Entitäts-IDs vom Gerätenamen abhängen; neue Abschnitte „Versionen“ und „Lizenz“.

### Hinweise zum Update

- HACS bietet das Update über das GitHub-Release `v2026.12.1` an. Ohne Release zeigt HACS den Stand von `main`.
- Nach dem Update Home Assistant neu starten und den Browser-Cache leeren, damit die geänderte Karte geladen wird.
  Einstellungen und Entitäten bleiben unverändert.
