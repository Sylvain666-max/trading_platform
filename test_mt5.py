import MetaTrader5 as MT5

# Chemin vers ton terminal MT5 – adapte si besoin
PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"


def main() -> None:
    # Initialisation avec chemin explicite
    if not MT5.initialize(PATH):
        print("Erreur lors de MT5.initialize():", MT5.last_error())
        return

    print("MT5 initialisé.")

    # On utilise le compte déjà connecté dans l'interface MT5
    account_info = MT5.account_info()
    if account_info is None:
        print("Aucun compte connecté dans MT5 (account_info() = None).")
        print("Connecte-toi manuellement dans le terminal MT5 puis relance ce script.")
    else:
        print("Compte MT5 courant :", account_info)

    MT5.shutdown()


if __name__ == "__main__":
    main()