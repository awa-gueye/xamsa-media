# Migration Neon → Render Postgres (plan $7/mois)

Procédure à exécuter **le 1er janvier 2027 dès que Neon redonne accès**
(quota compute hours remis à zéro).

---

## Étape 1 — Créer la base Render Postgres (5 min)

1. Aller sur https://dashboard.render.com
2. Cliquer **New +** → **PostgreSQL**
3. Paramètres :
   - **Name** : `xamsa-media-db`
   - **Region** : **Frankfurt** (le plus proche du Sénégal parmi les options Render)
   - **PostgreSQL Version** : 16 (défaut)
   - **Plan** : **Basic-256MB ($7/mo)** ou **Basic-1GB ($19/mo)** selon tes besoins
     → Prendre Basic-256MB pour commencer, upgradable à chaud ensuite
4. Cliquer **Create Database**
5. Attendre 1-2 min que le statut passe à **Available**
6. **COPIER** depuis la page Info :
   - `Internal Database URL` → sera utilisée par ton app (plus rapide)
   - `External Database URL` → sera utilisée pour l'import depuis ton PC

---

## Étape 2 — Exporter Neon (10 min)

Depuis PowerShell dans le dossier du projet :

```powershell
# URL Neon (récupérée dans config Render actuelle, variable DATABASE_URL)
# Prefixe sslmode=require pour compatibilité
$NEON_URL = "postgresql://TON_USER:TON_PASS@ep-steep-flower-ayqvn8l2-pooler.c-5.us-east-2.aws.neon.tech/TON_DB?sslmode=require"

# Export complet (schéma + données) vers un fichier local
pg_dump --no-owner --no-acl --clean --if-exists --format=plain --dbname="$NEON_URL" --file="xamsa_dump.sql"
```

Si `pg_dump` n'est pas installé : `winget install PostgreSQL.PostgreSQL` puis relancer PowerShell.

**Vérifier** : le fichier `xamsa_dump.sql` doit faire plusieurs Mo et contenir des `INSERT INTO` ou `COPY`.

---

## Étape 3 — Importer dans Render Postgres (10 min)

```powershell
# External URL Render copiée à l'étape 1
$RENDER_URL = "postgresql://USER:PASS@dpg-xxxxxx.frankfurt-postgres.render.com/xamsa_media"

# Import
psql "$RENDER_URL" --file="xamsa_dump.sql"
```

Il va afficher plein de lignes `CREATE TABLE`, `INSERT`, etc. Normal.
**À la fin** : pas de ligne `ERROR:`, juste quelques `NOTICE: table ... does not exist` (OK).

---

## Étape 4 — Basculer Render Web Service sur la nouvelle DB (2 min)

1. Aller dans ton service web Render (`xamsa-media`)
2. **Environment** → **Environment Variables**
3. Éditer `DATABASE_URL` → remplacer par l'**Internal Database URL** (étape 1)
4. **Save Changes** → Render redéploie automatiquement (~2 min)

---

## Étape 5 — Vérifier (5 min)

- Ouvrir https://www.xamsamedia.com → doit s'afficher normalement
- Cliquer sur un article, une rubrique → plus de 500
- Admin Django → se connecter → tous les articles/users sont là

---

## Étape 6 — Annuler Neon (après 24h stables)

Attendre 24h que tout soit stable, puis :
1. https://console.neon.tech → ton projet
2. **Settings** → **Delete Project**
3. (Facturation : tu ne paies que ce que tu as déjà consommé ce mois)

---

## En cas de problème

- **Pas d'accès Neon le 1er janvier** : le quota peut mettre jusqu'à 24h à se réinitialiser.
  Attendre, ou utiliser l'option payante $19 pour débloquer immédiatement.
- **Erreurs d'import** (ex: extension manquante) : me contacter avec le message exact.
- **Migrations Django** : normalement pas nécessaires (données + schéma importés).
  Si Django râle au démarrage : `python manage.py migrate --fake-initial`.

---

## Après la migration : plus jamais ça

Render Postgres $7/mo :
- Pas de quota "compute hours" bloquant
- 10 Go stockage inclus
- Backups automatiques quotidiens
- Même datacenter que ton web service → **latence <5ms** (contre 50-100ms vers Neon US)
  → **le site sera plus rapide juste grâce à ça**
