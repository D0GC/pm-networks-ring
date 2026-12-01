# Changelog

Alle nennenswerten Änderungen an PM Ring Intercom.

Ab 2026.12.1 zählt PM Ring Intercom Versionen als Kalenderversion `JJJJ.MM.N` (Tag `vJJJJ.MM.N`), wie die übrigen
Produkte von PM Networks. Home Assistant und HACS erkennen 2026.12.1 als neuer als 1.0.5.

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
