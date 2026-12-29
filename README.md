<p align="center">
  <a href="https://pm-networks.com"><img src="docs/images/banner.png" alt="PM Ring Intercom – Klingeln sofort erkennen, Intercom-Audio im Browser" width="100%"></a>
</p>

<p align="center">
  <a href="https://pm-networks.com"><img src="https://img.shields.io/badge/Website-pm--networks.com-784295?style=flat-square" alt="Website pm-networks.com"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Integration-443171?style=flat-square" alt="HACS Integration"></a>
  <img src="https://img.shields.io/badge/Version-2026.12.2-262252?style=flat-square" alt="Version 2026.12.2">
</p>

# PM Ring Intercom

Eigene Home-Assistant-Integration für die **Ring Intercom** an der Haus- oder Wohnungstür (erprobt an einer Siedle HT 511-01).
Sie erfasst das Klingeln wieder sofort und stellt das **Intercom-Audio** für ein Gespräch über den Browser bereit.

> **PM Networks:** weitere Integrationen und Apps für Home Assistant auf [pm-networks.com](https://pm-networks.com).

Ausgangspunkt ist die Diagnose vom 07.10.2026: Die offizielle Ring-Integration meldet seit Ende September kein Klingeln der Intercom mehr. Das Entsperren kommt dagegen sekundengenau an.

## Ursache, soweit aus dem Code belegbar

`ring_doorbell` (Version 0.9.14, von HA 2026.9 genutzt) ordnet jede Push-Nachricht über eine feste Tabelle `PUSH_NOTIFICATION_KINDS` zu.

- Eine Kategorie, die nicht in der Tabelle steht, wird zu `"Unknown"`. Die offizielle Integration verwirft sie still.
- Eine Nachricht mit abweichendem Aufbau, etwa ohne `event.ding`, löst einen `KeyError` aus und geht ebenfalls verloren.
- Das Entsperren kommt über das alte `gcmData`-Format mit fester Aktion. Deshalb funktioniert es weiterhin.

Das neue Merkmal `ding_call` in der Diagnose spricht dafür, dass Ring das Klingeln inzwischen als Anruf mit neuer Kategorie zustellt. Endgültig belegt ist das erst mit dem ersten Mitschnitt (siehe *Diagnose*).

## Funktionsweise

1. **Eigener Push-Empfang.** Die Integration meldet sich als eigener Client bei Ring an („PMNetwork-HomeControl“ im Control Center) und registriert ein eigenes FCM-Token. Jede Rohnachricht wird tolerant ausgewertet. Alles mit *ding*, *intercom* oder *call* in Kategorie oder Subtyp gilt als Klingeln, *unlock* und *motion* nicht.
2. **Abfrage als Rückfallebene.** Alle 15 Sekunden (einstellbar) wird die Historie der Intercom gelesen. Ein Klingeln, das per Push ausblieb, wird so spätestens nach etwa 15 Sekunden gemeldet. Die offizielle Integration braucht dafür rund 60 Sekunden.
3. **Entprellung.** Push und Abfrage melden dasselbe Klingeln nur einmal (über die Ding-ID und ein Zeitfenster von 90 Sekunden).
4. **Push-Überwachung.** Alle 30 Sekunden und 15 Sekunden nach jedem Start wird der FCM-Client selbst geprüft, nicht nur der Startmerker von `ring_doorbell`. Hat er sich beendet oder ist er länger als 3 Minuten nicht angemeldet, wird der Empfang neu gestartet (bei wiederholten Ausfällen mit wachsender Wartezeit bis 15 Minuten). Fällt er zweimal hintereinander aus, ohne dazwischen 10 Minuten störungsfrei zu laufen, typischerweise durch eine nicht entschlüsselbare Nachricht, die nach jeder Anmeldung erneut zugestellt wird, verwirft die Integration die FCM-Zugangsdaten und registriert sich neu bei FCM und Ring. Zwischen zwei Neuregistrierungen liegen mindestens 30 Minuten, danach jeweils doppelt so lange (bis 12 Stunden).
5. **Anmeldung bei Ring stündlich erneuern.** Die Intercom schickt keine Bewegungsmeldungen, ein stiller Push-Kanal fällt daher erst beim nächsten Klingeln auf. Damit Ring nach Sitzungs- oder Tokenwechseln weiter zustellt, wird das FCM-Token stündlich per neuer Sitzung und Geräte-PATCH erneut angemeldet. Der Empfang läuft dabei weiter.
6. **Selbstheilung bei stillem Ausfall.** Findet nur die Abfrage ein Klingeln, obwohl der Push als verbunden gilt, wird das Token sofort neu bei Ring angemeldet. Passiert das innerhalb von 24 Stunden erneut, registriert sich die Integration vollständig neu bei FCM und Ring (frühestens 30 Minuten nach der letzten Neuregistrierung).
7. **Härtung von firebase_messaging.** `dh` und `salt` werden nach Namen gelesen und die Base64-Auffüllung ergänzt (Vorbild: Upstream-PRs sdb9696/firebase-messaging #37 und #43). Eine trotzdem nicht auswertbare Nachricht wird verworfen und bestätigt, statt den FCM-Client zu beenden. Die Härtung wirkt prozessweit, also auch für die offizielle Ring-Integration.
8. **Kein Neuladen beim Token-Refresh.** Der Eintrag wird nur neu geladen, wenn sich die Optionen ändern. Token-Refresh und neue FCM-Zugangsdaten werden nur gespeichert.

## Entitäten

Sie hängen über die MAC-Adresse am bestehenden Gerät „Haustür“.

| Entität (voraussichtliche ID) | Zweck |
|---|---|
| `event.haustur_klingeln_live` | Ereignis `ring` bei jedem Klingeln. Die Attribute nennen Quelle (`push`, `abfrage`, `test`) und Verzögerung. |
| `binary_sensor.haustur_klingelt` | Nach dem Klingeln 30 Sekunden lang `on`. Geeignet für PM Panel Studio (`ereignis_ausloeser`). |
| `sensor.haustur_intercom_audio` | `bereit` oder `gespraech`. |
| `button.haustur_tur_offnen` | Öffnet die Haustür über die Intercom. Übernimmt die ID des Knopfs der offiziellen Ring-Integration. |
| `binary_sensor.haustur_push_verbindung` | Diagnose: Push-Empfang tatsächlich aktiv, Zähler, Abfragestatus, `push_fehler`, `letzte_push_nachricht`, `push_neustarts`, `push_neuregistrierungen`, `push_stille_ausfaelle`, `push_ring_anmeldung_um`, `push_ring_anmeldung_ok`, `push_verworfene_nachrichten`. |
| `sensor.haustur_letzte_push_meldung` | Diagnose: Kategorie der zuletzt empfangenen Ring-Nachricht. |

Zusätzlich gibt es das Bus-Ereignis `pm_ring_intercom_ding` und den Dienst `pm_ring_intercom.klingeln_simulieren`.

## Installation

1. HACS → Benutzerdefinierte Repositories → `https://github.com/D0GC/pm-networks-ring`, Typ *Integration*.
   Alternativ den Ordner `custom_components/pm_ring_intercom` nach `/config/custom_components/` kopieren.
2. Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → *PM Ring Intercom* hinzufügen. Mit dem Ring-Konto anmelden und den Bestätigungscode eingeben.

Die offizielle Ring-Integration bleibt für die übrigen Ring-Geräte bestehen. Für die Intercom liefert sie nur noch Lautstärken, Batterie und Signal; Klingeln und Türöffner kommen aus PM Ring Intercom.

## Automationen auf das Klingeln

Die Entitäts-IDs richten sich nach dem Namen der Intercom in Ring. Die Beispiele gehen von einem Gerät „Haustür“ aus.
Bestehende Automationen, die bisher auf die offizielle Ring-Integration hören, stellen Sie am besten auf einen
Zustandsauslöser auf das neue Ereignis um:

```yaml
triggers:
  - trigger: state
    entity_id: event.haustur_klingeln_live
    not_from: unavailable
conditions:
  - condition: state
    entity_id: event.haustur_klingeln_live
    attribute: event_type
    state: ring
```

Eine Prüfung ohne echtes Klingeln ist mit `pm_ring_intercom.klingeln_simulieren` möglich.

## Intercom-Audio (experimentell)

Ring baut Live-Gespräche über einen eigenen WebRTC-Signalisierungsdienst auf (`live_view`). `ring_doorbell` nutzt ihn nur für Kameras und fordert dort immer Video an. Die Integration fordert für die Intercom **nur Audio** an. Der Ton läuft direkt zwischen Browser und Ring, Home Assistant vermittelt nur den Verbindungsaufbau.

**Ob Ring eine solche Sitzung für die Intercom annimmt, ist nicht belegt.** Die Ring-App bietet für die Intercom Live-Audio an, und das Gerät hat Mikrofon- und Sprachlautstärke. Die Schnittstelle ist dieselbe. Der erste Versuch zeigt es. Die gesamte Signalisierung wird mitgeschnitten (Diagnose-Download, Abschnitt `audio_signalisierung`).

### Karte

Die Integration liefert die Karte `custom:pm-intercom-card` mit, eine Ressource ist nicht nötig. Beim Hinzufügen über
den Karten-Dialog trägt sie Klingel-Sensor und Türöffner dieser Integration selbst ein, gleich wie die Intercom heißt.

```yaml
type: custom:pm-intercom-card
titel: Haustür
klingelt: binary_sensor.haustur_klingelt
tueroeffner: button.haustur_tur_offnen
```

Knöpfe: *Sprechen*, *Stumm*, *Auflegen* und *Tür öffnen* (2 Sekunden halten).

**Voraussetzung:** Browser geben das Mikrofon nur in einem sicheren Kontext frei, also über HTTPS (Nabu Casa, Let's Encrypt) oder `localhost`. Über `http://homeassistant.local:8123` oder `http://…:8098` bleibt das Mikrofon gesperrt. Das Wandpanel braucht ein Gerät mit Mikrofon und Lautsprecher. Das NSPanel hat beides nicht.

### WebSocket-Schnittstelle (für PM Panel Studio)

| Befehl | Daten | Antwort |
|---|---|---|
| `pm_ring_intercom/audio/start` | `offer` (SDP des Browsers mit Mikrofonspur), optional `entry_id` | Abonnement. Ereignisse: `session` (`session_id`), `answer` (`answer`), `candidate` (`candidate.candidate`, `candidate.sdpMLineIndex`), `error` (`code`, `message`), `closed`. Abbestellen beendet das Gespräch. |
| `pm_ring_intercom/audio/candidate` | `session_id`, `candidate`, `sdp_m_line_index` | Ergebnis ohne Daten. |

Die Karte in `custom_components/pm_ring_intercom/www/pm-intercom-card.js` ist die Referenzimplementierung.

## Diagnose

- `sensor.haustur_letzte_push_meldung` zeigt nach dem nächsten Klingeln die tatsächliche Kategorie.
- *Diagnose herunterladen* am Integrationseintrag enthält die letzten 20 Push-Nachrichten (geschwärzt) und den Mitschnitt der Audio-Signalisierung.
- Ausführliches Protokoll:

```yaml
logger:
  logs:
    custom_components.pm_ring_intercom: debug
```

Eingriffe der Push-Überwachung stehen als Warnung im Protokoll (`Push-Überwachung: …`); `push_fehler` nennt den letzten Grund, etwa `FCM-Client hat sich beendet (Zustand STOPPING): Unknown error: Incorrect padding, …`. Der Wert wird nach 10 Minuten störungsfreiem Empfang gelöscht, `push_fehler_um` bleibt stehen.

Meldet `binary_sensor.haustur_push_verbindung` das Klingeln dauerhaft nur unter `klingeln_nur_per_abfrage`, stellt Ring der Intercom keinen Push für diesen Client zu. Dann trägt die Abfrage allein.

## Symbol und Logo

Die Integration bringt Symbol und Logo im PM-Networks-Design selbst mit (`custom_components/pm_ring_intercom/brand/`,
ab Home Assistant 2025.3). Sichtbar werden sie nach einem Neustart von Home Assistant; gegebenenfalls den
Browser-Cache leeren.

## Versionen

Ab 2026.12.1 folgen die Versionen dem Kalenderschema `JJJJ.MM.N` (Tag `vJJJJ.MM.N`). Home Assistant und HACS
erkennen 2026.12.1 als neuer als 1.0.5. Beta-Versionen tragen die Nummer der kommenden Version mit `.bM`
(z. B. `2026.12.2.b1`) und erscheinen auf GitHub als Vorabversion; HACS bietet sie nur an, wenn Vorabversionen für
dieses Repository eingeschaltet sind. Änderungen stehen im [CHANGELOG](CHANGELOG.md).

## Lizenz

Proprietär, alle Rechte vorbehalten, siehe [LICENSE](LICENSE). © 2026 PM Networks. Die Installation über HACS zur
eigenen, privaten Nutzung ist vorgesehen; weitere Rechte werden nicht eingeräumt.

## Entwicklung

```bash
pip install pytest-homeassistant-custom-component
pytest tests
```

---

<p align="center"><a href="https://pm-networks.com"><b>pm-networks.com</b></a> · <sub>© 2026 PM Networks</sub></p>
