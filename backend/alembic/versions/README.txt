Une seule migration couvre tout le schema actuel : bedf1e924b01_baseline_monolithe_modulaire.py

Elle a ete regeneree le 2026-09-18 pour remplacer l'ancien historique fragmente
(deux chaines separees issues des anciens microservices, qui ne partageaient
pas le meme point de depart). Testee : upgrade / downgrade / upgrade a
repetition, sans erreur, sur une base PostgreSQL + PostGIS vide.

Pour toute nouvelle evolution du schema :
    alembic revision --autogenerate -m "description du changement"
    alembic upgrade head

Point d'attention connu (deja gere dans ce fichier de base) : les colonnes
geometriques (spatial_index=True, via GeoAlchemy2) creent deja leur propre
index GIST automatiquement a la creation de la table -- ne pas laisser
Alembic regenerer un create_index/drop_index en double dessus lors des
prochaines autogenerations, sinon la migration echoue.
