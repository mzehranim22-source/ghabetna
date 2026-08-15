# Ghabetna Backend — Monolithe modulaire

## Ce qui a changé par rapport à la version microservices

| Avant | Maintenant |
|---|---|
| 5 processus (api_gateway, auth_service, forest_service, incident_service, analytics_service) | 1 seul processus FastAPI |
| 4 bases de données (auth-db, forest-db, incident-db, analytics-db) | 1 seule base PostgreSQL/PostGIS |
| Appels HTTP inter-services (httpx) pour valider une forêt | Appels de fonction Python directs |
| `incident.forest_id` : entier sans contrainte | Vraies `ForeignKey` avec `ondelete="SET NULL"` |
| 4 dossiers `alembic/` séparés | 1 seul dossier `alembic/` |
| API Gateway (routage + vérification JWT réseau) | Middleware + dépendances FastAPI internes |
| `docker-compose.yml` : ~10 conteneurs | 4 conteneurs (backend, db, redis, n8n) |

Les chemins d'API exposés à l'application Flutter n'ont **pas changé**
(tout reste sous `/api/...`) : aucune modification n'est nécessaire côté
frontend.

## Structure du projet

```
app/
├── main.py                  # point d'entrée unique (remplace les 5 main.py + la gateway)
├── core/                    # config, DB, JWT, dépendances partagées
└── modules/
    ├── auth/                # authentification, utilisateurs, rôles, affectations
    ├── forest/               # forêts (PostGIS)
    ├── incident/              # signalement d'incidents + KPIs analytiques
    └── analytics/            # événements et alertes de sécurité (n8n + Groq)
```

## Démarrage

```bash
cp .env.example .env        # adapter les valeurs (JWT_SECRET, email, etc.)
docker compose up --build
```

Au premier démarrage, les tables sont créées automatiquement
(`Base.metadata.create_all`, pratique en développement). Pour un usage
en production, générer et appliquer une migration Alembic :

```bash
docker compose exec backend alembic revision --autogenerate -m "baseline monolithe modulaire"
docker compose exec backend alembic upgrade head
```

Pour créer les rôles par défaut et un compte administrateur :

```bash
docker compose exec backend python seed.py
```

## n8n

n8n reste un outil **externe** au backend (comme dans la version
microservices) : il continue d'appeler le backend en HTTP.

- Le webhook du Workflow 1 (réception d'événements d'authentification)
  appelle désormais `http://backend:8000/security/event` et
  `http://backend:8000/security/alert` (au lieu de
  `http://analytics_service:8000/security/event`).
- Le Workflow 2 (résumé Groq toutes les 15 minutes) interroge
  `http://backend:8000/security/events/recent` et poste le résultat sur
  `http://backend:8000/security/summary`.

Seul le nom d'hôte à reconfigurer dans les deux workflows n8n existants
change (`analytics_service` → `backend`) ; la logique des deux workflows
reste identique.
