# Grundfos ALPHA3 Bluetooth für Home Assistant

Inoffizielle Integration für die Grundfos ALPHA3 mit eingebautem Bluetooth. Home Assistant verbindet sich über einen lokalen Bluetooth-LE-Adapter mit der Pumpe.

## Installation

1. Lade das Repository über **Code → Download ZIP** herunter und entpacke es.
2. Kopiere `custom_components/grundfos_alpha3` in den Konfigurationsordner von Home Assistant und starte Home Assistant neu.
3. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und wähle **Grundfos ALPHA3 USB-Bluetooth**. Trenne Grundfos GO von der Pumpe. Bestätige die Kopplung an der Pumpe, wenn das Funksymbol blau blinkt.

## Einbindung in eine Heizungssteuerung

Eine bestehende Heizungssteuerung kann die Entität **Soll-Förderhöhe** mit der Aktion `number.set_value` in Schritten von 0,1 m einstellen. Die Pumpe muss dafür im Normalbetrieb mit manuellem Konstantdruck oder Proportionaldruck laufen. Über **Betriebsart** stehen Normal, Stopp, Minimum und Maximum zur Auswahl.

Als Rückmeldung dienen unter anderem Leistungsaufnahme, Drehzahl, Ist-Förderhöhe und Volumenstrom. Eine optionale Automationsvorlage kann den Sollwert aus Ventilstellungen und Außentemperatur berechnen. Wenn die bestehende Steuerung den Sollwert vorgibt, genügt die Integration allein. [Anleitung mit Betriebsarten, Messwerten und Vorlage](Anleitung.txt)

Version 0.3.0 wurde mit Home Assistant 2026.12 und einer simulierten Pumpe geprüft. Der Test an einer physischen ALPHA3 steht aus. Die Bluetooth-Protokollimplementierung basiert auf dem ALPHA3-Projekt von Seba65439. [Protokollreferenz](https://github.com/Seba65439/esphome-grundfos-alpha3) · [MIT-Lizenz](LICENSE)
