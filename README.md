# Privacy Chat – Updates

Dieses Repository liefert Updates für Windows-Installationen von Privacy Chat aus. Es enthält keinen lesbaren Programmcode und keine Kundendaten.

- `metadata/` sind die signierten Update-Angaben ([The Update Framework](https://theupdateframework.io/), Signaturen mit ML-DSA-65). Sie erscheinen unter `https://ak-universal-gmbh.github.io/privacy-chat-updates/metadata/`.
- Die Pakete einer Version liegen als Assets des Releases `v<Version>`. Jedes Paket ist mit age für die Update-Schlüssel der lizenzierten Kundenfirmen verschlüsselt. Nur diese können es entschlüsseln.
- `activation/` enthält verschlüsselte Aktivierungspakete. Eine Installation findet und öffnet ihr Paket nur mit dem Aktivierungscode ihrer Firma. Darin stecken die signierte Lizenz und der Update-Schlüssel der Firma. So holt sich eine Installation auch eine verlängerte Lizenz.
- `oidc/` ist der OIDC-Aussteller für den zentralen KI-Zugang (`https://ak-universal-gmbh.github.io/privacy-chat-updates/oidc`). Er enthält nur öffentliche Schlüssel: das Discovery-Dokument unter `.well-known/openid-configuration` und die Schlüsselliste `jwks.json`. Eine Installation weist sich damit bei OpenAI aus und erhält einen Zugangstoken für höchstens eine Stunde. Einen API-Schlüssel braucht sie nicht.

## Für die IT des Kunden

Der Update-Dienst einer Installation verbindet sich nur ausgehend über HTTPS (Port 443) mit:

| Host | Zweck |
|---|---|
| `ak-universal-gmbh.github.io` | Update-Angaben und Aktivierung |
| `github.com` | Download der Pakete, leitet weiter an |
| `release-assets.githubusercontent.com` | Paketspeicher von GitHub |
| `objects.githubusercontent.com` | älterer Paketspeicher von GitHub, falls GitHub dorthin weiterleitet |

Die Installation sendet dabei keine Lizenz- oder Nutzungsdaten. Sie ruft nur ihr eigenes Aktivierungspaket unter einem Namen ab, der aus dem Aktivierungscode abgeleitet ist. GitHub sieht wie bei jedem Abruf die IP-Adresse. Ein Proxy lässt sich mit `privacychat update settings --proxy http://proxy:3128` einstellen. Ohne Internetzugang installiert `privacychat update install --file <Datei>` eine Offline-Update-Datei, die Sie von uns erhalten.

## Für den Hersteller

Die Update-Angaben werden auf dem Release-Rechner signiert und mit `publish_windows_update.py upload` in einem Commit hochgeladen. Der Workflow `Update-Metadaten` veröffentlicht `metadata/`, `activation/` und `oidc/` auf GitHub Pages und erneuert täglich den Timestamp. Dafür kennt er nur den Timestamp-Schlüssel (Secrets `TIMESTAMP_KEY` und `TIMESTAMP_PASSPHRASE`). Läuft eine andere Rolle in weniger als 45 Tagen ab, schlägt der Job `deadlines` als Erinnerung fehl. Veröffentlicht wird trotzdem. Scheitert die Veröffentlichung selbst, genügt im Lauf **Re-run failed jobs**: Der Job `deploy` nimmt das bereits hochgeladene Artefakt.
