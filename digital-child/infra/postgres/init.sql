-- Extensions utiles (les tables sont créées par SQLAlchemy au démarrage de l'API ;
-- schéma de référence complet : backend/app/db/models.py)
CREATE EXTENSION IF NOT EXISTS pg_trgm;   -- recherche floue plein-texte
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
