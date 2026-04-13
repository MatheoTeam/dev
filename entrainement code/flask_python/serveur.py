from flask import Flask, request
import mssql_python

app = Flask(__name__)
ancien_tableau = None

def lire_csv(fichier):
    return [ligne.decode("utf-8").strip().split(",") for ligne in fichier]

def inserer_bdd(tableau, nom_table):
    conn = mssql_python.connect(
        server=r"UC00350\SQLEXPRESS",
        database="test",
        trusted_connection="yes",
        trust_server_certificate="yes"
    )
    cursor = conn.cursor()

    colonnes = tableau[0]
    data = tableau[1:]

    cursor.execute(f"DROP TABLE IF EXISTS {nom_table}")

    colonnes_sql = ",".join([col + " NVARCHAR(255)" for col in colonnes])
    cursor.execute(f"CREATE TABLE {nom_table} ({colonnes_sql})")

    champs = ",".join(["?" for _ in colonnes])
    cursor.executemany(f"INSERT INTO {nom_table} VALUES ({champs})", data)

    conn.commit()
    conn.close()

def trouver_uniques(source, reference):
    uniques = []
    for ligne in source:
        trouve = False
        for ref in reference:
            identique = True
            for col_index in range(len(ref)):
                if str(ligne[col_index]) != str(ref[col_index]):
                    identique = False
            if identique:
                trouve = True
        if not trouve:
            uniques.append(ligne)
    return uniques

def comparer_fichiers(ancien_tableau, nouveau_tableau):
    donnees_ancien = ancien_tableau[1:]
    donnees_nouveau = nouveau_tableau[1:]
    
    ajoutees = trouver_uniques(donnees_nouveau, donnees_ancien)
    supprimees = trouver_uniques(donnees_ancien, donnees_nouveau)
    
    return {
        'ajoutees': ajoutees,
        'supprimees': supprimees,
        'colonnes': nouveau_tableau[0]
    }

@app.route("/", methods=["GET", "POST"])
def index():
    global ancien_tableau
    
    page = """
    <h1>Upload CSV</h1>
    <form method='post' enctype='multipart/form-data'>
        <input type='file' name='fichier' accept='.csv' required>
        <input type='submit'>   
    </form>
    """

    if request.method == "POST":
        fichier = request.files["fichier"]
        tableau = lire_csv(fichier)
        nom_table = fichier.filename.replace(".csv", "").replace(".", "_")

        inserer_bdd(tableau, nom_table)
        page += f"<p>Table '{nom_table}' créée </p>"

        if ancien_tableau is not None:
            differences = comparer_fichiers(ancien_tableau, tableau)
            
            page += "<h3>Différences détectées:</h3>"
            page += "<table border='1'>"
            
            page += "<tr>"
            for col in differences['colonnes']:
                page += f"<th>{col}</th>"
            page += "<th>Statut</th>"
            page += "</tr>"
            
            for ligne in differences['supprimees']:
                for cellule in ligne:
                    page += f"<td>{cellule}</td>"
                page += "<td><b>Supprimée</b></td>"
                page += "</tr>"
            
            for ligne in differences['ajoutees']:
                for cellule in ligne:
                    page += f"<td>{cellule}</td>"
                page += "<td><b>Ajoutée</b></td>"
                page += "</tr>"
            
            page += "</table>"

        page += "<h3>Contenu du fichier:</h3>"
        page += "<table border='1'>"
        premiere = True
        for ligne in tableau:
            page += "<tr>"
            for cellule in ligne:
                if premiere:
                    page += "<th>" + cellule + "</th>"
                else:
                    page += "<td>" + cellule + "</td>"
            page += "</tr>"
            premiere = False
        page += "</table>"

        ancien_tableau = tableau

    return page

if __name__ == "__main__":
    app.run(debug=True)