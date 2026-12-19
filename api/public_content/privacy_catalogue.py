"""Priority 5 reviewed privacy prose, kept off-route until every target is complete.

The public page remains unchanged until all seven target-language packages have
been reconciled. Provider names, routes, addresses, and legal names are kept
as source-language values by the eventual renderer.
"""

PRIVACY_CATALOGUE = {
    "de": {
        "P-02": (
            "Datenschutz und Nutzerwahl",
            "Der Zugang zu öffentlichen zivilgesellschaftlichen Aufzeichnungen und öffentlichen Verfahren auf Civic Decision Engine hängt weder von Tracking noch von Ihren Analyseentscheidungen ab. Optionale Analysen sind standardmäßig deaktiviert. Aktiviert CDE einen optionalen Analyseanbieter, erhält dieser Ereignisse nur nach Ihrer gültigen bestätigenden Auswahl und nur auf berechtigten öffentlichen Seiten. Sie können Ihre Auswahl ablehnen oder zurückziehen, ohne den öffentlichen Zugang zu verlieren. Der Widerruf beendet künftige Messungen über die Einwilligungssteuerungen von CDE; bereits von einem Anbieter erhobene Informationen werden dadurch nicht rückgängig gemacht.",
        ),
        "P-04": (
            "Lokale Präferenz",
            "Die Einwilligung gilt nur für das aktuelle Seitendokument. Ein Neuladen oder ein neuer Tab erfordert eine neue Auswahl; alte gespeicherte Auswahlen werden ignoriert. Der Widerruf beendet künftige Messungen über die CDE-Steuerungen und versucht, ausstehende Anfragen abzubrechen; bereits gesendete Anfragen können nicht zurückgerufen werden. Geöffnete Seiten prüfen die Betreibersteuerung regelmäßig, und ein anderer Tab wird nach bestem Bemühen über den Widerruf informiert.",
        ),
        "P-05": (
            "Cookies und Speicherung durch Anbieter",
            "CDE erstellt erst nach Ihrer Einwilligung eine zufällige Analyse-Clientkennung nur im Speicher. Sie gilt für das aktuelle Dokument, beruht nicht auf Ihrem Konto, Fall, Ihrer IP-Adresse oder Geräteidentität und wird nicht in einem Analyse-Cookie gespeichert. CDE leitet auf seinem Server aus diesem Wert eine pseudonyme Kennung ab; Google erhält die abgeleitete Kennung, zulässige Ereignisfelder und Netzwerkinformationen des CDE-Servers. Gewöhnliches Website-Hosting kann Netzwerkinformationen von Besuchenden unabhängig von dieser Analysefunktion verarbeiten.",
        ),
    },
}

# P-03, P-06 and P-07 have several protected fragments and are intentionally
# not represented until their full source-unit arrays can be bound together.
# P-01/P-08 remain in the earlier reviewed German source record.
