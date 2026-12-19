# wit.proxmox (Deutsch)

`wit.proxmox` installiert und konfiguriert Proxmox Backup Server (PBS) auf einem einfachen Debian-Host mit Ansible. Die Rolle ist standardmäßig deaktiviert und verändert einen Host nur nach ausdrücklichem Opt-in im Inventory.

Das aktuelle MVP ist bewusst eng gefasst: nur Installation und serverseitige Konfiguration von PBS.

## Unterstützte Plattform

- Debian 13 (Trixie)
- x86_64
- systemd
- Ansible Core 2.15 oder neuer
- Proxmox Backup Server 4.x aus der konfigurierten Trixie-Paketquelle; die Molecule-Basis wurde mit 4.2.15-1 verifiziert

Die Rolle muss als root oder mit Privilege Escalation auf dem Zielsystem laufen.

Das Zielsystem benötigt ausgehenden Zugriff auf die Debian- und Proxmox-Paketquellen oder entsprechende Spiegel. Molecule-Tests verwenden nur wegwerfbare Docker-Container.

## MVP-Umfang

Im Umfang enthalten:

- verifizierter Bootstrap des Proxmox-Archiv-Schlüsselrings
- deb822-Konfiguration der `pbs-no-subscription`-Paketquelle
- Installation des minimalen Pakets `proxmox-backup-server`
- Aktivierung und Start von `proxmox-backup.service` und `proxmox-backup-proxy.service`
- Datastore-Reconciliation
- von der Rolle erzeugte Prune-Jobs und Garbage-Collection-Zeitpläne der Datastores
- Verifikationsjobs
- Gotify- und SMTP-Benachrichtigungs-Endpunkte
- Benachrichtigungs-Matcher
- ausdrückliches Entfernen deklarierter verwalteter Objekte
- Erhalt nicht deklarierter, nicht verwalteter PBS-Objekte

Nicht im Umfang enthalten:

- TLS-Zertifikatsverwaltung
- PBS-Benutzer, API-Tokens, ACLs oder andere Zugriffsobjekte
- PVE-Storage-Registrierung oder PVE-Backupjobs
- PBS-Client- oder dateibasierte Backups
- Remote-/Sync-Jobs und Off-site-Kopien
- Restore-Tests oder Restore-Vorgänge
- Partitionierung, Dateisysteme, Mount-Verwaltung oder Kapazitätsplanung
- Entfernen des PBS-Pakets oder Neuinstallation des Betriebssystems
- Live-Tests der Benachrichtigungszustellung

## Entscheidung und Risiko der Paketquelle

Der Owner hat für das MVP die Proxmox-Quelle `pbs-no-subscription` ausgewählt. Proxmox empfiehlt die Enterprise-Quelle für Produktionsumgebungen. Diese Rolle dokumentiert und implementiert die Owner-Entscheidung; sie wechselt die Paketquelle nicht stillschweigend.

Der anfängliche Proxmox-Archiv-Schlüsselring wird nur heruntergeladen, wenn er fehlt, und muss zum dokumentierten SHA-256 passen:

`136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45`

Nach Installation des Proxmox-Keyring-Pakets werden paketierte Keyring-Aktualisierungen akzeptiert. Die Rolle bekämpft nicht die Paketverwaltung um den Besitz der Datei.

## Sicherheit und Secrets

- Echte Gotify-Tokens und SMTP-Passwörter dürfen nur aus vault-verschlüsselten Inventory-Variablen kommen.
- Secrets gehören niemals in Rollen-Defaults oder committete Inventory-Beispiele.
- Benachrichtigungs-Tasks verwenden `no_log`.
- Die private PBS-Benachrichtigungskonfiguration wird mit `root:root` und Modus `0600` geschrieben.
- Molecule-Fixture-Werte sind funktionslose Platzhalter und keine Zugangsdaten.

## Voraussetzung für Datastores

Datastore-Pfade werden außerhalb dieser Rolle vorbereitet. Vor der Konvergenz muss jeder deklarierte Pfad:

- bereits existieren
- ein Verzeichnis sein
- nach der Paketinstallation für den PBS-Benutzer `backup` zugänglich und beschreibbar sein

Der Pfad muss kein Mountpoint sein und nicht bereits `backup:backup` gehören, aber die Zugriffsrechte müssen korrekt sein. Die Rolle lehnt fehlende, falsche oder ungeeignete Pfade ab, statt Eigentümer oder Rechte rekursiv zu ändern.

Ein vorhandener Datastore mit gleichem Namen, aber abweichendem Pfad lässt den Lauf fehlschlagen. Die Rolle verschiebt Datastores niemals automatisch.

## Aktivierung

```yaml
wit_proxmox_pbs_enabled: true
```

Der Standard ist `false`. Mit diesem Standard werden Installation und Reconciliation übersprungen; die Rolle darf den Host nicht verändern.

## Eingabevertrag

Die vollständigen Beispiele stehen in der englischen `README.md`. Die Variablen sind:

- `wit_proxmox_pbs_repository`
- `wit_proxmox_pbs_datastores`
- `wit_proxmox_pbs_verify_jobs`
- `wit_proxmox_pbs_notification_targets`
- `wit_proxmox_pbs_notification_matchers`

`prune_schedule` benötigt mindestens einen positiven Retention-Wert. Retention-Werte ohne `prune_schedule` sind ungültig. Pro Datastore mit Prune-Einstellungen verwaltet die Rolle einen erzeugten Job namens `wit-proxmox-<datastore-name>`.

`state: absent` entfernt nur die PBS-Konfiguration des Objekts. Es werden weder `--destroy-data` noch Backupdateien oder das Ablageverzeichnis entfernt. Um ein verwaltetes Objekt zu entfernen, muss es ausdrücklich als `absent` deklariert werden; das bloße Löschen der Inventory-Deklaration ist keine Entfernungsanweisung, weil nicht deklarierte Objekte als unverwaltet gelten.

## Reconciliation-Verhalten

- Vorhandene PBS-Installationen bleiben erhalten; die Rolle installiert oder setzt sie nicht zurück.
- Objekte werden vor Erzeugung oder Aktualisierung verglichen, damit unveränderte Läufe idempotent sind.
- Nicht deklarierte PBS-Objekte werden weder gelöscht noch verändert.
- Nur Objekte mit ausdrücklichem `state: absent` werden entfernt.
- Als absent markierte Verifikationsjobs werden vor Datastores entfernt, damit abhängige Jobs die Datastore-Entfernung nicht blockieren.
- Abhängige als absent markierte Matcher werden vor Endpunkten entfernt.
- Beim Entfernen eines Benachrichtigungs-Endpunkts wird auch sein geschützter Credential-Abschnitt entfernt.
- Die verwaltete private Benachrichtigungsdatei wird bei Abweichungen wieder auf `root:root` und Modus `0600` korrigiert.
- Kein Dienst wird bei unveränderten Läufen blind neu gestartet.

## Tests

```bash
make deps
make lint
molecule test --all
```

Das Szenario `default` prüft positive Konvergenz, Idempotenz, negative Validierung, Erhalt unverwalteter Objekte, ausdrückliches Entfernen und geschützte Dateirechte. Das Szenario `disabled` prüft den Kontrollfall ohne Opt-in.

Die Tests beweisen keine Live-Benachrichtigung, Backup-Korrektheit, Restore-Korrektheit, Leistung, Produktionskapazität oder Off-site-Replikation.

## Lizenz

MIT

## Autor

Manfred Wisniewski - WIT Solutions
