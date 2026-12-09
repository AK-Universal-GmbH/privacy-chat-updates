# Privacy Chat – Updates

Dieses Repository liefert Updates für Windows-Installationen von Privacy Chat aus. Es enthält keinen lesbaren Programmcode und keine Kundendaten.

- `metadata/` sind die signierten Update-Angaben ([The Update Framework](https://theupdateframework.io/), Signaturen mit ML-DSA-65). Sie erscheinen unter `https://ak-universal-gmbh.github.io/privacy-chat-updates/metadata/`.
- Die Pakete einer Version liegen als Assets des Releases `v<Version>`. Jedes Paket ist mit age für die registrierten Installationen verschlüsselt. Nur diese können es entschlüsseln.

## Für die IT des Kunden

Der Update-Dienst einer Installation verbindet sich nur ausgehend über HTTPS (Port 443) mit:

| Host | Zweck |
|---|---|
| `ak-universal-gmbh.github.io` | Update-Angaben |
| `github.com` | Download der Pakete, leitet weiter an |
| `release-assets.githubusercontent.com` | Paketspeicher von GitHub |
| `objects.githubusercontent.com` | älterer Paketspeicher von GitHub, falls GitHub dorthin weiterleitet |

Die Installation sendet dabei keine Kennung, Lizenz- oder Nutzungsdaten. GitHub sieht wie bei jedem Abruf die IP-Adresse. Ein Proxy lässt sich mit `privacychat update settings --proxy http://proxy:3128` einstellen. Ohne Internetzugang installiert `privacychat update install --file <Datei>` eine Offline-Update-Datei, die Sie von uns erhalten.

## Für den Hersteller

Die Update-Angaben werden auf dem Release-Rechner signiert und mit `publish_windows_update.py upload` in einem Commit hochgeladen. Der Workflow `Update-Metadaten` veröffentlicht `metadata/` auf GitHub Pages und erneuert täglich den Timestamp. Dafür kennt er nur den Timestamp-Schlüssel (Secrets `TIMESTAMP_KEY` und `TIMESTAMP_PASSPHRASE`). Läuft eine andere Rolle in weniger als 45 Tagen ab, schlägt der Workflow fehl.
