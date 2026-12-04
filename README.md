# Grundfos ALPHA3 Bluetooth für Home Assistant

<img src="custom_components/grundfos_alpha3/brand/icon.png" width="128" height="128" alt="Grundfos ALPHA3">

Inoffizielle Integration für die Grundfos ALPHA3 mit eingebautem Bluetooth. Home Assistant verbindet sich über einen lokalen Bluetooth-LE-Adapter mit der Pumpe.

## Installation mit HACS

1. Öffne in Home Assistant **HACS → ⋮ → Benutzerdefinierte Repositories**.
2. Füge `https://github.com/joker1501/ha-grundfos-alpha3-ble` mit dem Typ **Integration** hinzu.
3. Öffne **Grundfos ALPHA3 USB-Bluetooth** in HACS, wähle **Herunterladen** und starte Home Assistant neu.
4. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und wähle **Grundfos ALPHA3 USB-Bluetooth**.

Nach dem Neustart findest du die Sensoren unter **Einstellungen → Geräte & Dienste → Grundfos ALPHA3 USB-Bluetooth**. Beim bestehenden Pumpeneintrag beginnt die erste Messung nach etwa einer Minute. Bis eine Antwort eingeht, zeigt Home Assistant die Entitäten als „Nicht verfügbar“. Die Leistungsaufnahme lässt sich auch in AUTOADAPT auslesen. Antwortet die Pumpe nur mit Leistungsdaten, zeigt Home Assistant diese Messwerte an. Die Bedienelemente für Betriebsart und Förderhöhe werden erst mit bestätigtem Betriebszustand verfügbar, die Förderhöhe zusätzlich nur bei passender Regelungsart. Wenn alle Entitäten leer bleiben, suche unter **Einstellungen → System → Protokolle** nach `ALPHA3-Abfrage`.

## Installation mit Git

Bei Home Assistant OS öffne das Web-Terminal der App **Terminal & SSH**. Der folgende Block setzt Git und den Zugriff auf den Konfigurationsordner voraus. Falls `git` fehlt, ergänze `git` in der Option `apks` der Terminal-App und starte die App neu.

```sh
(
  set -e
  cd /config
  test -f configuration.yaml
  alpha3_tmp=$(mktemp -d)
  trap 'rm -rf "$alpha3_tmp"' EXIT
  git clone --depth 1 https://github.com/joker1501/ha-grundfos-alpha3-ble.git "$alpha3_tmp/repo"
  mkdir -p custom_components
  cp -R "$alpha3_tmp/repo/custom_components/grundfos_alpha3" custom_components/
)
```

## Installation per ZIP

1. Lade das Repository über **Code → Download ZIP** herunter und entpacke es.
2. Kopiere `custom_components/grundfos_alpha3` in den Konfigurationsordner von Home Assistant und starte Home Assistant neu.
3. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und wähle **Grundfos ALPHA3 USB-Bluetooth**. Trenne Grundfos GO von der Pumpe. Bestätige die Kopplung an der Pumpe, wenn das Funksymbol blau blinkt.

## Einbindung in eine Heizungssteuerung

Eine bestehende Heizungssteuerung kann die Entität **Soll-Förderhöhe** mit der Aktion `number.set_value` in Schritten von 0,1 m einstellen. Die Pumpe muss dafür im Normalbetrieb mit manuellem Konstantdruck oder Proportionaldruck laufen. Über **Betriebsart** stehen Normal, Stopp, Minimum und Maximum zur Auswahl.

Als Rückmeldung dienen unter anderem Leistungsaufnahme, Drehzahl, Ist-Förderhöhe und Volumenstrom. Eine optionale Automationsvorlage kann den Sollwert aus Ventilstellungen und Außentemperatur berechnen. Wenn die bestehende Steuerung den Sollwert vorgibt, genügt die Integration allein. [Anleitung mit Betriebsarten, Messwerten und Vorlage](Anleitung.txt)

Version 0.3.5 wurde mit Home Assistant 2026.12 und einer simulierten Pumpe geprüft. Der Test an einer physischen ALPHA3 steht aus. Die Bluetooth-Protokollimplementierung basiert auf dem ALPHA3-Projekt von Seba65439. [Protokollreferenz](https://github.com/Seba65439/esphome-grundfos-alpha3) · [MIT-Lizenz](LICENSE)
