# CloudGuard — Gestion des incidents

Application web de gestion des incidents IT : React/Vite, FastAPI, PostgreSQL et Docker Compose.

## Fonctionnalités
- Connexion JWT et mots de passe hachés avec Argon2.
- Rôles `ADMIN`, `TECHNICIAN`, `SUPERVISOR`.
- Tableau de bord, filtres, recherche et pagination des incidents.
- Création, affectation et changement de statut/priorité selon les permissions.
- Historique des changements.
- Services, endpoint de santé, validation et tests API.
- Données de démonstration synthétiques.

## Démarrage avec Docker
1. Installer Docker Desktop et démarrer Docker.
2. Copier `.env.example` vers `.env`.
3. Depuis la racine du projet :

   ```bash
   docker compose up --build
   ```

4. Ouvrir :
   - Interface : http://localhost:5173
   - API : http://localhost:8000
   - Documentation interactive : http://localhost:8000/docs
   - Santé : http://localhost:8000/health

### Comptes de démonstration
- Administrateur : `admin@cloudguard.local` / `CloudGuard2026!`
- Technicien : `tech@cloudguard.local` / `Tech123!`
- Superviseur : `supervisor@cloudguard.local` / `Super123!`

Ces comptes sont réservés à la démonstration locale. Change les mots de passe et le secret JWT avant tout déploiement réel. Ne publie jamais le fichier `.env`.

Si le compte administrateur existe déjà avec l'ancien mot de passe, réinitialise-le sans supprimer les incidents ni les autres données :

```bash
docker compose exec backend python -m app.reset_admin
```

Le mot de passe utilisé est `ADMIN_BOOTSTRAP_PASSWORD` dans `.env` (par défaut `CloudGuard2026!`). Après modification de `.env`, relance la commande de réinitialisation.

La route de connexion accepte le JSON du frontend ainsi que le formulaire OAuth2. Les emails sont normalisés (espaces supprimés et minuscules).

## Lancer les tests
Depuis la racine :

```bash
docker compose exec backend pytest -q
```

## Arrêter
```bash
docker compose down
```

Pour supprimer aussi les données persistées (ATTENTION : suppression définitive du volume PostgreSQL) :
```bash
docker compose down -v
```

## Démarrage sans Docker (optionnel)
Backend :
```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate
# macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
# Définir DATABASE_URL vers une instance PostgreSQL, JWT_SECRET et CORS_ORIGINS
uvicorn app.main:app --reload
```

Frontend :
```bash
cd frontend
npm install
npm run dev
```

## Règles métier
- Un nouvel incident est créé au statut `OPEN`.
- Priorités : `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.
- Statuts : `OPEN`, `IN_PROGRESS`, `RESOLVED`.
- Le créateur est déterminé par le serveur depuis le jeton, jamais depuis le formulaire.
- Les changements de statut, priorité et affectation sont historisés.
- Le superviseur consulte ; l'administrateur gère ; le technicien met à jour les incidents qui lui sont affectés.

## Structure
- `backend/app` : API, modèles, sécurité, schémas.
- `backend/tests` : tests automatisés.
- `frontend/src` : interface React.

## Mise à jour après remplacement des fichiers
Depuis le dossier qui contient `docker-compose.yml` :

```powershell
docker compose up -d --build
# Réinitialiser uniquement le mot de passe admin (aucune donnée n'est supprimée)
docker compose exec backend python -m app.reset_admin
```

Connexion : `admin@cloudguard.local` / `CloudGuard2026!`.

Si Docker indique que le moteur Linux est indisponible, démarre Docker Desktop et attends l'état « Engine running » avant ces commandes.
