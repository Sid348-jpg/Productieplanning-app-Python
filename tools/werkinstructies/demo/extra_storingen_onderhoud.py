"""Aanvulling voor Storingen en Wekelijks onderhoud: een door een storing gestopte order en een rode controle."""
from kern import geleden, iso


def tabellen():
    from utils.onderhoud import week_code
    return {
        "order_starts": [{
            "id": 9601, "productieordernr": "90014/001", "artikelnummer": "F.1005.10", "bewerkingsplaats": "FR002",
            "machine": "FR002", "machinegroep": "C", "operator": "Anna Voorbeeld", "gestart_op": iso(geleden(0, 5)),
            "gestopt_op": iso(geleden(0, 4)), "onbemand": False, "onbemand_uren": None, "aantal_gemaakt": None,
            "buiten_status": False, "gestopt_door_storing": "501", "overgeslagen_reden": None}],
        "storingen": [{
            "id": 504, "bewerkingsplaats": "FR001", "machine": "FR001", "soort": "Storing", "oorzaak": "Machinestoring",
            "omschrijving": "Wekelijks onderhoud (rood): Voorbeeld: hydrauliekslang gescheurd.",
            "start_tijd": iso(geleden(0, 1)), "eind_tijd": None, "gemeld_door": "Kees Voorbeeld", "status": "Open",
            "fotos": []}],
        "onderhoud_controles": [{
            "id": 990, "week": week_code(geleden(0, 1).date()), "bewerkingsplaats": "FR001", "machine": "H50-1",
            "afgevinkt": ["koelvloeistof", "smering"], "koelvloeistof_procent": 7.0, "hydrauliek_procent": 20,
            "status": "rood", "toelichting": "Voorbeeld: hydrauliekslang gescheurd",
            "risico": "Voorbeeld: olie op de vloer", "eigen_punt": None, "fotos": [],
            "ingevuld_door": "Kees Voorbeeld", "ingevuld_op": iso(geleden(0, 1)), "storing_id": 504,
            "monteur_ingezet_door": None, "monteur_ingezet_op": None, "laatste_mail_op": None}],
    }
