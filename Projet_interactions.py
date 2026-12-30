ledger = {
    "postes": {},    # poste_id -> {"code_poste", "libelle", "departement", "nature"}
    "comptes": {},   # compte_id -> {"nom_compte", "devise", "solde_initial"}
    "budgets": {},   # (poste_id, "YYYY-MM") -> {"budget_id", "montant_prevu"}
    "flux": {},      # flux_id -> {"compte_id", "poste_id", "date_operation", "date_valeur", "montant", "statut"}
}



# (UC1, UC2)

def add_poste(poste_id, code_poste, libelle, departement, nature):
    if nature not in ("ENTREE", "SORTIE"):
        print("Error: nature must be ENTREE or SORTIE")
        return
    ledger["postes"][poste_id] = {
        "code_poste": code_poste,
        "libelle": libelle,
        "departement": departement,
        "nature": nature,
    }


def add_compte(compte_id, nom_compte, devise, solde_initial):
    ledger["comptes"][compte_id] = {
        "nom_compte": nom_compte,
        "devise": devise,
        "solde_initial": solde_initial,
    }


def set_budget(budget_id, poste_id, mois, montant_prevu):
    if poste_id not in ledger["postes"]:
        print("Error: unknown poste_id")
        return
    if montant_prevu < 0:
        print("Error: montant_prevu must be >= 0")
        return

    key = (poste_id, mois) 
    if key in ledger["budgets"]:
        print("Error: budget already exists for this poste and month")
        return

    ledger["budgets"][key] = {
        "budget_id": budget_id,
        "montant_prevu": montant_prevu,
    }


# (UC3, UC4, UC5)

def record_flux(flux_id, compte_id, poste_id, date_operation, date_valeur, montant):
    if flux_id in ledger["flux"]:
        print("Error: duplicate flux_id")
        return
    if compte_id not in ledger["comptes"] or poste_id not in ledger["postes"]:
        print("Error: unknown compte_id or poste_id")
        return
    if montant <= 0:
        print("Error: montant must be > 0")
        return
    if date_valeur < date_operation:
        print("Error: date_valeur must be >= date_operation")
        return

    ledger["flux"][flux_id] = {
        "compte_id": compte_id,
        "poste_id": poste_id,
        "date_operation": date_operation,
        "date_valeur": date_valeur,
        "montant": montant,
        "statut": "EN_ATTENTE",
    }
    print(f"Flux {flux_id} recorded (EN_ATTENTE). Balance: {reconcile_account(compte_id)}")


def update_statut(flux_id, new_statut):
    if new_statut not in ("VALIDE", "ANNULE"):
        print("Error: new_statut must be VALIDE or ANNULE")
        return
    row = ledger["flux"].get(flux_id)
    if row is None:
        print("Error: flux_id not found")
        return
    if row["statut"] != "EN_ATTENTE":
        print("Error: only EN_ATTENTE rows can be updated")
        return

    row["statut"] = new_statut
    print(f"Flux {flux_id} -> {new_statut}")


def reconcile_account(compte_id):
    compte = ledger["comptes"].get(compte_id)
    if compte is None:
        print("Error: unknown compte_id")
        return 0

    balance = compte["solde_initial"]
    for row in ledger["flux"].values():
        if row["compte_id"] == compte_id and row["statut"] == "VALIDE":
            nature = ledger["postes"][row["poste_id"]]["nature"]
            balance += row["montant"] if nature == "ENTREE" else -row["montant"]
    return balance


# (UC6, UC7, UC8)
# With the help of AI 

def budget_vs_actual(mois, threshold=0.10):
    actuals = {}  # poste_id -> total VALIDE amount for mois
    for row in ledger["flux"].values():
        if row["statut"] == "VALIDE" and row["date_valeur"] == mois:
            pid = row["poste_id"]
            actuals[pid] = actuals.get(pid, 0) + row["montant"]

    budgeted_ids = {pid for (pid, m) in ledger["budgets"] if m == mois}
    all_ids = sorted(budgeted_ids | set(actuals))

    report = {}
    for pid in all_ids:
        poste = ledger["postes"][pid]
        prevu = ledger["budgets"].get((pid, mois), {}).get("montant_prevu", 0)
        reel = actuals.get(pid, 0)
        ecart = reel - prevu
        overrun = (poste["nature"] == "SORTIE") and (reel > prevu * (1 + threshold))

        report[pid] = {
            "code_poste": poste["code_poste"],
            "nature": poste["nature"],
            "prevu": prevu,
            "reel": reel,
            "ecart": ecart,
            "flag_overrun": overrun,
        }
    return report